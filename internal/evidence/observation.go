// Package evidence reconciles observations from explicitly provided offline sources.
package evidence

import "errors"

var (
	ErrIdentity = errors.New("missing source, conversation or message identity")
	ErrConflict = errors.New("conflicting observations for the same identity")
)

type Observation struct {
	Source       string `json:"source"`
	Conversation string `json:"conversation"`
	Message      string `json:"message"`
	Text         string `json:"text"`
}

type identity struct{ source, conversation, message string }

// Reconcile preserves input order, removes exact duplicates and rejects ambiguous identity.
// A successful result does not establish completeness of source history.
func Reconcile(input []Observation) ([]Observation, error) {
	seen := make(map[identity]string)
	result := make([]Observation, 0, len(input))
	for _, o := range input {
		if o.Source == "" || o.Conversation == "" || o.Message == "" {
			return nil, ErrIdentity
		}
		key := identity{o.Source, o.Conversation, o.Message}
		if previous, exists := seen[key]; exists {
			if previous != o.Text {
				return nil, ErrConflict
			}
			continue
		}
		seen[key] = o.Text
		result = append(result, o)
	}
	return result, nil
}
