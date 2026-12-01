import Lean

namespace SignedBounds

def min64 : Int := -9223372036854775808
def max64 : Int := 9223372036854775807
def wrap64 (x : Int) : Int := (x + 9223372036854775808) % 18446744073709551616 - 9223372036854775808

theorem wrap_range (x : Int) : min64 ≤ wrap64 x ∧ wrap64 x ≤ max64 := by
  have hn := Int.emod_nonneg (x + 9223372036854775808) (by decide : (18446744073709551616 : Int) ≠ 0)
  have ht := Int.emod_lt_of_pos (x + 9223372036854775808) (by decide : (18446744073709551616 : Int) > 0)
  unfold min64 max64 wrap64
  omega

def readBound (limit : Int) : Int :=
  let n := wrap64 (limit + 1)
  if n ≤ 0 then max64 else n

-- Arithmetic abstraction only, not a proof of the Go implementation.
theorem guarded_bound (limit : Int) : 1 ≤ readBound limit ∧ readBound limit ≤ max64 := by
  unfold readBound
  dsimp only
  split
  · decide
  · have h := wrap_range (limit + 1)
    omega

theorem old_max_wraps : wrap64 (max64 + 1) = min64 := by decide
theorem new_max_saturates : readBound max64 = max64 := by decide
theorem duration_adjacent_boundaries :
    0 < wrap64 (9223372036 * 1000000000) ∧
    wrap64 (9223372037 * 1000000000) < 0 := by decide

#print axioms wrap_range
#print axioms guarded_bound
#print axioms old_max_wraps
#print axioms new_max_saturates
#print axioms duration_adjacent_boundaries

end SignedBounds
