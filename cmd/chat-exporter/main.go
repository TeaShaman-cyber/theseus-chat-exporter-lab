package main

import (
	"encoding/json"
	"encoding/json/jsontext"
	jsonv2 "encoding/json/v2"
	"errors"
	"fmt"
	"io"
	"os"

	"github.com/TeaShaman-cyber/theseus-chat-exporter-lab/internal/evidence"
)

type result struct {
	Coverage     string                 `json:"coverage"`
	Observations []evidence.Observation `json:"observations"`
}

const maxInputBytes = 8 * 1024 * 1024

func run(in io.Reader, out io.Writer) error {
	raw, err := io.ReadAll(io.LimitReader(in, maxInputBytes+1))
	if err != nil {
		return err
	}
	if len(raw) > maxInputBytes {
		return errors.New("offline document exceeds pilot size limit")
	}
	input, err := decodeObservations(raw)
	if err != nil {
		return err
	}
	observations, err := evidence.Reconcile(input)
	if err != nil {
		return err
	}
	return json.NewEncoder(out).Encode(result{Coverage: "unknown", Observations: observations})
}

// Pointer strings distinguish missing or null values from explicitly empty text.
type wireObservation struct {
	Source       *string `json:"source"`
	Conversation *string `json:"conversation"`
	Message      *string `json:"message"`
	Text         *string `json:"text"`
}

func decodeObservations(raw []byte) ([]evidence.Observation, error) {
	var wire []wireObservation
	if err := jsonv2.Unmarshal(raw, &wire, jsonv2.RejectUnknownMembers(true),
		jsontext.AllowDuplicateNames(false), jsontext.AllowInvalidUTF8(false)); err != nil {
		return nil, err
	}
	if wire == nil {
		return nil, errors.New("expected an array of observations")
	}
	input := make([]evidence.Observation, 0, len(wire))
	for _, o := range wire {
		if o.Source == nil || o.Conversation == nil || o.Message == nil || o.Text == nil {
			return nil, errors.New("all observation fields must be strings")
		}
		input = append(input, evidence.Observation{Source: *o.Source, Conversation: *o.Conversation, Message: *o.Message, Text: *o.Text})
	}
	return input, nil
}

func main() {
	if err := run(os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "offline export failed:", err)
		os.Exit(1)
	}
}
