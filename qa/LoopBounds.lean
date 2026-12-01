import Lean

namespace LoopBounds

-- Arithmetic lemma: a unit increment is representable whenever its
-- input is in the inductive interval and below the machine maximum.
theorem increment_safe (mn mx lo hi x : Int)
    (hlo : mn ≤ lo) (hx : lo ≤ x ∧ x ≤ hi) (hguard : x < mx) :
    mn ≤ x + 1 ∧ x + 1 ≤ mx := by omega

-- On every returning latch the post-guard bounds the next header value,
-- while a positive unit increment preserves the lower bound.
theorem preserves (lo hi x cap : Int)
    (hx : lo ≤ x ∧ x ≤ hi) (hpost : x + 1 ≤ cap) (hcap : cap ≤ hi) :
    lo ≤ x + 1 ∧ x + 1 ≤ hi := by omega

-- Model of arbitrary finite sequences of returning iterations.
-- Each latch carries its own guard and representability evidence.
inductive Reach (lo hi mn mx : Int) : Int → Prop
  | entry (x : Int) (h : lo ≤ x ∧ x ≤ hi) : Reach lo hi mn mx x
  | latch (x cap : Int) (prev : Reach lo hi mn mx x)
      (guard : x < mx) (post : x + 1 ≤ cap) (capBound : cap ≤ hi) :
      Reach lo hi mn mx (x + 1)

theorem invariant {lo hi mn mx x : Int} (r : Reach lo hi mn mx x) :
    lo ≤ x ∧ x ≤ hi := by
  induction r with
  | entry x h => exact h
  | latch x cap prev guard post capBound ih =>
    exact preserves lo hi x cap ih post capBound

theorem any_iteration_safe {lo hi mn mx x : Int}
    (r : Reach lo hi mn mx x) (hlo : mn ≤ lo) (hguard : x < mx) :
    mn ≤ x + 1 ∧ x + 1 ≤ mx :=
  increment_safe mn mx lo hi x hlo (invariant r) hguard

#print axioms increment_safe
#print axioms preserves
#print axioms invariant
#print axioms any_iteration_safe
end LoopBounds
