import FFBBP.Foundations.FiniteProbability

namespace FFBBP.StatisticalLimits

/- Private copies of previously accepted constructive arithmetic helpers,
   retained here to avoid simultaneous refactoring of accepted modules. -/
private theorem repairAddCongr {a b c d : Nat} (h : a = b) (g : c = d) :
    a + c = b + d :=
  (congrArg (fun x : Nat => x + c) h).trans (congrArg (fun x : Nat => b + x) g)

private theorem repairSubCancel (a b : Nat) : (a + b) - b = a := by
  induction b with
  | zero => rfl
  | succ b ih =>
    exact (Nat.succ_sub_succ (a + b) b).trans ih

private theorem repairSubSelfAdd (a b : Nat) : a - (a + b) = 0 := by
  induction b with
  | zero => exact Nat.sub_self a
  | succ b ih => exact congrArg Nat.pred ih

private theorem repairSubZeroOfLe {a b : Nat} (h : a ≤ b) : a - b = 0 := by
  obtain ⟨k, hk⟩ := Nat.le.dest h
  exact Eq.mp (congrArg (fun x : Nat => a - x = 0) hk) (repairSubSelfAdd a k)

private theorem repairAddSubOfLe {a b : Nat} (h : a ≤ b) : a + (b - a) = b := by
  obtain ⟨k, hk⟩ := Nat.le.dest h
  calc
    a + (b - a) = a + ((k + a) - a) :=
      congrArg (fun x : Nat => a + (x - a)) (hk.symm.trans (Nat.add_comm a k))
    _ = a + k := congrArg (fun x : Nat => a + x) (repairSubCancel k a)
    _ = b := hk

private theorem repairMulLeRight {a b : Nat} (h : a ≤ b) (k : Nat) :
    a * k ≤ b * k := by
  induction k with
  | zero => exact Nat.le_refl 0
  | succ k ih => exact Nat.add_le_add ih h

private theorem repairMulLeLeft {a b : Nat} (h : a ≤ b) (k : Nat) :
    k * a ≤ k * b := by
  rw [Nat.mul_comm k a, Nat.mul_comm k b]
  exact repairMulLeRight h k

private theorem repairMulAdd (a b c : Nat) : a * (b + c) = a * b + a * c := by
  induction c with
  | zero => rfl
  | succ c ih =>
    change a * (b + c) + a = a * b + (a * c + a)
    exact (congrArg (fun x : Nat => x + a) ih).trans
      (Nat.add_assoc (a * b) (a * c) a)

private theorem repairMulAssoc (a b c : Nat) : (a * b) * c = a * (b * c) := by
  induction c with
  | zero => rfl
  | succ c ih =>
    change (a * b) * c + a * b = a * (b * c + b)
    exact (congrArg (fun x : Nat => x + a * b) ih).trans
      (repairMulAdd a (b * c) b).symm

private theorem addFour (a b c d : Nat) :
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

private theorem addMul (a b c : Nat) : (a + b) * c = a * c + b * c := by
  calc
    _ = c * (a + b) := Nat.mul_comm (a + b) c
    _ = c * a + c * b := repairMulAdd c a b
    _ = a * c + b * c := repairAddCongr (Nat.mul_comm c a) (Nat.mul_comm c b)

private theorem mulSwap (a b c : Nat) : a * (b * c) = b * (a * c) := by
  calc
    _ = (a * b) * c := (repairMulAssoc a b c).symm
    _ = (b * a) * c := congrArg (fun x : Nat => x * c) (Nat.mul_comm a b)
    _ = b * (a * c) := repairMulAssoc b a c

private theorem cancelRight (a b c : Nat) : b + a ≤ c + a → b ≤ c := by
  induction a with
  | zero => intro h; exact h
  | succ a ih =>
    intro h
    exact ih (Nat.le_of_succ_le_succ h)

private theorem cancelLeft (a b c : Nat) (h : a + b ≤ a + c) : b ≤ c := by
  have hh : b + a ≤ c + a := by
    rw [Nat.add_comm b a, Nat.add_comm c a]
    exact h
  exact cancelRight a b c hh

