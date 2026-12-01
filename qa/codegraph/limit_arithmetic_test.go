package main

import (
	"encoding/csv"
	"os"
	"os/exec"
	"path/filepath"
	"testing"
)

func TestLimitArithmetic(t *testing.T) {
	root := t.TempDir()
	for name, content := range map[string]string{
		"go.mod": "module limitfixture\n\ngo 1.27.3\n",
		"main.go": `package limitfixture
import "io"
func constant(r io.Reader) io.Reader { return io.LimitReader(r, 1024+1) }
func increment(r io.Reader,n int64) io.Reader { return io.LimitReader(r,n+1) }
func reversed(r io.Reader,n int64) io.Reader { return io.LimitReader(r,1+n) }
func other(r io.Reader,n int64) io.Reader { return io.LimitReader(r,n+2) }
func direct(r io.Reader,n int64) io.Reader { return io.LimitReader(r,n) }
`,
	} {
		if e := os.WriteFile(filepath.Join(root, name), []byte(content), 0600); e != nil {
			t.Fatal(e)
		}
	}
	out := filepath.Join(root, "out")
	cmd := exec.Command("go", "run", "-mod=readonly", ".", root, out)
	if b, e := cmd.CombinedOutput(); e != nil {
		t.Fatalf("%v %s", e, b)
	}
	f, e := os.Open(filepath.Join(out, "limit_arithmetic.csv"))
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	rows, e := csv.NewReader(f).ReadAll()
	if e != nil {
		t.Fatal(e)
	}
	got := map[string]string{}
	for _, r := range rows[1:] {
		got[r[0]] = r[4]
	}
	for k, v := range map[string]string{"constant": "CONSTANT", "increment": "INT64_PLUS_ONE", "reversed": "INT64_PLUS_ONE", "other": "UNKNOWN", "direct": "UNKNOWN"} {
		if got["limitfixture."+k] != v {
			t.Errorf("%s got %q want %q", k, got["limitfixture."+k], v)
		}
	}
	if len(rows) != 6 {
		t.Fatalf("expected five sites, got %d", len(rows)-1)
	}
}
