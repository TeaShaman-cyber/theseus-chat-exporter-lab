package main

import (
	"archive/zip"
	"bytes"
	"encoding/json"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const fixture = `{"title":"synthetic local capture","messages":[{"index":1,"role":"user","content":"same text"},{"index":2,"role":"assistant","content":"answer"},{"index":3,"role":"user","content":"same text"}]}`

func TestPackPreservesRawAndRepeatedContent(t *testing.T) {
	raw := []byte(fixture)
	a, err := pack(bytes.NewReader(raw))
	if err != nil {
		t.Fatal(err)
	}
	b, err := pack(bytes.NewReader(raw))
	if err != nil || !bytes.Equal(a, b) {
		t.Fatal("not deterministic", err)
	}
	z, err := zip.NewReader(bytes.NewReader(a), int64(len(a)))
	if err != nil {
		t.Fatal(err)
	}
	read := func(name string) []byte {
		f, err := z.Open(name)
		if err != nil {
			t.Fatal(err)
		}
		defer f.Close()
		data, err := io.ReadAll(f)
		if err != nil {
			t.Fatal(err)
		}
		return data
	}
	if !bytes.Equal(raw, read("source/capture.json")) {
		t.Fatal("raw changed")
	}
	var payload struct {
		ConversationID string `json:"conversation_id"`
		Messages       []struct {
			ID      *string
			Content struct{ Parts []string }
		}
		PageInfo map[string]bool `json:"page_info"`
	}
	if err := json.Unmarshal(read("optional/conversation-local-capture.bin"), &payload); err != nil {
		t.Fatal(err)
	}
	if payload.ConversationID != "chat-exporter-capture-v1:"+hash(raw) || !payload.PageInfo["has_previous_page"] || !payload.PageInfo["has_next_page"] || len(payload.Messages) != 3 {
		t.Fatal("wrong evidence boundary")
	}
	for i, want := range []string{"same text", "answer", "same text"} {
		m := payload.Messages[i]
		if m.ID != nil || len(m.Content.Parts) != 1 || m.Content.Parts[0] != want {
			t.Fatal("lost occurrence", i)
		}
	}
	var manifest struct {
		Source string `json:"source_export_sha256"`
		Bytes  int    `json:"source_export_bytes"`
	}
	if err := json.Unmarshal(read("manifest.json"), &manifest); err != nil || manifest.Source != hash(raw) || manifest.Bytes != len(raw) {
		t.Fatal("bad provenance", err)
	}
}

func TestRejectAmbiguousSnapshots(t *testing.T) {
	cases := map[string]string{
		"duplicate":         strings.Replace(fixture, `"title":`, `"title":"other","title":`, 1),
		"escaped duplicate": strings.Replace(fixture, `"index":1`, `"index":1,"\u0069ndex":1`, 1),
		"surrogate":         strings.Replace(fixture, "answer", `\ud800`, 1),
		"invalid UTF8":      strings.Replace(fixture, "answer", string([]byte{0xff}), 1),
		"null":              strings.Replace(fixture, `"content":"answer"`, `"content":null`, 1),
		"missing":           strings.Replace(fixture, `,"content":"answer"`, "", 1),
		"gap":               strings.Replace(fixture, `"index":2`, `"index":4`, 1),
		"duplicate index":   strings.Replace(fixture, `"index":2`, `"index":1`, 1),
		"role":              strings.Replace(fixture, "assistant", "system", 1),
		"unknown field":     strings.Replace(fixture, `"index":1`, `"index":1,"id":"fabricated"`, 1),
		"case alias":        strings.Replace(fixture, `"title"`, `"Title"`, 1),
		"empty":             `{"title":"x","messages":[]}`,
		"truncated":         fixture[:len(fixture)-1],
		"oversize":          fixture + strings.Repeat(" ", 8<<20),
	}
	for name, input := range cases {
		t.Run(name, func(t *testing.T) {
			if b, err := pack(strings.NewReader(input)); err == nil || b != nil {
				t.Fatal("accepted invalid input")
			}
		})
	}
}

func TestLiteralUnicodeAndEmptyText(t *testing.T) {
	for _, s := range []string{`""`, `"\ud83d\ude00"`, `"\\ud800"`, `"�"`} {
		in := strings.Replace(fixture, `"answer"`, s, 1)
		if _, err := pack(strings.NewReader(in)); err != nil {
			t.Fatal(err)
		}
	}
}

func TestOutputNeverOverwrites(t *testing.T) {
	p := filepath.Join(t.TempDir(), "existing.zip")
	if err := os.WriteFile(p, []byte("original"), 0600); err != nil {
		t.Fatal(err)
	}
	if err := writeExclusive(p, []byte("new")); err == nil {
		t.Fatal("overwrote output")
	}
	b, err := os.ReadFile(p)
	if err != nil || string(b) != "original" {
		t.Fatal("original lost", err)
	}
	p = filepath.Join(t.TempDir(), "new.zip")
	if err := writeExclusive(p, []byte("new")); err != nil {
		t.Fatal(err)
	}
	st, err := os.Stat(p)
	if err != nil || st.Mode().Perm()&0077 != 0 {
		t.Fatal("nonprivate output", err)
	}
}

func TestRunLocalFile(t *testing.T) {
	dir := t.TempDir()
	input, output := filepath.Join(dir, "input.json"), filepath.Join(dir, "output.zip")
	if err := os.WriteFile(input, []byte(fixture), 0600); err != nil {
		t.Fatal(err)
	}
	if err := run([]string{input, output}); err != nil {
		t.Fatal(err)
	}
	want, err := pack(strings.NewReader(fixture))
	if err != nil {
		t.Fatal(err)
	}
	got, err := os.ReadFile(output)
	if err != nil || !bytes.Equal(got, want) {
		t.Fatal("output differs", err)
	}
	for _, args := range [][]string{nil, {input}, {input, output}, {filepath.Join(dir, "absent"), output}} {
		if err := run(args); err == nil {
			t.Fatal("accepted invalid invocation", args)
		}
	}
	bad := filepath.Join(dir, "bad.json")
	if err := os.WriteFile(bad, []byte("{"), 0600); err != nil {
		t.Fatal(err)
	}
	dest := filepath.Join(dir, "must-not-exist.zip")
	if err := run([]string{bad, dest}); err == nil {
		t.Fatal("accepted invalid file")
	}
	if _, err := os.Stat(dest); !os.IsNotExist(err) {
		t.Fatal("invalid input produced output", err)
	}
}

func TestSnapshotNamespaceDoesNotClaimContinuity(t *testing.T) {
	for _, raw := range []string{fixture, fixture + "\n"} {
		b, err := pack(strings.NewReader(raw))
		if err != nil {
			t.Fatal(err)
		}
		z, err := zip.NewReader(bytes.NewReader(b), int64(len(b)))
		if err != nil {
			t.Fatal(err)
		}
		r, err := z.Open("optional/conversation-local-capture.bin")
		if err != nil {
			t.Fatal(err)
		}
		var payload struct {
			ID string `json:"conversation_id"`
		}
		err = json.NewDecoder(r).Decode(&payload)
		r.Close()
		if err != nil || payload.ID != "chat-exporter-capture-v1:"+hash([]byte(raw)) {
			t.Fatal("wrong namespace", err)
		}
	}
}

type failingReader struct{}

func (failingReader) Read([]byte) (int, error) { return 0, io.ErrUnexpectedEOF }
func TestReadError(t *testing.T) {
	if b, err := pack(failingReader{}); err == nil || b != nil {
		t.Fatal("read failure ignored")
	}
}

func FuzzPack(f *testing.F) {
	f.Add(fixture)
	f.Add("{")
	f.Fuzz(func(t *testing.T, input string) {
		b, err := pack(strings.NewReader(input))
		if err != nil {
			if b != nil {
				t.Fatal("partial output on error")
			}
			return
		}
		z, err := zip.NewReader(bytes.NewReader(b), int64(len(b)))
		if err != nil {
			t.Fatal(err)
		}
		r, err := z.Open("source/capture.json")
		if err != nil {
			t.Fatal(err)
		}
		defer r.Close()
		got, err := io.ReadAll(r)
		if err != nil || string(got) != input {
			t.Fatal("raw custody lost", err)
		}
	})
}