private theorem subLeFromAdd {a b k : Nat} (h : a ≤ b + k) : a - b ≤ k := by
  cases Nat.le_total a b with
  | inl hab =>
    rw [repairSubZeroOfLe hab]
    exact Nat.zero_le k
  | inr hba =>
    have hs : b + (a - b) = a := repairAddSubOfLe hba
    exact cancelLeft b (a - b) k
      (Eq.mp (congrArg (fun x : Nat => x ≤ b + k) hs.symm) h)

private theorem repairPowLe {a b : Nat} (h : a ≤ b) (n : Nat) :
    a ^ n ≤ b ^ n := by
  induction n with
  | zero => exact Nat.le_refl 1
  | succ n ih =>
    exact Nat.le_trans (repairMulLeRight ih a) (repairMulLeLeft h (b ^ n))

private theorem repairMulPow (a b k : Nat) : (a * b) ^ k = a ^ k * b ^ k := by
  induction k with
  | zero => rfl
  | succ k ih =>
    change (a * b) ^ k * (a * b) = (a ^ k * a) * (b ^ k * b)
    calc
      _ = (a ^ k * b ^ k) * (a * b) := congrArg (fun x : Nat => x * (a * b)) ih
      _ = a ^ k * (b ^ k * (a * b)) := repairMulAssoc (a ^ k) (b ^ k) (a * b)
      _ = a ^ k * ((b ^ k * a) * b) :=
        congrArg (fun x : Nat => a ^ k * x) (repairMulAssoc (b ^ k) a b).symm
      _ = a ^ k * ((a * b ^ k) * b) :=
        congrArg (fun x : Nat => a ^ k * (x * b)) (Nat.mul_comm (b ^ k) a)
      _ = a ^ k * (a * (b ^ k * b)) :=
        congrArg (fun x : Nat => a ^ k * x) (repairMulAssoc a (b ^ k) b)
      _ = (a ^ k * a) * (b ^ k * b) :=
        (repairMulAssoc (a ^ k) a (b ^ k * b)).symm

private theorem powerAdd (a b c : Nat) : a ^ (b + c) = a ^ b * a ^ c := by
  induction c with
  | zero => exact (Nat.mul_one (a ^ b)).symm
  | succ c ih =>
    change a ^ (b + c) * a = a ^ b * (a ^ c * a)
    exact (congrArg (fun z : Nat => z * a) ih).trans
      (repairMulAssoc (a ^ b) (a ^ c) a)

private theorem powerMul (a b k : Nat) : a ^ (b * k) = (a ^ b) ^ k := by
  induction k with
  | zero => rfl
  | succ k ih =>
    change a ^ (b * k + b) = (a ^ b) ^ k * a ^ b
    exact (powerAdd a (b * k) b).trans
      (congrArg (fun z : Nat => z * a ^ b) ih)

private theorem powerExponentLe {a b c : Nat} (ha : 0 < a) (h : b ≤ c) :
    a ^ b ≤ a ^ c := by
  obtain ⟨v, hv⟩ := Nat.le.dest h
  have hp : 1 ≤ a ^ v := Nat.pow_pos ha
  calc
    _ = a ^ b * 1 := (Nat.mul_one _).symm
    _ ≤ a ^ b * a ^ v := repairMulLeLeft hp _
    _ = a ^ (b + v) := (powerAdd a b v).symm
    _ = a ^ c := congrArg (fun z : Nat => a ^ z) hv

private theorem mulLtRight {a b k : Nat} (h : a < b) (hk : 0 < k) :
    a * k < b * k := by
  cases k with
  | zero => exact False.elim (Nat.not_lt_zero 0 hk)
  | succ k =>
    change a * k + a < b * k + b
    exact Nat.lt_of_le_of_lt
      (Nat.add_le_add_right (repairMulLeRight (Nat.le_of_lt h) k) a)
      (Nat.add_lt_add_left h (b * k))

private theorem cancelMulRight {a b k : Nat} (hk : 0 < k) (h : a * k ≤ b * k) :
    a ≤ b := by
  cases Nat.lt_or_ge b a with
  | inl hlt => exact False.elim ((Nat.not_le_of_lt (mulLtRight hlt hk)) h)
  | inr hle => exact hle

/-- M07.02: an exact finite head/tail count criterion for likelihood
    growth in the two misspecified Bernoulli candidates. The likelihood
    ratio (3/4)^h * 2^t is at least (27/16)^k whenever h ≤ 3k and
    t ≥ 2k. No logarithm, probability law, or strong-law limit is used. -/
