package main

import (
	"encoding/csv"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

func TestWholeGraphFixture(t *testing.T) {
	root := t.TempDir()
	write := func(name, text string) {
		t.Helper()
		if err := os.WriteFile(filepath.Join(root, name), []byte(text), 0600); err != nil {
			t.Fatal(err)
		}
	}
	write("go.mod", "module fixture\n\ngo 1.27.3\n")
	write("main.go", `package main
type I interface { Work(int) int }
type T struct{}
func (T) Work(x int) int { return add(x) }
func add(x int) int { return x+1 }
func run(i I, x int) int { return i.Work(add(x)) }
func main(){ _ = run(T{},2) }
`)
	out := filepath.Join(root, "out")
	cmd := exec.Command("go", "run", "-mod=readonly", ".", root, out)
	if b, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%v: %s", err, b)
	}
	read := func(name string) [][]string {
		t.Helper()
		f, e := os.Open(filepath.Join(out, name+".csv"))
		if e != nil {
			t.Fatal(e)
		}
		defer f.Close()
		r, e := csv.NewReader(f).ReadAll()
		if e != nil {
			t.Fatal(e)
		}
		return r[1:]
	}
	found := false
	for _, r := range read("dynamic") {
		if r[0] == "fixture.run" && r[3] == "(fixture.T).Work" && r[4] == "local" {
			found = true
		}
	}
	if !found {
		t.Fatal("missing interface candidate")
	}
	kinds := map[string]bool{}
	for _, r := range read("boundary") {
		if r[0] == "fixture.run" && r[3] == "fixture.add" {
			kinds[r[4]] = true
		}
	}
	for _, k := range []string{"argument", "parameter", "return", "result", "call_kind"} {
		if !kinds[k] {
			t.Errorf("missing boundary %s", k)
		}
	}
}

func TestErrorFlowFixture(t *testing.T) {
	root := t.TempDir()
	if err := os.WriteFile(filepath.Join(root, "go.mod"), []byte("module errfixture\n\ngo 1.27.3\n"), 0600); err != nil {
		t.Fatal(err)
	}
	src := `package errfixture
func leaf() (int,error) { return 1,nil }
func wrap() error { _,err:=leaf();return err }
func relay() error { return wrap() }
func drop(){ _=relay() }
func checked() bool { return wrap()!=nil }
func ignoredTuple(){ _,_=leaf() }
`
	if err := os.WriteFile(filepath.Join(root, "source.go"), []byte(src), 0600); err != nil {
		t.Fatal(err)
	}
	out := filepath.Join(root, "out")
	if b, e := exec.Command("go", "run", "-mod=readonly", ".", root, out).CombinedOutput(); e != nil {
		t.Fatalf("%v %s", e, b)
	}
	f, e := os.Open(filepath.Join(out, "error_results.csv"))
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
		got[r[0]] = r[8]
	}
	for k, v := range map[string]string{"errfixture.wrap": "RETURNED", "errfixture.relay": "RETURNED", "errfixture.drop": "UNUSED", "errfixture.checked": "USED", "errfixture.ignoredTuple": "UNUSED"} {
		if got[k] != v {
			t.Errorf("%s got %q want %q", k, got[k], v)
		}
	}
	sql, e := os.ReadFile("error_flow.sql")
	if e != nil {
		t.Fatal(e)
	}
	cmd := exec.Command("duckdb", "-bail", "-csv", ":memory:")
	cmd.Dir = out
	cmd.Stdin = strings.NewReader(string(sql) + "\nSELECT origin_function,discard_function FROM forwarded_error_discards WHERE origin_function='errfixture.wrap' AND discard_function='errfixture.drop';")
	if b, e := cmd.CombinedOutput(); e != nil || !strings.Contains(string(b), "errfixture.wrap,errfixture.drop") {
		t.Fatalf("missing transitive discard: %v %s", e, b)
	}

}

