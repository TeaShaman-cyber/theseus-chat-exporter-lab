package main

import (
	"go/types"
	"golang.org/x/tools/go/ssa"
)

// Only exact built-in error type (aliases included), not arbitrary error-like values.
func errorSlots(c *ssa.Call) []int {
	sig := c.Common().Signature()
	var slots []int
	for i := 0; i < sig.Results().Len(); i++ {
		if types.Identical(sig.Results().At(i).Type(), types.Universe.Lookup("error").Type()) {
			slots = append(slots, i)
		}
	}
	return slots
}
