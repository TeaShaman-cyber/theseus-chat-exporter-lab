package main

import (
	"encoding/json"
	"fmt"
	"go/token"
	"go/types"
	"os"
	"path/filepath"

	"golang.org/x/tools/go/ssa"
)

type fieldInfo struct {
	Index int    `json:"index"`
	Name  string `json:"name"`
	Bits  int    `json:"bits"`
}
type fieldRoot struct {
	ID     string      `json:"id"`
	Type   string      `json:"type"`
	Scope  string      `json:"scope"`
	Fields []fieldInfo `json:"fields"`
}
type fieldEvent struct {
	Block        int    `json:"block"`
	Ordinal      int    `json:"ordinal"`
	Root         string `json:"root"`
	Kind         string `json:"kind"`
	Field        int    `json:"field"`
	Value        string `json:"value,omitempty"`
	Literal      string `json:"literal,omitempty"`
	GuardOp      string `json:"guard_op,omitempty"`
	GuardLiteral string `json:"guard_literal,omitempty"`
	GuardTruth   bool   `json:"guard_truth,omitempty"`
}
type fieldEdge struct {
	From     int    `json:"from"`
	To       int    `json:"to"`
	Root     string `json:"root"`
	Kind     string `json:"kind"`
	Field    int    `json:"field"`
	Op       string `json:"op,omitempty"`
	Literal  string `json:"literal,omitempty"`
	Truth    bool   `json:"truth,omitempty"`
	Callee   string `json:"callee,omitempty"`
	Slot     int    `json:"slot,omitempty"`
	Callsite string `json:"callsite,omitempty"`
}
type fieldReturn struct {
	Block   int    `json:"block"`
	Ordinal int    `json:"ordinal"`
	Slot    int    `json:"slot"`
	Root    string `json:"root"`
	Status  string `json:"status"`
}
type fieldFunction struct {
	Function string        `json:"function"`
	Roots    []fieldRoot   `json:"roots"`
	Events   []fieldEvent  `json:"events"`
	Edges    []fieldEdge   `json:"edges"`
	Returns  []fieldReturn `json:"returns"`
}

func structType(t types.Type) *types.Struct {
	if p, ok := t.Underlying().(*types.Pointer); ok {
		t = p.Elem()
	}
	s, _ := t.Underlying().(*types.Struct)
	return s
}
func nilValue(v ssa.Value) bool { c, ok := v.(*ssa.Const); return ok && c.IsNil() }
func localCallName(c *ssa.Call) string {
	if f := c.Common().StaticCallee(); f != nil {
		return f.String()
	}
	return ""
}
func fieldAddress(v ssa.Value) (*ssa.Alloc, int, bool) {
	p, ok := v.(*ssa.FieldAddr)
	if !ok {
		return nil, 0, false
	}
	a, ok := p.X.(*ssa.Alloc)
	return a, p.Field, ok && structType(p.X.Type()) != nil
}
func readAddress(v ssa.Value) ssa.Value {
	if x, ok := v.(*ssa.UnOp); ok && x.Op == token.MUL {
		return x.X
	}
	return nil
}