theorem m07_misspecifiedGrowthCounts (h t k : Nat)
    (hh : h ≤ 3 * k) (ht : 2 * k ≤ t) :
    0 < (4 : Nat) ^ h ∧ 0 < (16 : Nat) ^ k ∧
    (27 : Nat) ^ k * 4 ^ h ≤ 16 ^ k * (3 ^ h * 2 ^ t) := by
  have h3 : (3 : Nat) ^ (3 * k) = 27 ^ k := powerMul 3 3 k
  have h2 : (2 : Nat) ^ (2 * k) = 4 ^ k := powerMul 2 2 k
  have h4 : (4 : Nat) ^ (3 * k) = 64 ^ k := powerMul 4 3 k
  have baseline : (27 : Nat) ^ k * 4 ^ (3 * k) =
      16 ^ k * (3 ^ (3 * k) * 2 ^ (2 * k)) := by
    calc
      _ = 27 ^ k * 64 ^ k := congrArg (fun z : Nat => 27 ^ k * z) h4
      _ = 27 ^ k * (16 ^ k * 4 ^ k) :=
        congrArg (fun z : Nat => 27 ^ k * z) (repairMulPow 16 4 k)
      _ = 16 ^ k * (27 ^ k * 4 ^ k) := mulSwap _ _ _
      _ = 16 ^ k * (3 ^ (3 * k) * 4 ^ k) :=
        congrArg (fun z : Nat => 16 ^ k * (z * 4 ^ k)) h3.symm
      _ = _ := congrArg (fun z : Nat => 16 ^ k * (3 ^ (3 * k) * z)) h2.symm
  obtain ⟨u, hu⟩ := Nat.le.dest hh
  have hp : (3 : Nat) ^ u ≤ 4 ^ u := repairPowLe (by decide) u
  have htail : (2 : Nat) ^ (2 * k) ≤ 2 ^ t := powerExponentLe (by decide) ht
  have hpos : 0 < (4 : Nat) ^ u := Nat.pow_pos (by decide)
  refine ⟨Nat.pow_pos (by decide), Nat.pow_pos (by decide),
    cancelMulRight hpos ?_⟩
  calc
    (27 ^ k * 4 ^ h) * 4 ^ u = 27 ^ k * (4 ^ h * 4 ^ u) := repairMulAssoc _ _ _
    _ = 27 ^ k * 4 ^ (h + u) :=
      congrArg (fun z : Nat => 27 ^ k * z) (powerAdd 4 h u).symm
    _ = 27 ^ k * 4 ^ (3 * k) := congrArg (fun z : Nat => 27 ^ k * 4 ^ z) hu
    _ = 16 ^ k * (3 ^ (3 * k) * 2 ^ (2 * k)) := baseline
    _ = 16 ^ k * (3 ^ (h + u) * 2 ^ (2 * k)) :=
      congrArg (fun z : Nat => 16 ^ k * (3 ^ z * 2 ^ (2 * k))) hu.symm
    _ = 16 ^ k * ((3 ^ h * 3 ^ u) * 2 ^ (2 * k)) :=
      congrArg (fun z : Nat => 16 ^ k * (z * 2 ^ (2 * k))) (powerAdd 3 h u)
    _ = 16 ^ k * (3 ^ h * (3 ^ u * 2 ^ (2 * k))) :=
      congrArg (fun z : Nat => 16 ^ k * z) (repairMulAssoc _ _ _)
    _ ≤ 16 ^ k * (3 ^ h * (4 ^ u * 2 ^ t)) :=
      repairMulLeLeft (repairMulLeLeft
        (Nat.le_trans (repairMulLeRight hp _) (repairMulLeLeft htail _)) _) _
    _ = 16 ^ k * (3 ^ h * (2 ^ t * 4 ^ u)) :=
      congrArg (fun z : Nat => 16 ^ k * (3 ^ h * z)) (Nat.mul_comm _ _)
    _ = 16 ^ k * ((3 ^ h * 2 ^ t) * 4 ^ u) :=
      congrArg (fun z : Nat => 16 ^ k * z) (repairMulAssoc _ _ _).symm
    _ = (16 ^ k * (3 ^ h * 2 ^ t)) * 4 ^ u :=
      (repairMulAssoc _ _ _).symm

