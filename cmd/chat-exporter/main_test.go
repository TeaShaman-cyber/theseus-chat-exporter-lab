package main

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"
)

func TestRunOffline(t *testing.T) {
	var out bytes.Buffer
	err := run(strings.NewReader(`[{"source":"fixture","conversation":"c","message":"m","text":"hello"},{"source":"fixture","conversation":"c","message":"m","text":"hello"}]`), &out)
	if err != nil {
		t.Fatal(err)
	}
	var result struct {
		Coverage     string
		Observations []struct{ Text string }
	}
	if err = json.Unmarshal(out.Bytes(), &result); err != nil {
		t.Fatal(err)
	}
	if result.Coverage != "unknown" || len(result.Observations) != 1 || result.Observations[0].Text != "hello" {
		t.Fatalf("bad output: %s", out.String())
	}
}

func TestRunRejectsInvalid(t *testing.T) {
	for _, input := range []string{"", "null", "{}", "[] []", "[{}]", `[{"source":"s","conversation":"c","message":"m","text":"a"},{"source":"s","conversation":"c","message":"m","text":"b"}]`} {
		t.Run(input, func(t *testing.T) {
			var out bytes.Buffer
			if err := run(strings.NewReader(input), &out); err == nil || out.Len() != 0 {
				t.Fatalf("invalid input accepted: %q", out.String())
			}
		})
	}
}

type brokenWriter struct{}

func (brokenWriter) Write([]byte) (int, error) { return 0, bytes.ErrTooLarge }
func TestRunWriteFailure(t *testing.T) {
	if run(strings.NewReader("[]"), brokenWriter{}) == nil {
		t.Fatal("write error lost")
	}
}

func TestRunRejectsMalformedUTF8(t *testing.T) {
	for _, field := range []string{"source", "conversation", "message", "text"} {
		t.Run(field, func(t *testing.T) {
			input := []byte(`[{"source":"s","conversation":"c","message":"m","text":"t"}]`)
			input = bytes.Replace(input, []byte(`"`+field+`":"`), append([]byte(`"`+field+`":"`), 0xff), 1)
			var out bytes.Buffer
			if err := run(bytes.NewReader(input), &out); err == nil || out.Len() != 0 {
				t.Fatal("malformed UTF-8 accepted")
			}
		})
	}
}

func TestRunAcceptsValidReplacementRune(t *testing.T) {
	var out bytes.Buffer
	if err := run(strings.NewReader(`[{"source":"s","conversation":"c","message":"m�","text":"тест �"}]`), &out); err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(out.String(), "тест �") {
		t.Fatal("valid Unicode lost")
	}
}

func TestRunRejectsOversize(t *testing.T) {
	var out bytes.Buffer
	input := "[]" + strings.Repeat(" ", 8*1024*1024-1)
	if err := run(strings.NewReader(input), &out); err == nil || out.Len() != 0 {
		t.Fatal("oversized document accepted")
	}
}

func TestRunAcceptsAtLimit(t *testing.T) {
	var out bytes.Buffer
	input := "[]" + strings.Repeat(" ", 8*1024*1024-2)
	if err := run(strings.NewReader(input), &out); err != nil {
		t.Fatal(err)
	}
}

type brokenReader struct{}

func (brokenReader) Read([]byte) (int, error) { return 0, bytes.ErrTooLarge }
func TestRunReadFailure(t *testing.T) {
	var out bytes.Buffer
	if err := run(brokenReader{}, &out); err == nil || out.Len() != 0 {
		t.Fatal("read error lost")
	}
}

func TestRunRejectsLossyJSON(t *testing.T) {
	for _, input := range []string{
		`[{"source":"s","conversation":"c","message":"\ud800","text":"t"}]`,
		`[{"source":"s","conversation":"c","message":"\udc00","text":"t"}]`,
		`[{"source":"s","conversation":"c","message":"m","text":"\ud800\u0041"}]`,
		`[{"source":"s","source":"s","conversation":"c","message":"m","text":"t"}]`,
		`[{"source":"s","\u0073ource":"other","conversation":"c","message":"m","text":"t"}]`,
		`[{"Source":"s","conversation":"c","message":"m","text":"t"}]`,
		`[{"source":"s","conversation":"c","message":"m"}]`,
		`[{"source":"s","conversation":"c","message":"m","text":null}]`,
		`[{"source":"s","conversation":"c","message":"m","text":"t","extra":1}]`,
	} {
		t.Run(input, func(t *testing.T) {
			var out bytes.Buffer
			if err := run(strings.NewReader(input), &out); err == nil || out.Len() != 0 {
				t.Fatal("lossy JSON accepted")
			}
		})
	}
}

func TestRunPreservesValidJSONString(t *testing.T) {
	var out bytes.Buffer
	if err := run(strings.NewReader(`[{"source":"s","conversation":"c","message":"m","text":"\ud83d\ude00 \\ud800"},{"source":"s","conversation":"c","message":"empty","text":""}]`), &out); err != nil {
		t.Fatal(err)
	}
	var r result
	if err := json.Unmarshal(out.Bytes(), &r); err != nil {
		t.Fatal(err)
	}
	if len(r.Observations) != 2 || r.Observations[0].Text != "😀 \\ud800" || r.Observations[1].Text != "" {
		t.Fatal("valid content changed")
	}
}
