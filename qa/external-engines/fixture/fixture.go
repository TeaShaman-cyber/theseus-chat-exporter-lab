package fixture

import (
	"context"
	"fmt"
	"io"
	"math"
	"time"
)

func SafeAdd(x int64) int64 {
	if x == math.MaxInt64 {
		return x
	}
	return x + 1
}
func UnsafeAdd(x int64) int64 { return x + 1 }
func AlwaysWrap() int64       { x := int64(math.MaxInt64); return x + 1 }
func SafeRange(a []int) int {
	n := 0
	for i := range a {
		n = i + 1
	}
	return n
}
func SafeLoop() int64 {
	i := int64(0)
	for i < 1000 {
		i++
	}
	return i
}
func UnsafeLoop(n int64) int64 {
	i := int64(0)
	for i <= n {
		i++
	}
	return i
}
func SafeNil(p *int) int {
	if p == nil {
		return 0
	}
	return *p
}
func AlwaysNil() int { var p *int; return *p }
func SafeDiv(x, y int) int {
	if y == 0 {
		return 0
	}
	return x / y
}
func UnsafeDiv(x, y int) int                    { return x / y }
func BoundedDirect(r io.Reader) ([]byte, error) { return io.ReadAll(io.LimitReader(r, 10)) }
func BoundedAlias(r io.Reader) ([]byte, error)  { x := io.LimitReader(r, 10); return io.ReadAll(x) }
func Unbounded(r io.Reader) ([]byte, error)     { return io.ReadAll(r) }

func AlwaysWrap8() int8 { x := int8(127); return x + 1 }
func SafeAdd8(x int8) int8 {
	if x == 127 {
		return x
	}
	return x + 1
}
func UnsafeAdd8(x int8) int8        { return x + 1 }
func IgnoreRead(r io.Reader) []byte { b, _ := io.ReadAll(r); return b }
func IgnorePrint(w io.Writer)       { fmt.Fprint(w, "fixture") }
func CheckPrint(w io.Writer) error  { _, e := fmt.Fprint(w, "fixture"); return e }
func Scale(s int64) time.Duration   { return time.Duration(s) * time.Second }
func ToDeadline(ctx context.Context, s int64) (context.Context, context.CancelFunc) {
	d := time.Duration(s) * time.Second
	return context.WithTimeout(ctx, d)
}
func OrdinaryMultiply(s int64) int64 { return s * 10 }
