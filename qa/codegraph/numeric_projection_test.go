package main

import (
	"bufio"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"testing"
)

func TestNumericProjection(t *testing.T) {
	root := t.TempDir()
	for name, src := range map[string]string{
		"go.mod": "module numfixture\n\ngo 1.27.3\n",
		"main.go": `package numfixture
import ("io";"math";"time";"context")
func old(r io.Reader,n int64) io.Reader {return io.LimitReader(r,n+1)}
func fixed(r io.Reader,n int64) io.Reader {x:=n+1;if x<=0 {x=math.MaxInt64};return io.LimitReader(r,x)}
func duration(c context.Context,n int64) (context.Context,context.CancelFunc) {return context.WithTimeout(c,time.Duration(n)*time.Second)}
`,
	} {
		if err := os.WriteFile(filepath.Join(root, name), []byte(src), 0600); err != nil {
			t.Fatal(err)
		}
	}
	out := filepath.Join(root, "out")
	if b, e := exec.Command("go", "run", "-mod=readonly", ".", root, out).CombinedOutput(); e != nil {
		t.Fatalf("%v %s", e, b)
	}
	f, e := os.Open(filepath.Join(out, "numeric_projection.jsonl"))
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	got := map[string]bool{}
	s := bufio.NewScanner(f)
	for s.Scan() {
		var v struct {
			Function string
			Nodes    map[string]struct{ Op string }
			Guards   []json.RawMessage
			Sinks    []json.RawMessage
		}
		if e = json.Unmarshal(s.Bytes(), &v); e != nil {
			t.Fatal(e)
		}
		if len(v.Sinks) != 1 {
			t.Fatalf("%s sinks=%d", v.Function, len(v.Sinks))
		}
		for _, n := range v.Nodes {
			if n.Op == "phi" && len(v.Guards) == 1 {
				got["phi_guard"] = true
			}
			if n.Op == "mul" {
				got["mul"] = true
			}
			if n.Op == "add" {
				got["add"] = true
			}
		}
	}
	if e = s.Err(); e != nil {
		t.Fatal(e)
	}
	for _, k := range []string{"phi_guard", "mul", "add"} {
		if !got[k] {
			t.Errorf("missing %s", k)
		}
	}
}
