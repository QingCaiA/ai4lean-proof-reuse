import Facts

/- A controlled analogue of the proof-reuse experiment.
   Count references to the two theorems in Facts. Corresponding clients
   in the two versions have literally the same statements.
   Reachability is syntactic. It does not imply mathematical necessity. -/

-- The declaration kind matters: a theorem-only graph cannot follow this def.
def bridge (n : Nat) : n = 0 + n := (Facts.left n).symm

namespace Packed

theorem pair (n : Nat) : n + 0 = n ∧ 0 + n = n :=
  ⟨Facts.right n, Facts.left n⟩

theorem direct (n : Nat) : n + 0 = n := (pair n).1

theorem chain (n : Nat) : n + 0 = 0 + n :=
  (pair n).1.trans (bridge n)

end Packed

namespace Split

-- Only the producer of the first equality changes.
theorem direct (n : Nat) : n + 0 = n := Facts.right n

theorem chain (n : Nat) : n + 0 = 0 + n :=
  (Facts.right n).trans (bridge n)

end Split
