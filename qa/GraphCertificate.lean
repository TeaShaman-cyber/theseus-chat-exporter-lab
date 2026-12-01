import Lean

namespace GraphCertificate

abbrev Edge := Nat × Nat

-- Abstract directed graph reachability (not runtime feasibility).
inductive Reach (edges : List Edge) (root : Nat) : Nat → Prop
  | refl : Reach edges root root
  | step {a b : Nat} : Reach edges root a → (a,b) ∈ edges → Reach edges root b

theorem closed_contains_reachable (edges : List Edge) (root : Nat) (members : List Nat)
    (start : root ∈ members)
    (closed : ∀ a b, (a,b) ∈ edges → a ∈ members → b ∈ members)
    {v : Nat} (path : Reach edges root v) : v ∈ members := by
  induction path with
  | refl => exact start
  | step path edge ih => exact closed _ _ edge ih

def walk (edges : List Edge) (seen : List Nat) : List Edge → Option (List Nat)
  | [] => some seen
  | (a,b)::rest =>
    if a ∈ seen ∧ (a,b) ∈ edges then walk edges (b::seen) rest else none

theorem walk_sound (edges : List Edge) (root : Nat) (ws : List Edge)
    (seen result : List Nat)
    (known : ∀ v ∈ seen, Reach edges root v)
    (ok : walk edges seen ws = some result) :
    ∀ v ∈ result, Reach edges root v := by
  induction ws generalizing seen with
  | nil =>
    simp [walk] at ok
    subst seen
    exact known
  | cons w rest ih =>
    rcases w with ⟨a,b⟩
    simp only [walk] at ok
    split at ok
    next h =>
      apply ih (b::seen) ?_ ok
      intro v hv
      simp only [List.mem_cons] at hv
      rcases hv with rfl | hv
      · exact Reach.step (known a h.1) h.2
      · exact known v hv
    next h => contradiction

-- A finite certificate checks root membership, successor closure, and an
-- ordered list of actual graph edges witnessing every claimed vertex.
def check (edges : List Edge) (root : Nat) (members : List Nat) (witness : List Edge) : Bool :=
  members.contains root &&
  edges.all (fun e => !members.contains e.1 || members.contains e.2) &&
  match walk edges [root] witness with
  | none => false
  | some seen => members.all (fun v => seen.contains v)

theorem check_exact (edges : List Edge) (root : Nat) (members : List Nat)
    (witness : List Edge) (valid : check edges root members witness = true) :
    ∀ v, v ∈ members ↔ Reach edges root v := by
  simp only [check, Bool.and_eq_true] at valid
  rcases valid with ⟨⟨start,closed⟩,w⟩
  intro v
  constructor
  · intro hv
    cases h : walk edges [root] witness with
    | none => simp [h] at w
    | some seen =>
      simp only [h, List.all_eq_true, List.contains_iff_mem] at w
      exact walk_sound edges root witness [root] seen
        (by intro x hx; simp at hx; subst x; exact Reach.refl)
        h v (w v hv)
  · intro path
    apply closed_contains_reachable edges root members (List.contains_iff_mem.mp start) ?_ path
    intro a b he ha
    have hc := List.all_eq_true.mp closed (a,b) he
    simpa [List.contains_iff_mem, ha] using hc

end GraphCertificate

-- Small negative controls are kernel-decided: missing reachable vertex or
-- an invented edge must not pass.
example : GraphCertificate.check [(1,2)] 1 [1,2] [(1,2)] = true := by decide
example : GraphCertificate.check [(1,2)] 1 [1] [] = false := by decide
example : GraphCertificate.check [(1,2)] 1 [1,2,3] [(1,2),(2,3)] = false := by decide
