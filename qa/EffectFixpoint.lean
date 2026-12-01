import Lean

namespace EffectFixpoint

-- Calls point caller -> callee; effects propagate in the opposite direction.
abbrev Edge := Nat × Nat
abbrev Fact := Nat × Nat

inductive May (edges : List Edge) (seeds : List Fact) : Nat → Nat → Prop
  | seed {f e} : (f,e) ∈ seeds → May edges seeds f e
  | propagate {f g e} : (f,g) ∈ edges → May edges seeds g e → May edges seeds f e

def step (edges : List Edge) (seeds : List Fact) (state : Nat → Nat → Prop)
    (f e : Nat) : Prop :=
  (f,e) ∈ seeds ∨ ∃ g, (f,g) ∈ edges ∧ state g e

theorem monotone (edges : List Edge) (seeds : List Fact)
    (s t : Nat → Nat → Prop) (h : ∀ f e, s f e → t f e) :
    ∀ f e, step edges seeds s f e → step edges seeds t f e := by
  intro f e he
  rcases he with hs | ⟨g, hg, hx⟩
  · exact Or.inl hs
  · exact Or.inr ⟨g, hg, h g e hx⟩

theorem fixed (edges : List Edge) (seeds : List Fact) (f e : Nat) :
    step edges seeds (May edges seeds) f e ↔ May edges seeds f e := by
  constructor
  · intro h
    rcases h with hs | ⟨g, he, hm⟩
    · exact May.seed hs
    · exact May.propagate he hm
  · intro h
    cases h with
    | seed hs => exact Or.inl hs
    | propagate he hm => exact Or.inr ⟨_, he, hm⟩

theorem least (edges : List Edge) (seeds : List Fact) (s : Nat → Nat → Prop)
    (closed : ∀ f e, step edges seeds s f e → s f e) :
    ∀ f e, May edges seeds f e → s f e := by
  intro f e h
  induction h with
  | seed hs => exact closed _ _ (Or.inl hs)
  | propagate he _ ih => exact closed _ _ (Or.inr ⟨_, he, ih⟩)

#print axioms monotone
#print axioms fixed
#print axioms least

end EffectFixpoint
