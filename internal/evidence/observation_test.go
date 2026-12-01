package evidence

import (
	"errors"
	"reflect"
	"testing"
)

func TestReconcile(t *testing.T) {
	a := Observation{Source: "s", Conversation: "c", Message: "m", Text: "first"}
	b := Observation{Source: "s", Conversation: "other", Message: "m", Text: "second"}
	c := Observation{Source: "other", Conversation: "c", Message: "m", Text: "third"}
	d := Observation{Source: "s", Conversation: "c", Message: "other", Text: "first"}
	cases := []struct {
		name        string
		input, want []Observation
		err         error
	}{
		{"empty", nil, []Observation{}, nil},
		{"duplicates and source isolation", []Observation{a, a, b, c, d, b}, []Observation{a, b, c, d}, nil},
		{"conflict", []Observation{a, {Source: "s", Conversation: "c", Message: "m", Text: "changed"}}, nil, ErrConflict},
		{"missing source", []Observation{{Conversation: "c", Message: "m"}}, nil, ErrIdentity},
		{"missing conversation", []Observation{{Source: "s", Message: "m"}}, nil, ErrIdentity},
		{"missing message", []Observation{{Source: "s", Conversation: "c"}}, nil, ErrIdentity},
		{"empty text is evidence", []Observation{{Source: "s", Conversation: "c", Message: "empty"}}, []Observation{{Source: "s", Conversation: "c", Message: "empty"}}, nil},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			got, err := Reconcile(tc.input)
			if !errors.Is(err, tc.err) || !reflect.DeepEqual(got, tc.want) {
				t.Fatalf("got %#v, %v; want %#v, %v", got, err, tc.want, tc.err)
			}
		})
	}
}

func FuzzReconcileIdempotent(f *testing.F) {
	f.Add("x", "y", "z", "hello")
	f.Add("a:b", "c", "d", "")
	f.Fuzz(func(t *testing.T, s, c, m, body string) {
		o := Observation{Source: s, Conversation: c, Message: m, Text: body}
		got, err := Reconcile([]Observation{o, o})
		if s == "" || c == "" || m == "" {
			if !errors.Is(err, ErrIdentity) {
				t.Fatal("missing identity accepted")
			}
			return
		}
		if err != nil || len(got) != 1 || got[0] != o {
			t.Fatal("duplicate not reconciled")
		}
		again, err := Reconcile(got)
		if err != nil || !reflect.DeepEqual(got, again) {
			t.Fatal("not idempotent")
		}
	})
}
