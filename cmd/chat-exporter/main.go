package main

import (
	"encoding/json"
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

func run(in io.Reader, out io.Writer) error {
	dec := json.NewDecoder(in)
	dec.DisallowUnknownFields()
	var input []evidence.Observation
	if err := dec.Decode(&input); err != nil {
		return err
	}
	if input == nil {
		return errors.New("expected an array of observations")
	}
	var extra json.RawMessage
	if err := dec.Decode(&extra); err != io.EOF {
		return errors.New("expected exactly one JSON document")
	}
	observations, err := evidence.Reconcile(input)
	if err != nil {
		return err
	}
	return json.NewEncoder(out).Encode(result{Coverage: "unknown", Observations: observations})
}

func main() {
	if err := run(os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "offline export failed:", err)
		os.Exit(1)
	}
}
