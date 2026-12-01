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