/-- A row stores a common-law correct-assignment count and the
    corresponding label's perturbed-law correct-assignment count. -/
abbrev ScoreRow := Nat × Nat

def occurs (r : ScoreRow) : List ScoreRow → Prop
  | [] => False
  | x :: xs => r = x ∨ occurs r xs

def commonScoreSum : List ScoreRow → Nat
  | [] => 0
  | r :: rs => r.1 + commonScoreSum rs

/-- Cross-multiplied lower bound on the error count. Under common
    normalization d > 0 this states error/d ≥ 1 - 1/k - eps/d. -/
def errorBound (k d eps success : Nat) : Prop :=
  k * d ≤ d + k * eps + k * (d - success)

private theorem minimumRow (x : ScoreRow) (xs : List ScoreRow) :
    ∃ m, occurs m (x :: xs) ∧ ∀ y, occurs y (x :: xs) → m.1 ≤ y.1 := by
  induction xs generalizing x with
  | nil =>
    refine ⟨x, Or.inl rfl, ?_⟩
    intro y hy
    change y = x ∨ False at hy
    cases hy with
    | inl h => cases h; exact Nat.le_refl _
    | inr h => exact False.elim h
  | cons y ys ih =>
    obtain ⟨m, hm, hmin⟩ := ih y
    cases Nat.le_total x.1 m.1 with
    | inl h =>
      refine ⟨x, Or.inl rfl, ?_⟩
      intro z hz
      change z = x ∨ occurs z (y :: ys) at hz
      cases hz with
      | inl he => cases he; exact Nat.le_refl _
      | inr he => exact Nat.le_trans h (hmin z he)
    | inr h =>
      refine ⟨m, Or.inr hm, ?_⟩
      intro z hz
      change z = x ∨ occurs z (y :: ys) at hz
      cases hz with
      | inl he => cases he; exact h
      | inr he => exact hmin z he

private theorem sumAtLeast (m : Nat) (rows : List ScoreRow)
    (hall : ∀ r, occurs r rows → m ≤ r.1) :
    rows.length * m ≤ commonScoreSum rows := by
  induction rows with
  | nil => exact Nat.le_of_eq (Nat.zero_mul m)
  | cons r rs ih =>
    change (rs.length + 1) * m ≤ r.1 + commonScoreSum rs
    calc
      _ = rs.length * m + m := Nat.succ_mul _ _
      _ = m + rs.length * m := Nat.add_comm _ _
      _ ≤ r.1 + commonScoreSum rs :=
        Nat.add_le_add (hall r (Or.inl rfl)) (ih (fun y hy => hall y (Or.inr hy)))

private theorem scoreToError {k d eps a b : Nat}
    (hsmall : k * a ≤ d) (hpert : b ≤ a + eps) (hb : b ≤ d) :
    k * b ≤ d + k * eps ∧ errorBound k d eps b := by
  have hs : k * b ≤ d + k * eps := calc
    _ ≤ k * (a + eps) := repairMulLeLeft hpert k
    _ = k * a + k * eps := repairMulAdd k a eps
    _ ≤ _ := Nat.add_le_add_right hsmall _
  refine ⟨hs, ?_⟩
  change k * d ≤ d + k * eps + k * (d - b)
  calc
    _ = k * (b + (d - b)) :=
      congrArg (fun z : Nat => k * z) (repairAddSubOfLe hb).symm
    _ = k * b + k * (d - b) := repairMulAdd k b (d - b)
    _ ≤ _ := Nat.add_le_add_right hs _

private theorem commonScoreBound (x : ScoreRow) (xs : List ScoreRow)
    (d eps : Nat) (hsum : commonScoreSum (x :: xs) = d)
    (hp : ∀ r, occurs r (x :: xs) → r.2 ≤ r.1 + eps ∧ r.2 ≤ d) :
    ∃ r, occurs r (x :: xs) ∧
      (x :: xs).length * r.2 ≤ d + (x :: xs).length * eps ∧
      errorBound (x :: xs).length d eps r.2 := by
  obtain ⟨r, hr, hm⟩ := minimumRow x xs
  have hsmall : (x :: xs).length * r.1 ≤ d :=
    Nat.le_trans (sumAtLeast r.1 (x :: xs) hm) (Nat.le_of_eq hsum)
  have h := scoreToError hsmall (hp r hr).1 (hp r hr).2
  exact ⟨r, hr, h.1, h.2⟩

