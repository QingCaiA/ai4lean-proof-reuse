import Std

-- Both scored endpoints come from this one module.
namespace Facts

theorem right (n : Nat) : n + 0 = n := Nat.add_zero n
theorem left (n : Nat) : 0 + n = n := Nat.zero_add n

end Facts
