package main

import (
	"go/constant"
	"go/token"
	"go/types"
	"strconv"

	"golang.org/x/tools/go/ssa"
)

func limitOperand(v ssa.Value) (string, string) {
	if c, ok := v.(*ssa.Const); ok && c.Value != nil {
		if x, ok := constant.Int64Val(c.Value); ok {
			return "CONSTANT", strconv.FormatInt(x, 10)
		}
	}
	if b, ok := v.(*ssa.BinOp); ok && b.Op == token.ADD && types.Identical(b.Type(), types.Typ[types.Int64]) {
		for _, p := range [][2]ssa.Value{{b.X, b.Y}, {b.Y, b.X}} {
			if c, ok := p[0].(*ssa.Const); ok && c.Value != nil {
				if x, ok := constant.Int64Val(c.Value); ok && x == 1 {
					return "INT64_PLUS_ONE", p[1].Name()
				}
			}
		}
	}
	return "UNKNOWN", ""
}

// Identify arithmetic shape only. No claim about runtime range or guard dominance.
func exportLimitArithmetic(out string, funcs []*ssa.Function, ids map[*ssa.Function]string, pos func(token.Pos) (string, string)) {
	t := openTable(out, "limit_arithmetic", "caller", "block", "ordinal", "line", "kind", "detail")
	defer t.close()
	for _, f := range funcs {
		for _, b := range f.Blocks {
			for i, x := range b.Instrs {
				c, ok := x.(*ssa.Call)
				if !ok {
					continue
				}
				target := c.Common().StaticCallee()
				if target == nil || target.String() != "io.LimitReader" || len(c.Common().Args) != 2 {
					continue
				}
				k, d := limitOperand(c.Common().Args[1])
				_, l := pos(c.Pos())
				t.row(ids[f], n(b.Index), n(i), l, k, d)
			}
		}
	}
}
