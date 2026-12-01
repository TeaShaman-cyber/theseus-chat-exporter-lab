// Synthetic integration witness only: no acquisition, user data or network access.
package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
)

func hash(b []byte) string { d := sha256.Sum256(b); return hex.EncodeToString(d[:]) }
func check(e error) {
	if e != nil {
		panic(e)
	}
}
func marshal(v any) []byte { b, e := json.Marshal(v); check(e); return b }

func main() {
	raw := []byte(`{"title":"synthetic local capture","messages":[{"index":1,"role":"user","content":"same text"},{"index":2,"role":"assistant","content":"answer"},{"index":3,"role":"user","content":"same text"}]}`)
	var input struct {
		Title    string
		Messages []struct {
			Index         int
			Role, Content string
		}
	}
	check(json.Unmarshal(raw, &input))
	messages := make([]any, 0, len(input.Messages))
	for _, m := range input.Messages {
		messages = append(messages, map[string]any{"author": map[string]string{"role": m.Role}, "content": map[string]any{"content_type": "text", "parts": []string{m.Content}}, "metadata": map[string]any{"session_search_order": m.Index, "observed_identity": "unknown"}})
	}
	// An isolated capture is not a provider conversation identity.
	session := "chat-exporter-capture-v1:" + hash(raw)
	payload := marshal(map[string]any{"conversation_id": session, "title": input.Title, "messages": messages, "page_info": map[string]bool{"has_previous_page": true, "has_next_page": true}})
	member := "optional/conversation-local-capture.bin"
	rawname := "source/capture.json"
	files := []map[string]any{{"name": member, "bytes": len(payload), "sha256": hash(payload)}, {"name": rawname, "bytes": len(raw), "sha256": hash(raw)}}
	manifest := marshal(map[string]any{"schema": "theseus.session-search.chat-exporter-child.v1", "source_adapter": "chat-exporter", "source_export_sha256": hash(raw), "source_export_bytes": len(raw), "session_id": session, "capture_scope": "PARTIAL_SECONDARY_COPY", "files": files})
	var buf bytes.Buffer
	writer := zip.NewWriter(&buf)
	for _, f := range []struct {
		name string
		data []byte
	}{{member, payload}, {rawname, raw}, {"manifest.json", manifest}} {
		x, e := writer.Create(f.name)
		check(e)
		_, e = x.Write(f.data)
		check(e)
	}
	check(writer.Close())
	check(os.WriteFile(os.Args[1], buf.Bytes(), 0600))
	fmt.Println("artifact_sha256", hash(buf.Bytes()), "raw_sha256", hash(raw))
}
