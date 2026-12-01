// Extract compiler-derived SSA for the packages selected by the Go build.
package main

import (
	"encoding/csv"
	"fmt"
	"go/ast"
	"go/token"
	"go/types"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"

	"golang.org/x/tools/go/callgraph"
	"golang.org/x/tools/go/callgraph/cha"
	"golang.org/x/tools/go/callgraph/vta"
	"golang.org/x/tools/go/packages"
	"golang.org/x/tools/go/ssa"
	"golang.org/x/tools/go/ssa/ssautil"
)

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func n(i int) string { return strconv.Itoa(i) }

type table struct {
	f *os.File
	w *csv.Writer
}

func openTable(dir, name string, header ...string) *table {
	f, err := os.Create(filepath.Join(dir, name+".csv"))
	check(err)
	t := &table{f, csv.NewWriter(f)}
	t.row(header...)
	return t
}
func (t *table) row(v ...string) { check(t.w.Write(v)) }
func (t *table) close()          { t.w.Flush(); check(t.w.Error()); check(t.f.Close()) }

func main() {
	if len(os.Args) != 3 {
		panic("usage: codegraph SOURCE_ROOT OUTPUT_DIR")
	}
	root, err := filepath.Abs(os.Args[1])
	check(err)
	out := os.Args[2]
	check(os.MkdirAll(out, 0755))
	mode := packages.LoadSyntax
	fullDeps := os.Getenv("CODEGRAPH_FULL_DEPS") == "1"
	if fullDeps {
		mode = packages.LoadAllSyntax
	}
	pkgs, err := packages.Load(&packages.Config{Dir: root, Mode: mode}, "./...")
	check(err)
	if packages.PrintErrors(pkgs) > 0 {
		panic("package load failed")
	}
	var prog *ssa.Program
	if fullDeps {
		prog, _ = ssautil.AllPackages(pkgs, ssa.InstantiateGenerics)
	} else {
		prog, _ = ssautil.Packages(pkgs, ssa.InstantiateGenerics)
	}
	prog.Build()
	selected := map[string]bool{}
	for _, p := range pkgs {
		selected[p.PkgPath] = true
	}
	all := ssautil.AllFunctions(prog)
	// AllFunctions is linker-style, not a syntax census. Include even unused
	// unexported declarations and their nested functions.
	var addSource func(*ssa.Function)
	addSource = func(f *ssa.Function) {
		if f == nil {
			return
		}
		all[f] = true
		for _, child := range f.AnonFuncs {
			addSource(child)
		}
	}
	for _, pkg := range pkgs {
		for _, file := range pkg.Syntax {
			for _, d := range file.Decls {
				if fd, ok := d.(*ast.FuncDecl); ok && fd.Body != nil {
					if obj, ok := pkg.TypesInfo.Defs[fd.Name].(*types.Func); ok {
						addSource(prog.FuncValue(obj))
					}
				}
			}
		}
	}
	var funcs []*ssa.Function
	ids := map[*ssa.Function]string{}
	used := map[string]bool{}
	for f := range all {
		if f.Pkg == nil || !selected[f.Pkg.Pkg.Path()] || f.Syntax() == nil || len(f.Blocks) == 0 || f.Synthetic != "" {
			continue
		}
		id := f.String()
		if used[id] {
			panic("duplicate SSA function " + id)
		}
		used[id] = true
		ids[f] = id
		funcs = append(funcs, f)
	}
	sort.Slice(funcs, func(i, j int) bool { return ids[funcs[i]] < ids[funcs[j]] })
	pos := func(p token.Pos) (string, string) {
		x := prog.Fset.PositionFor(p, false)
		if !x.IsValid() {
			return "", "0"
		}
		rel, e := filepath.Rel(root, x.Filename)
		check(e)
		return filepath.ToSlash(rel), n(x.Line)
	}
	fn := openTable(out, "functions", "id", "package", "name", "path", "line", "blocks", "lexical_parent")
	blocks := openTable(out, "blocks", "function_id", "block", "comment")
	cfg := openTable(out, "cfg", "function_id", "src", "dst")
	inst := openTable(out, "instructions", "function_id", "block", "ordinal", "kind", "path", "line", "text")
	calls := openTable(out, "calls", "caller", "block", "ordinal", "callee", "resolution", "path", "line")
	uses := openTable(out, "defuse", "function_id", "def_block", "def_ordinal", "use_block", "use_ordinal", "operand")
	// CHA candidates are a separate layer: loaded SSA universe only.
	cg := cha.CallGraph(prog)
	refined := vta.CallGraph(all, cg)
	scope := "application_bodies"
	if fullDeps {
		scope = "dependency_bodies"
	}
	dispatchScope := openTable(out, "dispatch_scope", "scope", "ssa_universe", "functions_with_bodies")
	defer dispatchScope.close()
	bodies := 0
	for f := range all {
		if len(f.Blocks) > 0 {
			bodies++
		}
	}
	dispatchScope.row(scope, n(len(all)), n(bodies))
	vtaRows := openTable(out, "dynamic_vta", "caller", "block", "ordinal", "callee", "scope")
	defer vtaRows.close()
	dynamic := openTable(out, "dynamic", "caller", "block", "ordinal", "callee", "scope")
	boundary := openTable(out, "boundary", "caller", "block", "ordinal", "callee", "kind", "slot", "value", "type", "origin")
	defer dynamic.close()
	defer boundary.close()
	// Cross-check syntax coverage independently from the SSA enumerator.
	source := openTable(out, "source_coverage", "path", "line", "column", "syntax_kind", "ssa_count")
	defer source.close()
	represented := map[token.Pos]int{}
	for _, f := range funcs {
		represented[f.Syntax().Pos()]++
	}
	for _, pkg := range pkgs {
		for _, file := range pkg.Syntax {
			ast.Inspect(file, func(node ast.Node) bool {
				kind := ""
				switch v := node.(type) {
				case *ast.FuncDecl:
					if v.Body != nil {
						kind = "declaration"
					}
				case *ast.FuncLit:
					kind = "literal"
				}
				if kind != "" {
					p, l := pos(node.Pos())
					x := prog.Fset.PositionFor(node.Pos(), false)
					source.row(p, l, n(x.Column), kind, n(represented[node.Pos()]))
				}
				return true
			})
		}
	}
	defer uses.close()
	defer fn.close()
	defer blocks.close()
	defer cfg.close()
	defer inst.close()
	defer calls.close()
	errRows := openTable(out, "error_results", "caller", "block", "ordinal", "callee", "resolution", "slot", "path", "line", "status")
	forwards := openTable(out, "error_forwards", "caller", "block", "ordinal", "callee", "slot", "return_slot", "return_block", "return_ordinal")
	defer errRows.close()
	defer forwards.close()
	for _, f := range funcs {
		id := ids[f]
		p, start := pos(f.Syntax().Pos())
		fn.row(id, f.Pkg.Pkg.Path(), f.Name(), p, start, n(len(f.Blocks)), ids[f.Parent()])
		type coordinate struct{ block, ordinal int }
		defs := map[ssa.Instruction]coordinate{}
		for _, b := range f.Blocks {
			for i, x := range b.Instrs {
				defs[x] = coordinate{b.Index, i}
			}
		}
		for _, b := range f.Blocks {
			blocks.row(id, n(b.Index), b.Comment)
			for _, succ := range b.Succs {
				cfg.row(id, n(b.Index), n(succ.Index))
			}
			for i, x := range b.Instrs {
				p, l := pos(x.Pos())
				inst.row(id, n(b.Index), n(i), fmt.Sprintf("%T", x), p, l, x.String())
				for j, operand := range x.Operands(nil) {
					if operand == nil {
						continue
					}
					if def, ok := (*operand).(ssa.Instruction); ok {
						if d, ok := defs[def]; ok {
							uses.row(id, n(d.block), n(d.ordinal), n(b.Index), n(i), n(j))
						}
					}
				}
				if c, ok := x.(ssa.CallInstruction); ok {
					target := c.Common().StaticCallee()
					name, kind := "", "indirect"
					if target != nil {
						name = target.String()
						kind = "static_external"
						if target.Pkg != nil && selected[target.Pkg.Pkg.Path()] {
							kind = "static_unmodeled"
						}
						if v, ok := ids[target]; ok {
							name = v
							kind = "static_local"
						}
					} else if c.Common().IsInvoke() {
						name = c.Common().Method.FullName()
						kind = "interface"
					}
					if builtin, ok := c.Common().Value.(*ssa.Builtin); ok {
						name = builtin.Name()
						kind = "builtin"
					}
					calls.row(id, n(b.Index), n(i), strings.TrimSpace(name), kind, p, l)
					if call, ok := x.(*ssa.Call); ok {
						for _, slot := range errorSlots(call) {
							values := []ssa.Value{}
							if call.Common().Signature().Results().Len() == 1 {
								values = append(values, call)
							} else if refs := call.Referrers(); refs != nil {
								for _, r := range *refs {
									if ex, ok := r.(*ssa.Extract); ok && ex.Index == slot {
										values = append(values, ex)
									}
								}
							}
							status := "UNUSED"
							for _, v := range values {
								if refs := v.Referrers(); refs != nil {
									for _, r := range *refs {
										if _, ok := r.(*ssa.DebugRef); ok {
											continue
										}
										if status == "UNUSED" {
											status = "USED"
										}
										if ret, ok := r.(*ssa.Return); ok {
											status = "RETURNED"
											for j, rv := range ret.Results {
												if rv == v {
													d := defs[ret]
													forwards.row(id, n(b.Index), n(i), name, n(slot), n(j), n(d.block), n(d.ordinal))
												}
											}
										}
									}
								}
							}
							errRows.row(id, n(b.Index), n(i), name, kind, n(slot), p, l, status)
						}
					}
					if kind == "interface" || kind == "indirect" {
						for _, layer := range []struct {
							graph *callgraph.Graph
							table *table
						}{{cg, dynamic}, {refined, vtaRows}} {
							candidates := map[string]string{}
							if node := layer.graph.Nodes[f]; node != nil {
								for _, edge := range node.Out {
									if edge.Site != c {
										continue
									}
									target := edge.Callee.Func
									scope := "external_or_unmodeled"
									if ids[target] != "" {
										scope = "local"
									}
									candidates[target.String()] = scope
								}
							}
							keys := make([]string, 0, len(candidates))
							for key := range candidates {
								keys = append(keys, key)
							}
							sort.Strings(keys)
							for _, key := range keys {
								layer.table.row(id, n(b.Index), n(i), key, candidates[key])
							}
						}
					}
					if kind == "static_local" {
						// Statically known callsites; go/defer are explicitly distinguished.
						callKind := fmt.Sprintf("%T", x)
						boundary.row(id, n(b.Index), n(i), name, "call_kind", "0", callKind, "", "")
						for j, arg := range c.Common().Args {
							origin := "opaque"
							if d, ok := arg.(ssa.Instruction); ok {
								if coord, ok := defs[d]; ok {
									origin = fmt.Sprintf("instruction:%d:%d", coord.block, coord.ordinal)
								}
							}
							if _, ok := arg.(*ssa.Const); ok {
								origin = "constant"
							}
							for k, param := range f.Params {
								if arg == param {
									origin = "parameter:" + n(k)
								}
							}
							for k, free := range f.FreeVars {
								if arg == free {
									origin = "free:" + n(k)
								}
							}
							boundary.row(id, n(b.Index), n(i), name, "argument", n(j), arg.Name(), arg.Type().String(), origin)
						}
						for j, param := range target.Params {
							boundary.row(id, n(b.Index), n(i), name, "parameter", n(j), param.Name(), param.Type().String(), "parameter:"+n(j))
						}
						if value, ok := x.(ssa.Value); ok {
							boundary.row(id, n(b.Index), n(i), name, "result", "0", value.Name(), value.Type().String(), fmt.Sprintf("instruction:%d:%d", b.Index, i))
							for _, tb := range target.Blocks {
								for ti, instr := range tb.Instrs {
									if ret, ok := instr.(*ssa.Return); ok {
										for j, v := range ret.Results {
											boundary.row(id, n(b.Index), n(i), name, "return", n(j), v.Name(), v.Type().String(), fmt.Sprintf("return:%d:%d", tb.Index, ti))
										}
									}
								}
							}
						}
					}
				}
			}
		}
	}
	exportProvenance(out, funcs, ids)
	exportLimitArithmetic(out, funcs, ids, pos)
	exportNumeric(out, funcs, ids, pos)
	exportFieldFacts(out, funcs, ids)
	fmt.Printf("source functions=%d packages=%d\n", len(funcs), len(pkgs))
}
