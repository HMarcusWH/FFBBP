import FFBBP.Foundations.FiniteLaw

namespace FFBBP.FiniteLaw.Arithmetic

/- Reusable constructive arithmetic. Previously accepted helper bodies
   are exposed here as separately audited support declarations. Earlier
   modules and their private proof bodies are not refactored. -/

theorem repairAddCongr {a b c d : Nat} (h : a = b) (g : c = d) :
    a + c = b + d :=
  (congrArg (fun x : Nat => x + c) h).trans (congrArg (fun x : Nat => b + x) g)

theorem repairSubCancel (a b : Nat) : (a + b) - b = a := by
  induction b with
  | zero => rfl
  | succ b ih =>
    exact (Nat.succ_sub_succ (a + b) b).trans ih

theorem repairSubSelfAdd (a b : Nat) : a - (a + b) = 0 := by
  induction b with
  | zero => exact Nat.sub_self a
  | succ b ih => exact congrArg Nat.pred ih

theorem repairSubZeroOfLe {a b : Nat} (h : a ≤ b) : a - b = 0 := by
  obtain ⟨k, hk⟩ := Nat.le.dest h
  exact Eq.mp (congrArg (fun x : Nat => a - x = 0) hk) (repairSubSelfAdd a k)

theorem repairAddSubOfLe {a b : Nat} (h : a ≤ b) : a + (b - a) = b := by
  obtain ⟨k, hk⟩ := Nat.le.dest h
  calc
    a + (b - a) = a + ((k + a) - a) :=
      congrArg (fun x : Nat => a + (x - a)) (hk.symm.trans (Nat.add_comm a k))
    _ = a + k := congrArg (fun x : Nat => a + x) (repairSubCancel k a)
    _ = b := hk

theorem repairMulLeRight {a b : Nat} (h : a ≤ b) (k : Nat) :
    a * k ≤ b * k := by
  induction k with
  | zero => exact Nat.le_refl 0
  | succ k ih => exact Nat.add_le_add ih h

theorem repairMulLeLeft {a b : Nat} (h : a ≤ b) (k : Nat) :
    k * a ≤ k * b := by
  rw [Nat.mul_comm k a, Nat.mul_comm k b]
  exact repairMulLeRight h k

theorem repairMulAdd (a b c : Nat) : a * (b + c) = a * b + a * c := by
  induction c with
  | zero => rfl
  | succ c ih =>
    change a * (b + c) + a = a * b + (a * c + a)
    exact (congrArg (fun x : Nat => x + a) ih).trans
      (Nat.add_assoc (a * b) (a * c) a)

theorem repairMulAssoc (a b c : Nat) : (a * b) * c = a * (b * c) := by
  induction c with
  | zero => rfl
  | succ c ih =>
    change (a * b) * c + a * b = a * (b * c + b)
    exact (congrArg (fun x : Nat => x + a * b) ih).trans
      (repairMulAdd a (b * c) b).symm

theorem addFour (a b c d : Nat) :
    (a + b) + (c + d) = (a + c) + (b + d) := by
  calc
    _ = a + (b + (c + d)) := Nat.add_assoc a b (c + d)
    _ = a + ((b + c) + d) :=
      congrArg (fun x : Nat => a + x) (Nat.add_assoc b c d).symm
    _ = a + ((c + b) + d) :=
      congrArg (fun x : Nat => a + (x + d)) (Nat.add_comm b c)
    _ = a + (c + (b + d)) :=
      congrArg (fun x : Nat => a + x) (Nat.add_assoc c b d)
    _ = (a + c) + (b + d) := (Nat.add_assoc a c (b + d)).symm

theorem addMul (a b c : Nat) : (a + b) * c = a * c + b * c := by
  calc
    _ = c * (a + b) := Nat.mul_comm (a + b) c
    _ = c * a + c * b := repairMulAdd c a b
    _ = a * c + b * c := repairAddCongr (Nat.mul_comm c a) (Nat.mul_comm c b)

theorem mulSwap (a b c : Nat) : a * (b * c) = b * (a * c) := by
  calc
    _ = (a * b) * c := (repairMulAssoc a b c).symm
    _ = (b * a) * c := congrArg (fun x : Nat => x * c) (Nat.mul_comm a b)
    _ = b * (a * c) := repairMulAssoc b a c

theorem mulLtRight {a b k : Nat} (h : a < b) (hk : 0 < k) :
    a * k < b * k := by
  cases k with
  | zero => exact False.elim (Nat.not_lt_zero 0 hk)
  | succ k =>
    change a * k + a < b * k + b
    exact Nat.lt_of_le_of_lt
      (Nat.add_le_add_right (repairMulLeRight (Nat.le_of_lt h) k) a)
      (Nat.add_lt_add_left h (b * k))

theorem cancelMulRight {a b k : Nat} (hk : 0 < k) (h : a * k ≤ b * k) :
    a ≤ b := by
  cases Nat.lt_or_ge b a with
  | inl hlt => exact False.elim ((Nat.not_le_of_lt (mulLtRight hlt hk)) h)
  | inr hle => exact hle

theorem mulCongr {a b c d : Nat} (h : a = b) (g : c = d) :
    a * c = b * d :=
  (congrArg (fun z : Nat => z * c) h).trans
    (congrArg (fun z : Nat => b * z) g)

theorem mulRightSwap (a b c : Nat) : (a * b) * c = (a * c) * b := by
  calc
    _ = a * (b * c) := repairMulAssoc _ _ _
    _ = a * (c * b) := congrArg (fun z : Nat => a * z) (Nat.mul_comm b c)
    _ = _ := (repairMulAssoc _ _ _).symm

theorem mulFour (a b c d : Nat) :
    (a * b) * (c * d) = (a * c) * (b * d) := by
  calc
    _ = a * (b * (c * d)) := repairMulAssoc _ _ _
    _ = a * (c * (b * d)) := congrArg (fun z : Nat => a * z) (mulSwap b c d)
    _ = _ := (repairMulAssoc _ _ _).symm

theorem cancelMulEqRight {a b k : Nat} (hk : 0 < k) (h : a * k = b * k) :
    a = b :=
  Nat.le_antisymm (cancelMulRight hk (Nat.le_of_eq h))
    (cancelMulRight hk (Nat.le_of_eq h.symm))

theorem positiveMulLeft {a b : Nat} (h : 0 < a * b) : 0 < a := by
  cases a with
  | zero =>
    exact False.elim (Nat.not_lt_zero 0
      (Eq.mp (congrArg (fun n : Nat => 0 < n) (Nat.zero_mul b)) h))
  | succ a => exact Nat.zero_lt_succ a

end FFBBP.FiniteLaw.Arithmetic
