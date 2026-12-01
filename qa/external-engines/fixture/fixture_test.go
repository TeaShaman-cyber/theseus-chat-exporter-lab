package fixture

import (
	"math"
	"strings"
	"testing"
)

func TestControls(t *testing.T) {
	if SafeAdd(math.MaxInt64) != math.MaxInt64 || UnsafeAdd(math.MaxInt64) != math.MinInt64 || AlwaysWrap() != math.MinInt64 {
		t.Fatal("signed arithmetic")
	}
	if SafeRange(make([]int, 2000)) != 2000 || SafeLoop() != 1000 || UnsafeLoop(10) != 11 {
		t.Fatal("loop")
	}
	if SafeNil(nil) != 0 || SafeDiv(7, 0) != 0 {
		t.Fatal("guard")
	}
	for _, f := range []func(){func() { AlwaysNil() }, func() { UnsafeDiv(3, 0) }} {
		func() {
			defer func() {
				if recover() == nil {
					t.Error("expected panic")
				}
			}()
			f()
		}()
	}
	for _, f := range []func() ([]byte, error){func() ([]byte, error) { return BoundedDirect(strings.NewReader("abcdefghijkl")) }, func() ([]byte, error) { return BoundedAlias(strings.NewReader("abcdefghijkl")) }} {
		b, e := f()
		if e != nil || len(b) != 10 {
			t.Fatal("bounded reader")
		}
	}
}

func TestEightBitControls(t *testing.T) {
	if AlwaysWrap8() != -128 || UnsafeAdd8(127) != -128 || SafeAdd8(127) != 127 || SafeAdd8(126) != 127 {
		t.Fatal("int8")
	}
}