// Structural identity for short, side-effect-free rereads only. No global
// pointer equality or alias inference. Each leaf is an exact SSA value.
func equalReadPath(a, b ssa.Value, before, after *ssa.BasicBlock, store int, ord map[ssa.Instruction]int) bool {
	if a == nil || b == nil {
		return false
	}
	if a == b {
		return true
	}
	switch x := a.(type) {
	case *ssa.FieldAddr:
		y, ok := b.(*ssa.FieldAddr)
		return ok && x.Field == y.Field && equalReadPath(x.X, y.X, before, after, store, ord)
	case *ssa.UnOp:
		y, ok := b.(*ssa.UnOp)
		return ok && x.Op == token.MUL && y.Op == token.MUL && x.Block() == before && y.Block() == after && ord[y] < store && cleanReadWindow(before.Instrs[ord[x]+1:]) && equalReadPath(x.X, y.X, before, after, store, ord)
	}
	return false
}
func cleanReadWindow(xs []ssa.Instruction) bool {
	for _, x := range xs {
		switch p := x.(type) {
		case *ssa.FieldAddr, *ssa.BinOp, *ssa.If, *ssa.Jump, *ssa.Extract, *ssa.Convert, *ssa.ChangeType, *ssa.DebugRef:
		case *ssa.UnOp:
			if p.Op != token.MUL {
				return false
			}
		default:
			return false
		}
	}
	return true
}
func branchCompare(b *ssa.BasicBlock) (*ssa.BinOp, bool) {
	if len(b.Succs) != 2 || len(b.Instrs) == 0 {
		return nil, false
	}
	i, ok := b.Instrs[len(b.Instrs)-1].(*ssa.If)
	if !ok {
		return nil, false
	}
	c, ok := i.Cond.(*ssa.BinOp)
	return c, ok
}
func numericCompare(b *ssa.BasicBlock) (ssa.Value, string, string, bool) {
	c, ok := branchCompare(b)
	if !ok {
		return nil, "", "", false
	}
	reverse := map[token.Token]string{token.LSS: ">", token.LEQ: ">=", token.GTR: "<", token.GEQ: "<=", token.EQL: "==", token.NEQ: "!="}
	if reverse[c.Op] == "" {
		return nil, "", "", false
	}
	if n, ok := intLiteral(c.Y); ok {
		return c.X, c.Op.String(), n, true
	}
	if n, ok := intLiteral(c.X); ok {
		return c.Y, reverse[c.Op], n, true
	}
	return nil, "", "", false
}
func errorCompare(b *ssa.BasicBlock) (ssa.Value, int, bool) {
	c, ok := branchCompare(b)
	if !ok || (c.Op != token.EQL && c.Op != token.NEQ) {
		return nil, 0, false
	}
	var v ssa.Value
	if nilValue(c.Y) {
		v = c.X
	} else if nilValue(c.X) {
		v = c.Y
	} else {
		return nil, 0, false
	}
	if c.Op == token.EQL {
		return v, 0, true
	}
	return v, 1, true
}

