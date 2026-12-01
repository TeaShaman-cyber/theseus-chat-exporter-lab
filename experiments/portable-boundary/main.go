// Offline adapter for explicitly supplied, manually prepared local snapshots.
package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"encoding/json/jsontext"
	jsonv2 "encoding/json/v2"
	"errors"
	"fmt"
	"io"
	"os"
)

const maxInput = 8 << 20

type snapshot struct {
	Title    *string   `json:"title"`
	Messages []message `json:"messages"`
}
type message struct {
	Index   *int    `json:"index"`
	Role    *string `json:"role"`
	Content *string `json:"content"`
}
type member struct {
	Name   string `json:"name"`
	Bytes  int    `json:"bytes"`
	SHA256 string `json:"sha256"`
}
type zipEntry struct {
	name string
	data []byte
}

func hash(b []byte) string { d := sha256.Sum256(b); return hex.EncodeToString(d[:]) }

func decode(raw []byte) (snapshot, error) {
	var s snapshot
	if err := jsonv2.Unmarshal(raw, &s, jsonv2.RejectUnknownMembers(true), jsontext.AllowDuplicateNames(false), jsontext.AllowInvalidUTF8(false)); err != nil {
		return snapshot{}, errors.New("invalid or ambiguous snapshot JSON")
	}
	if s.Title == nil || len(s.Messages) == 0 {
		return snapshot{}, errors.New("title and nonempty messages required")
	}
	for i, m := range s.Messages {
		if m.Index == nil || *m.Index != i+1 || m.Role == nil || m.Content == nil {
			return snapshot{}, fmt.Errorf("missing field or nonconsecutive index at position %d", i+1)
		}
		switch *m.Role {
		case "user", "assistant", "unknown":
		default:
			return snapshot{}, fmt.Errorf("unsupported role at position %d", i+1)
		}
	}
	return s, nil
}

func pack(in io.Reader) ([]byte, error) {
	raw, err := io.ReadAll(io.LimitReader(in, maxInput+1))
	if err != nil {
		return nil, err
	}
	if len(raw) > maxInput {
		return nil, errors.New("snapshot exceeds 8 MiB")
	}
	s, err := decode(raw)
	if err != nil {
		return nil, err
	}
	return archive(raw, s)
}

func archive(raw []byte, s snapshot) ([]byte, error) {
	messages := make([]any, 0, len(s.Messages))
	for _, m := range s.Messages {
		messages = append(messages, map[string]any{"author": map[string]string{"role": *m.Role}, "content": map[string]any{"content_type": "text", "parts": []string{*m.Content}}, "metadata": map[string]any{"session_search_order": *m.Index, "observed_identity": "unknown"}})
	}
	session := "chat-exporter-capture-v1:" + hash(raw)
	payload, err := json.Marshal(map[string]any{"conversation_id": session, "title": *s.Title, "messages": messages, "page_info": map[string]bool{"has_previous_page": true, "has_next_page": true}})
	if err != nil {
		return nil, err
	}
	entries := []zipEntry{{"optional/conversation-local-capture.bin", payload}, {"source/capture.json", raw}}
	files := make([]member, 0, len(entries))
	for _, e := range entries {
		files = append(files, member{e.name, len(e.data), hash(e.data)})
	}
	manifest, err := json.Marshal(map[string]any{"schema": "theseus.session-search.chat-exporter-child.v1", "source_adapter": "chat-exporter", "source_export_sha256": hash(raw), "source_export_bytes": len(raw), "session_id": session, "capture_scope": "PARTIAL_SECONDARY_COPY", "files": files})
	if err != nil {
		return nil, err
	}
	return zipBytes(append(entries, zipEntry{"manifest.json", manifest}))
}

func zipBytes(entries []zipEntry) ([]byte, error) {
	var buf bytes.Buffer
	writer := zip.NewWriter(&buf)
	for _, f := range entries {
		x, err := writer.Create(f.name)
		if err != nil {
			return nil, err
		}
		if _, err = x.Write(f.data); err != nil {
			return nil, err
		}
	}
	if err := writer.Close(); err != nil {
		return nil, err
	}
	return buf.Bytes(), nil
}

func writeExclusive(path string, data []byte) error {
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return err
	}
	_, werr := f.Write(data)
	cerr := f.Close()
	if err = errors.Join(werr, cerr); err != nil {
		return errors.Join(err, os.Remove(path))
	}
	return nil
}

func run(args []string) error {
	if len(args) != 2 {
		return errors.New("usage: portable-boundary INPUT.json OUTPUT.zip")
	}
	f, err := os.Open(args[0])
	if err != nil {
		return err
	}
	defer f.Close()
	b, err := pack(f)
	if err != nil {
		return err
	}
	return writeExclusive(args[1], b)
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
