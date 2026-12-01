package main

import (
	"fmt"
	"go/token"
	"go/types"
	"golang.org/x/tools/go/ssa"
)

// The graph records explicit value origins, not heap aliasing or feasible paths.
// Each call result slot is distinct; opaque calls never get an invented transfer.
func exportProvenance(out string, funcs []*ssa.Function, ids map[*ssa.Function]string) {
	nodes := openTable(out, "provenance_nodes", "id", "function_id", "kind", "type")
	edges := openTable(out, "provenance_edges", "src", "dst", "kind", "callsite")
	operands := openTable(out, "provenance_operands", "site", "slot", "value", "kind")
	defer nodes.close()
	defer edges.close()
	defer operands.close()
	memory := openTable(out, "memory_events", "function_id", "cell", "block", "ordinal", "kind", "value")
	defer memory.close()
	seen := map[string]bool{}
	node := func(f, key, kind string, t types.Type) string {
		id := f + "|" + key
		if !seen[id] {
			seen[id] = true
			nodes.row(id, f, kind, types.TypeString(t, nil))
		}
		return id
	}
	edge := func(a, b, k, site string) {
		if a != "" && b != "" {
			edges.row(a, b, k, site)
		}
	}
	for _, f := range funcs {
		id := ids[f]
		values := map[ssa.Value]string{}
		for i, p := range f.Params {
			values[p] = node(id, "p:"+n(i), "parameter", p.Type())
		}
		for i, p := range f.FreeVars {
			values[p] = node(id, "f:"+n(i), "free", p.Type())
		}
		for i := 0; i < f.Signature.Results().Len(); i++ {
			node(id, "r:"+n(i), "return_slot", f.Signature.Results().At(i).Type())
		}
		for _, b := range f.Blocks {
			for i, x := range b.Instrs {
				if v, ok := x.(ssa.Value); ok {
					values[v] = node(id, fmt.Sprintf("i:%d:%d", b.Index, i), "instruction", v.Type())
				}
			}
		}
		for _, b := range f.Blocks {
			stored := map[*ssa.Alloc]string{}
			for i, x := range b.Instrs {
				site := id + "|" + fmt.Sprintf("i:%d:%d", b.Index, i)
				origin := func(v ssa.Value, slot int) string {
					if v == nil {
						return ""
					}
					if key := values[v]; key != "" {
						return key
					}
					// Unknown origins are occurrence-scoped, not merged by textual value.
					kind := "opaque"
					if _, ok := v.(*ssa.Const); ok {
						kind = "constant"
					}
					return node(id, fmt.Sprintf("o:%d:%d:%d", b.Index, i, slot), kind, v.Type())
				}
				transfer := func(v ssa.Value, slot int, k string) { edge(origin(v, slot), site, k, "") }
				switch v := x.(type) {
				case *ssa.Return:
					for j, r := range v.Results {
						edge(origin(r, j), node(id, "r:"+n(j), "return_slot", r.Type()), "return", "")
					}
				case *ssa.MakeClosure:
					if target, ok := v.Fn.(*ssa.Function); ok && ids[target] != "" {
						for j, arg := range v.Bindings {
							edge(origin(arg, j), node(ids[target], "f:"+n(j), "free", target.FreeVars[j].Type()), "capture", site)
						}
					}
				case *ssa.Extract:
					// Only the requested tuple slot, never the entire tuple.
					if call, ok := v.Tuple.(*ssa.Call); ok {
						key := values[call]
						edge(node(id, key[len(id)+1:]+":s:"+n(v.Index), "call_slot", v.Type()), site, "extract", "")
					}
				case *ssa.Call:
					c := v.Common()
					target := c.StaticCallee()
					for j, arg := range c.Args {
						a := origin(arg, j)
						operands.row(site, n(j), a, "argument")
						if target != nil && ids[target] != "" && j < len(target.Params) {
							edge(a, node(ids[target], "p:"+n(j), "parameter", target.Params[j].Type()), "call_argument", site)
						}
					}
					for j := 0; j < c.Signature().Results().Len(); j++ {
						t := c.Signature().Results().At(j).Type()
						dst := site
						if c.Signature().Results().Len() > 1 {
							dst = node(id, site[len(id)+1:]+":s:"+n(j), "call_slot", t)
						}
						if target != nil && ids[target] != "" {
							edge(node(ids[target], "r:"+n(j), "return_slot", t), dst, "call_return", site)
						}
					}
				case *ssa.Phi:
					for j, a := range v.Edges {
						transfer(a, j, "phi")
					}
				case *ssa.BinOp:
					transfer(v.X, 0, "compute")
					transfer(v.Y, 1, "compute")
				case *ssa.Alloc:
					if localCell(v) {
						memory.row(id, values[v], n(b.Index), n(i), "alloc", "")
					}
				case *ssa.Store:
					if a, ok := v.Addr.(*ssa.Alloc); ok && localCell(a) {
						stored[a] = origin(v.Val, 1)
						memory.row(id, values[a], n(b.Index), n(i), "store", stored[a])
					}
				case *ssa.UnOp:
					if v.Op == token.MUL {
						if a, ok := v.X.(*ssa.Alloc); ok && localCell(a) {
							edge(stored[a], site, "local_store_load", "")
							memory.row(id, values[a], n(b.Index), n(i), "load", site)
						}
					}
					if v.Op != token.MUL && v.Op != token.ARROW {
						transfer(v.X, 0, "compute")
					}
				case *ssa.ChangeType:
					transfer(v.X, 0, "convert")
				case *ssa.Convert:
					transfer(v.X, 0, "convert")
				case *ssa.ChangeInterface:
					transfer(v.X, 0, "convert")
				case *ssa.MakeInterface:
					transfer(v.X, 0, "convert")
				case *ssa.Field:
					transfer(v.X, 0, "field")
				}
			}
		}
	}
}

// Only nonescaping cells used solely by direct loads/stores.
// Any other use (including closure capture) excludes the allocation.
func localCell(a *ssa.Alloc) bool {
	if a.Heap || a.Referrers() == nil {
		return false
	}
	for _, r := range *a.Referrers() {
		switch v := r.(type) {
		case *ssa.Store:
			if v.Addr != a || v.Val == a {
				return false
			}
		case *ssa.UnOp:
			if v.Op != token.MUL || v.X != a {
				return false
			}
		case *ssa.DebugRef:
		default:
			return false
		}
	}
	return true
}