func TestValueDispatch(t *testing.T) {
	root := t.TempDir()
	write := func(name, content string) {
		t.Helper()
		if e := os.WriteFile(filepath.Join(root, name), []byte(content), 0600); e != nil {
			t.Fatal(e)
		}
	}
	write("go.mod", "module dispatchfixture\n\ngo 1.27.3\n")
	write("main.go", `package main
import "context"
type I interface { Work() int }
type A struct{}
type B struct{}
func (A) Work() int {return 1}
func (B) Work() int {return 2}
func one() int {return 1}
func two() int {return 2}
func apply(f func() int) int {return f()}
func invoke(x I) int {return x.Work()}
func other(x I) int {return x.Work()}
func captured() func() int { f:=one; return func() int {return f()} }
func cancel(ctx context.Context) {_,f:=context.WithCancel(ctx); f()}
func main(){_ = apply(one); _=two(); _=invoke(A{}); _=other(B{}); _=captured()();cancel(context.Background())}
`)
	for _, full := range []bool{false, true} {
		t.Run(fmt.Sprint(full), func(t *testing.T) {
			out := filepath.Join(root, fmt.Sprint(full))
			cmd := exec.Command("go", "run", "-mod=readonly", ".", root, out)
			cmd.Env = append(os.Environ(), "CODEGRAPH_FULL_DEPS="+map[bool]string{false: "0", true: "1"}[full], "GOMEMLIMIT=1300MiB")
			if b, e := cmd.CombinedOutput(); e != nil {
				t.Fatalf("%v %s", e, b)
			}
			f, e := os.Open(filepath.Join(out, "dynamic_vta.csv"))
			if e != nil {
				t.Fatal(e)
			}
			defer f.Close()
			rows, e := csv.NewReader(f).ReadAll()
			if e != nil {
				t.Fatal(e)
			}
			got := map[string][]string{}
			cancelExternal := false
			for _, r := range rows[1:] {
				if r[0] == "dispatchfixture.cancel" && strings.HasPrefix(r[3], "context.WithCancel") && r[4] == "external_or_unmodeled" {
					cancelExternal = true
				}
				if r[4] == "local" {
					got[r[0]] = append(got[r[0]], r[3])
				}
			}
			for caller, want := range map[string]string{"dispatchfixture.apply": "dispatchfixture.one", "dispatchfixture.invoke": "(dispatchfixture.A).Work", "dispatchfixture.other": "(dispatchfixture.B).Work", "dispatchfixture.captured$1": "dispatchfixture.one"} {
				if len(got[caller]) != 1 || got[caller][0] != want {
					t.Errorf("%s got %v want %s", caller, got[caller], want)
				}
			}
			// No invented local cancellation function from unrelated same-signature code.
			if len(got["dispatchfixture.cancel"]) != 0 {
				t.Errorf("opaque context cancellation: %v", got["dispatchfixture.cancel"])
			}
			if full && !cancelExternal {
				t.Fatal("missing external context cancellation target")
			}
		})
	}

}

func TestProvenanceSlots(t *testing.T) {
	root := t.TempDir()
	write := func(name, content string) {
		t.Helper()
		if e := os.WriteFile(filepath.Join(root, name), []byte(content), 0600); e != nil {
			t.Fatal(e)
		}
	}
	write("go.mod", "module provenancefixture\n\ngo 1.27.3\n")
	write("main.go", `package main
import "io"
func pair(a,b string)(string,string){return a,b}
func relay(a,b string)string{x,_:=pair(a,b);return x}
func capture(a string)func()string{return func()string{return a}}
func deferred(a string)string{defer func(){}();return a}
func read(r io.Reader,n int64)([]byte,error){return io.ReadAll(io.LimitReader(r,n))}
func main(){_ = relay("a","b");_ = capture("x")}
`)
	out := filepath.Join(root, "out")
	if b, e := exec.Command("go", "run", "-mod=readonly", ".", root, out).CombinedOutput(); e != nil {
		t.Fatalf("%v %s", e, b)
	}
	f, e := os.Open(filepath.Join(out, "provenance_edges.csv"))
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	rows, e := csv.NewReader(f).ReadAll()
	if e != nil {
		t.Fatal(e)
	}
	found := map[string]bool{}
	for _, r := range rows[1:] {
		if r[2] == "return" && r[0] == "provenancefixture.pair|p:0" && r[1] == "provenancefixture.pair|r:0" {
			found["slot0"] = true
		}
		if r[2] == "return" && r[0] == "provenancefixture.pair|p:1" && r[1] == "provenancefixture.pair|r:1" {
			found["slot1"] = true
		}
		if r[2] == "return" && r[0] == "provenancefixture.pair|p:1" && r[1] == "provenancefixture.pair|r:0" {
			t.Fatal("cross-slot contamination")
		}
		if r[2] == "local_store_load" && r[0] == "provenancefixture.deferred|p:0" {
			found["memory"] = true
		}
		if r[2] == "capture" && r[1] == "provenancefixture.capture$1|f:0" {
			found["capture"] = true
		}
		if r[2] == "call_return" && r[0] == "provenancefixture.pair|r:0" && strings.HasPrefix(r[1], "provenancefixture.relay|") {
			found["call"] = true
		}
	}
	for _, k := range []string{"slot0", "slot1", "capture", "call", "memory"} {
		if !found[k] {
			t.Errorf("missing %s", k)
		}
	}
}