// The only modeled pointer escape is synchronous yaml.Unmarshal. All
// other unknown uses exclude the root (including retained aliases).
func rootScope(a *ssa.Alloc) (string, bool) {
	scope := "LOCAL"
	var visit func(ssa.Value, bool) bool
	visit = func(v ssa.Value, readonly bool) bool {
		refs := v.Referrers()
		if refs == nil {
			return false
		}
		for _, r := range *refs {
			switch x := r.(type) {
			case *ssa.FieldAddr:
				if x.X != v || !visit(x, readonly) {
					return false
				}
			case *ssa.UnOp:
				if x.Op != token.MUL || x.X != v {
					return false
				}
			case *ssa.Store:
				if readonly || x.Addr != v || x.Val == v {
					return false
				}
			case *ssa.DebugRef:
			case *ssa.MakeClosure:
				target, ok := x.Fn.(*ssa.Function)
				if !ok || len(target.FreeVars) != len(x.Bindings) {
					return false
				}
				found := false
				for j, b := range x.Bindings {
					if b == v {
						found = true
						if !visit(target.FreeVars[j], true) {
							return false
						}
					}
				}
				if !found {
					return false
				}
				if scope == "LOCAL" {
					scope = "LOCAL_READONLY_CAPTURE"
				}
			case *ssa.MakeInterface:
				if readonly || v != a || x.X != v || x.Referrers() == nil {
					return false
				}
				for _, u := range *x.Referrers() {
					c, ok := u.(*ssa.Call)
					if !ok || localCallName(c) != "gopkg.in/yaml.v3.Unmarshal" || len(c.Common().Args) != 2 || c.Common().Args[1] != x {
						return false
					}
				}
				scope = "YAML_SYNC_MODEL"
			default:
				return false
			}
		}
		return true
	}
	if !visit(a, false) {
		return "OPAQUE_ESCAPE", false
	}
	return scope, true
}
func exportFieldFacts(out string, funcs []*ssa.Function, ids map[*ssa.Function]string) {
	file, e := os.Create(filepath.Join(out, "field_projection.jsonl"))
	check(e)
	defer func() { check(file.Close()) }()
	enc := json.NewEncoder(file)
	for _, f := range funcs {
		row := fieldFunction{Function: ids[f], Roots: []fieldRoot{}, Events: []fieldEvent{}, Edges: []fieldEdge{}, Returns: []fieldReturn{}}
		coords := map[ssa.Instruction]string{}
		ord := map[ssa.Instruction]int{}
		roots := map[*ssa.Alloc]fieldRoot{}
		for _, b := range f.Blocks {
			for i, x := range b.Instrs {
				coords[x] = fmt.Sprintf("i:%d:%d", b.Index, i)
				ord[x] = i
				a, ok := x.(*ssa.Alloc)
				if !ok {
					continue
				}
				st := structType(a.Type())
				if st == nil {
					continue
				}
				r := fieldRoot{ID: coords[x], Type: a.Type().String(), Fields: []fieldInfo{}}
				for j := 0; j < st.NumFields(); j++ {
					p := st.Field(j)
					if bits := signedBits(p.Type()); bits > 0 {
						r.Fields = append(r.Fields, fieldInfo{j, p.Name(), bits})
					}
				}
				if len(r.Fields) == 0 {
					continue
				}
				r.Scope, _ = rootScope(a)
				roots[a] = r
				row.Roots = append(row.Roots, r)
			}
		}
		fieldOK := func(a *ssa.Alloc, j int) bool {
			for _, p := range roots[a].Fields {
				if p.Index == j {
					return true
				}
			}
			return false
		}
		status := func(v ssa.Value, b *ssa.BasicBlock) string {
			if nilValue(v) {
				return "NIL"
			}
			if x, ok := v.(*ssa.MakeInterface); ok {
				if _, isInterface := x.X.Type().Underlying().(*types.Interface); !isInterface {
					return "NONNIL"
				}
			}
			if c, ok := v.(*ssa.Call); ok && localCallName(c) == "fmt.Errorf" {
				return "NONNIL"
			}
			for _, p := range f.Blocks {
				if x, success, ok := errorCompare(p); ok && x == v {
					bad := p.Succs[1-success]
					if len(bad.Preds) == 1 && bad.Dominates(b) {
						return "NONNIL"
					}
				}
			}
			return "UNKNOWN"
		}
		// Normalization guard is linked to the exact field read in the branch.
		for _, b := range f.Blocks {
			if v, op, k, ok := numericCompare(b); ok {
				if read, ok := v.(*ssa.UnOp); ok && read.Block() == b && cleanReadWindow(b.Instrs[ord[read]+1:]) {
					if a, j, ok := fieldAddress(readAddress(v)); ok && fieldOK(a, j) {
						for i, s := range b.Succs {
							row.Edges = append(row.Edges, fieldEdge{From: b.Index, To: s.Index, Root: roots[a].ID, Kind: "guard", Field: j, Op: op, Literal: k, Truth: i == 0})
						}
					}
				}
			}
			for i, x := range b.Instrs {
				switch v := x.(type) {
				case *ssa.Alloc:
					if r, ok := roots[v]; ok {
						row.Events = append(row.Events, fieldEvent{Block: b.Index, Ordinal: i, Root: r.ID, Kind: "alloc", Field: -1})
					}
				case *ssa.Store:
					if a, ok := v.Addr.(*ssa.Alloc); ok {
						if r, ok := roots[a]; ok {
							row.Events = append(row.Events, fieldEvent{Block: b.Index, Ordinal: i, Root: r.ID, Kind: "whole_store", Field: -1})
							// Same-block tuple extraction, whole store, exact error test.
							if ex, ok := v.Val.(*ssa.Extract); ok {
								if c, ok := ex.Tuple.(*ssa.Call); ok && c.Block() == b {
									if err, success, ok := errorCompare(b); ok && cleanReadWindow(b.Instrs[i+1:]) {
										if ee, ok := err.(*ssa.Extract); ok && ee.Tuple == c && ee.Index == c.Common().Signature().Results().Len()-1 && ee.Index != ex.Index && types.Identical(ee.Type(), types.Universe.Lookup("error").Type()) {
											if target := ids[c.Common().StaticCallee()]; target != "" {
												row.Edges = append(row.Edges, fieldEdge{From: b.Index, To: b.Succs[success].Index, Root: r.ID, Kind: "success_import", Field: -1, Callee: target, Slot: ex.Index, Callsite: coords[c]})
											}
										}
									}
								}
							}
						}
					} else if a, j, ok := fieldAddress(v.Addr); ok && fieldOK(a, j) {
						ev := fieldEvent{Block: b.Index, Ordinal: i, Root: roots[a].ID, Kind: "field_store", Field: j}
						if lit, ok := intLiteral(v.Val); ok {
							ev.Literal = lit
						} else if len(b.Preds) == 1 {
							p := b.Preds[0]
							if val, op, k, ok := numericCompare(p); ok {
								read, rok := val.(*ssa.UnOp)
								again, aok := v.Val.(*ssa.UnOp)
								if rok && aok && read.Block() == p && again.Block() == b && ord[again] < i && cleanReadWindow(p.Instrs[ord[read]+1:]) && cleanReadWindow(b.Instrs[:i]) && equalReadPath(readAddress(read), readAddress(again), p, b, i, ord) && p.Succs[0] != p.Succs[1] {
									ev.GuardOp = op
									ev.GuardLiteral = k
									ev.GuardTruth = p.Succs[0] == b
								}
							}
						}
						row.Events = append(row.Events, ev)
					}
				case *ssa.UnOp:
					if v.Op == token.MUL {
						if a, j, ok := fieldAddress(v.X); ok && fieldOK(a, j) {
							row.Events = append(row.Events, fieldEvent{Block: b.Index, Ordinal: i, Root: roots[a].ID, Kind: "load", Field: j, Value: coords[v]})
						}
					}
				case *ssa.Call, *ssa.Go, *ssa.Defer, *ssa.RunDefers:
					// For the single modeled escaping YAML root, any call or async/defer
					// boundary may invalidate its stored fields. No retained-alias proof.
					for _, r := range row.Roots {
						if r.Scope == "YAML_SYNC_MODEL" {
							row.Events = append(row.Events, fieldEvent{Block: b.Index, Ordinal: i, Root: r.ID, Kind: "havoc", Field: -1})
						}
					}
				case *ssa.Return:
					// Only value-struct + trailing error results, not pointer returns.
					if len(v.Results) < 2 || !types.Identical(v.Results[len(v.Results)-1].Type(), types.Universe.Lookup("error").Type()) {
						continue
					}
					for j, val := range v.Results[:len(v.Results)-1] {
						if _, isPointer := val.Type().Underlying().(*types.Pointer); isPointer || structType(val.Type()) == nil {
							continue
						}
						r := fieldReturn{Block: b.Index, Ordinal: i, Slot: j, Status: status(v.Results[len(v.Results)-1], b)}
						if read, ok := val.(*ssa.UnOp); ok && read.Op == token.MUL && read.Block() == b && cleanReadWindow(b.Instrs[ord[read]+1:i]) {
							if a, ok := read.X.(*ssa.Alloc); ok {
								r.Root = roots[a].ID
							}
						}
						row.Returns = append(row.Returns, r)
					}
				}
			}
		}
		check(enc.Encode(row))
	}
}