/-- M12.01: finite k-label common-law score bound with explicit
    per-label perturbation counts. Uniform guessing has numerator one
    for correct assignment and k-1 for error, under denominator k.
    TV-to-score continuity and the limit passage are separate premises
    of the prose result, not proved here. -/
theorem m12_commonLimitScoreBound (x : ScoreRow) (xs : List ScoreRow)
    (d eps : Nat) (hd : 0 < d) (hsum : commonScoreSum (x :: xs) = d)
    (hp : ∀ r, occurs r (x :: xs) → r.2 ≤ r.1 + eps ∧ r.2 ≤ d) :
    0 < d ∧ 0 < (x :: xs).length ∧
    1 + ((x :: xs).length - 1) = (x :: xs).length ∧
    (∃ r, occurs r (x :: xs) ∧
      (x :: xs).length * r.2 ≤ d + (x :: xs).length * eps ∧
      errorBound (x :: xs).length d eps r.2) := by
  have hk : 0 < (x :: xs).length := Nat.zero_lt_succ xs.length
  exact ⟨hd, hk, repairAddSubOfLe hk, commonScoreBound x xs d eps hsum hp⟩

/-- M11.02: two-label specialization of the common-law score bound.
    The count perturbation is an explicit premise; Bernoulli-product
    convergence and the uniform minimax limit remain outside the proof. -/
theorem m11_binaryCommonLimitBound (d eps a b r s : Nat)
    (hd : 0 < d) (hsum : a + b = d)
    (hr : r ≤ a + eps) (hs : s ≤ b + eps) (hrd : r ≤ d) (hsd : s ≤ d) :
    0 < d ∧ (errorBound 2 d eps r ∨ errorBound 2 d eps s) ∧
    (1 : Nat) + 1 = 2 := by
  have hp : ∀ z, occurs z [(a, r), (b, s)] → z.2 ≤ z.1 + eps ∧ z.2 ≤ d := by
    intro z hz
    change z = (a, r) ∨ z = (b, s) ∨ False at hz
    rcases hz with h | h | h
    · cases h; exact ⟨hr, hrd⟩
    · cases h; exact ⟨hs, hsd⟩
    · exact False.elim h
  obtain ⟨z, hz, _, he⟩ := commonScoreBound (a, r) [(b, s)] d eps hsum hp
  refine ⟨hd, ?_, by decide⟩
  change z = (a, r) ∨ z = (b, s) ∨ False at hz
  rcases hz with h | h | h
  · cases h; exact Or.inl he
  · cases h; exact Or.inr he
  · exact False.elim h

/-- M12.02: three-label score bound and separation of the neutral
    midpoint from two opposite rational Bernoulli coordinates.
    Actual finite-product TV convergence and minimax passage remain
    outside this finite numerator theorem. -/
theorem m12_threeLabelBound (center delta d eps a b c r s t : Nat)
    (hcenter : 0 < center) (hdelta : 0 < delta) (hgrid : 2 * delta ≤ center)
    (hd : 0 < d) (hsum : a + b + c = d)
    (hr : r ≤ a + eps) (hs : s ≤ b + eps) (ht : t ≤ c + eps)
    (hrd : r ≤ d) (hsd : s ≤ d) (htd : t ≤ d) :
    0 < d ∧ 2 * delta ≤ center ∧ center - delta < center ∧ center < center + delta ∧
    (errorBound 3 d eps r ∨ errorBound 3 d eps s ∨ errorBound 3 d eps t) ∧
    (1 : Nat) + 2 = 3 := by
  have hp : ∀ z, occurs z [(a, r), (b, s), (c, t)] → z.2 ≤ z.1 + eps ∧ z.2 ≤ d := by
    intro z hz
    change z = (a, r) ∨ z = (b, s) ∨ z = (c, t) ∨ False at hz
    rcases hz with h | h | h | h
    · cases h; exact ⟨hr, hrd⟩
    · cases h; exact ⟨hs, hsd⟩
    · cases h; exact ⟨ht, htd⟩
    · exact False.elim h
  have hsum' : commonScoreSum [(a, r), (b, s), (c, t)] = d :=
    (Nat.add_assoc a b c).symm.trans hsum
  obtain ⟨z, hz, _, he⟩ := commonScoreBound (a, r) [(b, s), (c, t)] d eps hsum' hp
  refine ⟨hd, hgrid, Nat.sub_lt hcenter hdelta, Nat.lt_add_of_pos_right hdelta,
    ?_, by decide⟩
  change z = (a, r) ∨ z = (b, s) ∨ z = (c, t) ∨ False at hz
  rcases hz with h | h | h | h
  · cases h; exact Or.inl he
  · cases h; exact Or.inr (Or.inl he)
  · cases h; exact Or.inr (Or.inr he)
  · exact False.elim h

/-- The first coordinate is a finite diameter, the second its mass.
    Only outcomes containing both parameter values are listed here. -/
def diameterNumerator : List ScoreRow → Nat
  | [] => 0
  | r :: rs => r.2 * r.1 + diameterNumerator rs

private theorem jointDiameterBound (g : Nat) (rows : List ScoreRow)
    (h : ∀ r, occurs r rows → g ≤ r.1) :
    FiniteProbability.estimateMass rows * g ≤ diameterNumerator rows := by
  induction rows with
  | nil => exact Nat.le_of_eq (Nat.zero_mul g)
  | cons r rs ih =>
    change (r.2 + FiniteProbability.estimateMass rs) * g ≤
      r.2 * r.1 + diameterNumerator rs
    calc
      _ = r.2 * g + FiniteProbability.estimateMass rs * g := addMul _ _ _
      _ ≤ _ := Nat.add_le_add (repairMulLeLeft (h r (Or.inl rfl)) r.2)
        (ih (fun y hy => h y (Or.inr hy)))

/-- M15.02: four coverage cells under one common finite count law.
    The both-included cell is expanded into arbitrary weighted finite
    diameter rows, each at least the stipulated separation g. Outside
    that cell the total diameter numerator is nonnegative (outside).
    The count bound and expected-diameter numerator bound follow.
    Measurability, real or infinite diameters and general probability
    measures are not formalized. -/
theorem m15_coverageDiameterCounts
    (rows : List ScoreRow) (onlyA onlyB neither d alpha g outside : Nat)
    (hd : 0 < d) (half : 2 * alpha < d)
    (htotal : FiniteProbability.estimateMass rows + onlyA + onlyB + neither = d)
    (hA : onlyB + neither ≤ alpha) (hB : onlyA + neither ≤ alpha)
    (hdiam : ∀ r, occurs r rows → g ≤ r.1) :
    0 < d ∧ 2 * alpha < d ∧
    d - 2 * alpha ≤ FiniteProbability.estimateMass rows ∧
    (d - 2 * alpha) * g ≤ diameterNumerator rows + outside := by
  let both := FiniteProbability.estimateMass rows
  have ha : onlyA ≤ alpha := Nat.le_trans (Nat.le_add_right _ _) hB
  have hf : onlyA + (onlyB + neither) ≤ alpha + alpha :=
    Nat.add_le_add ha hA
  have hle : d ≤ both + 2 * alpha := calc
    d = ((both + onlyA) + onlyB) + neither := htotal.symm
    _ = (both + onlyA) + (onlyB + neither) := Nat.add_assoc _ _ _
    _ = both + (onlyA + (onlyB + neither)) := Nat.add_assoc _ _ _
    _ ≤ both + (alpha + alpha) := Nat.add_le_add_left hf both
    _ = both + 2 * alpha := congrArg (fun z : Nat => both + z) (Nat.two_mul alpha).symm
  have hswap : d ≤ 2 * alpha + both :=
    Eq.mp (congrArg (fun z : Nat => d ≤ z) (Nat.add_comm both (2 * alpha))) hle
  have hb : d - 2 * alpha ≤ both := subLeFromAdd hswap
  exact ⟨hd, half, hb, Nat.le_trans (repairMulLeRight hb g)
    (Nat.le_trans (jointDiameterBound g rows hdiam) (Nat.le_add_right _ outside))⟩

end FFBBP.StatisticalLimits
