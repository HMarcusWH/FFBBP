import FFBBP.Foundations.FiniteArithmetic
import Init.Data.Int.Order

namespace FFBBP.StrictIntArithmetic

open FiniteLaw.Arithmetic

/-! Constructive arithmetic on the actual Lean Int constructors.
The auxiliary nonnegative balance equations are used only as proof
witnesses. All public arithmetic conclusions retain ordinary Int
operations and order. No quotient, extensionality, or automation
assumption is introduced. Every named helper is audited. -/

def posPart : Int → Nat
  | .ofNat n => n
  | .negSucc _ => 0

def negPart : Int → Nat
  | .ofNat _ => 0
  | .negSucc n => Nat.succ n

def Balances (x : Int) (p n : Nat) : Prop :=
  posPart x+n=negPart x+p

theorem natRightComm (a b c : Nat) : a+b+c=a+c+b :=
  (Nat.add_assoc a b c).trans
    ((congrArg (fun z : Nat => a+z) (Nat.add_comm b c)).trans
      (Nat.add_assoc a c b).symm)

theorem natCancelSuffix {a b k : Nat} (h : a+k=b+k) : a=b :=
  (repairSubCancel a k).symm.trans
    ((congrArg (fun z : Nat => z-k) h).trans (repairSubCancel b k))

theorem eqOfCross {x y : Int}
    (h : posPart x+negPart y=posPart y+negPart x) : x=y := by
  cases x with
  | ofNat a =>
    cases y with
    | ofNat b =>
      exact congrArg Int.ofNat h
    | negSucc b =>
      exact False.elim (Eq.mp (congrArg (fun z : Nat =>
        match z with | 0 => False | Nat.succ _ => True) h) True.intro)
  | negSucc a =>
    cases y with
    | ofNat b =>
      exact False.elim (Eq.mp (congrArg (fun z : Nat =>
        match z with | 0 => False | Nat.succ _ => True) h.symm) True.intro)
    | negSucc b =>
      change 0+Nat.succ b=0+Nat.succ a at h
      have hh := (Nat.zero_add (Nat.succ b)).symm.trans
        (h.trans (Nat.zero_add (Nat.succ a)))
      exact congrArg Int.negSucc (Nat.succ.inj hh.symm)

theorem balanceSelf (x : Int) : Balances x (posPart x) (negPart x) :=
  Nat.add_comm _ _

theorem balanceUnique {x y : Int} {p n : Nat}
    (hx : Balances x p n) (hy : Balances y p n) : x=y := by
  apply eqOfCross
  apply natCancelSuffix (k := n)
  calc
    _ = (posPart x+n)+negPart y := natRightComm _ _ _
    _ = (negPart x+p)+negPart y := congrArg (fun z : Nat => z+negPart y) hx
    _ = negPart x+(p+negPart y) := Nat.add_assoc _ _ _
    _ = negPart x+(negPart y+p) := congrArg (fun z : Nat => negPart x+z) (Nat.add_comm p _)
    _ = negPart x+(posPart y+n) := congrArg (fun z : Nat => negPart x+z) hy.symm
    _ = (posPart y+n)+negPart x := Nat.add_comm _ _
    _ = _ := natRightComm _ _ _

theorem balanceChange {x : Int} {p n q m : Nat}
    (h : Balances x p n) (he : p+m=q+n) : Balances x q m := by
  unfold Balances
  apply natCancelSuffix (k := n)
  calc
    _ = (posPart x+n)+m := natRightComm _ _ _
    _ = (negPart x+p)+m := congrArg (fun z : Nat => z+m) h
    _ = negPart x+(p+m) := Nat.add_assoc _ _ _
    _ = negPart x+(q+n) := congrArg (fun z : Nat => negPart x+z) he
    _ = _ := (Nat.add_assoc _ _ _).symm

theorem balanceSubOrdered {m n : Nat} (h : n≤m) :
    Balances (Int.subNatNat m n) m n := by
  unfold Balances
  rw [Int.subNatNat, repairSubZeroOfLe h]
  change (m-n)+n=0+m
  exact (Nat.add_comm _ _).trans
    ((repairAddSubOfLe h).trans (Nat.zero_add m).symm)

theorem balanceSubNatNat (m n : Nat) : Balances (Int.subNatNat m n) m n := by
  cases Nat.le_total n m with
  | inl h => exact balanceSubOrdered h
  | inr h =>
    cases hd : n-m with
    | zero =>
      have he : m=n :=
        (congrArg (fun z : Nat => m+z) hd).symm.trans (repairAddSubOfLe h)
      exact balanceSubOrdered (Nat.le_of_eq he.symm)
    | succ k =>
      have he : m+Nat.succ k=n :=
        (congrArg (fun z : Nat => m+z) hd).symm.trans (repairAddSubOfLe h)
      unfold Balances
      rw [Int.subNatNat, hd]
      change 0+n=Nat.succ k+m
      exact (Nat.zero_add n).trans (he.symm.trans (Nat.add_comm _ _))

theorem balanceAddCore (x y : Int) :
    Balances (x+y) (posPart x+posPart y) (negPart x+negPart y) := by
  cases x with
  | ofNat a =>
    cases y with
    | ofNat b =>
      change (a+b)+(0+0)=0+(a+b)
      exact (Nat.zero_add _).symm
    | negSucc b =>
      change posPart (Int.subNatNat a (Nat.succ b))+(0+Nat.succ b)=
        negPart (Int.subNatNat a (Nat.succ b))+(a+0)
      exact (congrArg (fun z : Nat => posPart (Int.subNatNat a (Nat.succ b))+z)
        (Nat.zero_add _)).trans (balanceSubNatNat a (Nat.succ b))
  | negSucc a =>
    cases y with
    | ofNat b =>
      change posPart (Int.subNatNat b (Nat.succ a))+(Nat.succ a+0)=
        negPart (Int.subNatNat b (Nat.succ a))+(0+b)
      exact (balanceSubNatNat b (Nat.succ a)).trans
        (congrArg (fun z : Nat => negPart (Int.subNatNat b (Nat.succ a))+z)
          (Nat.zero_add b).symm)
    | negSucc b =>
      change 0+(Nat.succ a+Nat.succ b)=Nat.succ (Nat.succ (a+b))+(0+0)
      exact (Nat.zero_add _).trans (congrArg Nat.succ (Nat.succ_add a b))

theorem balanceAdd {x y : Int} {p n q m : Nat}
    (hx : Balances x p n) (hy : Balances y q m) :
    Balances (x+y) (p+q) (n+m) := by
  apply balanceChange (balanceAddCore x y)
  calc
    _ = (posPart x+n)+(posPart y+m) := addFour _ _ _ _
    _ = (negPart x+p)+(negPart y+q) := repairAddCongr hx hy
    _ = (negPart x+negPart y)+(p+q) := addFour _ _ _ _
    _ = _ := Nat.add_comm _ _

theorem posNeg (x : Int) : posPart (-x)=negPart x := by
  cases x with
  | ofNat n => cases n <;> rfl
  | negSucc n => rfl

theorem negNegPart (x : Int) : negPart (-x)=posPart x := by
  cases x with
  | ofNat n => cases n <;> rfl
  | negSucc n => rfl

theorem balanceNeg {x : Int} {p n : Nat} (h : Balances x p n) :
    Balances (-x) n p := by
  unfold Balances
  rw [posNeg, negNegPart]
  exact h.symm

theorem add_comm (x y : Int) : x+y=y+x := by
  cases x with
  | ofNat a =>
    cases y with
    | ofNat b => exact congrArg Int.ofNat (Nat.add_comm a b)
    | negSucc b => rfl
  | negSucc a =>
    cases y with
    | ofNat b => rfl
    | negSucc b => exact congrArg (fun z : Nat => Int.negSucc (Nat.succ z)) (Nat.add_comm a b)

theorem add_assoc (a b c : Int) : a+b+c=a+(b+c) := by
  have hl := balanceAdd (balanceAdd (balanceSelf a) (balanceSelf b)) (balanceSelf c)
  have hr := balanceAdd (balanceSelf a) (balanceAdd (balanceSelf b) (balanceSelf c))
  have hl' : Balances ((a+b)+c) (posPart a+(posPart b+posPart c))
      (negPart a+(negPart b+negPart c)) := by
    rw [← Nat.add_assoc (posPart a) (posPart b) (posPart c),
      ← Nat.add_assoc (negPart a) (negPart b) (negPart c)]
    exact hl
  exact balanceUnique hl' hr

theorem add_right_comm (a b c : Int) : a+b+c=a+c+b :=
  (add_assoc a b c).trans
    ((congrArg (fun z : Int => a+z) (add_comm b c)).trans (add_assoc a c b).symm)

theorem add_left_comm (a b c : Int) : a+(b+c)=b+(a+c) :=
  (add_assoc a b c).symm.trans
    ((congrArg (fun z : Int => z+c) (add_comm a b)).trans (add_assoc b a c))

theorem add_zero (a : Int) : a+0=a := by
  cases a <;> rfl

theorem zero_add (a : Int) : 0+a=a :=
  (add_comm 0 a).trans (add_zero a)

theorem neg_neg (a : Int) : -(-a)=a := by
  cases a with
  | ofNat n => cases n <;> rfl
  | negSucc n => rfl

theorem subNatNatSelf (n : Nat) : Int.subNatNat n n=0 :=
  balanceUnique (balanceSubNatNat n n) (show Balances (0:Int) n n from rfl)

theorem add_right_neg (a : Int) : a+(-a)=0 := by
  cases a with
  | ofNat n =>
    cases n with
    | zero => rfl
    | succ n => exact subNatNatSelf (Nat.succ n)
  | negSucc n => exact subNatNatSelf (Nat.succ n)

theorem add_left_neg (a : Int) : (-a)+a=0 :=
  (add_comm (-a) a).trans (add_right_neg a)

theorem add_neg_cancel_right (a b : Int) : a+b+(-b)=a := by
  calc
    _ = a+(b+(-b)) := add_assoc _ _ _
    _ = a+0 := congrArg (fun z : Int => a+z) (add_right_neg b)
    _ = _ := add_zero a

theorem neg_add_cancel_right (a b : Int) : a+(-b)+b=a := by
  calc
    _ = a+((-b)+b) := add_assoc _ _ _
    _ = a+0 := congrArg (fun z : Int => a+z) (add_left_neg b)
    _ = _ := add_zero a

theorem neg_add_cancel_left (a b : Int) : (-a)+(a+b)=b := by
  calc
    _ = ((-a)+a)+b := (add_assoc _ _ _).symm
    _ = 0+b := congrArg (fun z : Int => z+b) (add_left_neg a)
    _ = _ := zero_add b

theorem add_left_cancel {a b c : Int} (h : a+b=a+c) : b=c :=
  (neg_add_cancel_left a b).symm.trans
    ((congrArg (fun z : Int => (-a)+z) h).trans (neg_add_cancel_left a c))

theorem neg_add {a b : Int} : -(a+b)=(-a)+(-b) :=
  balanceUnique (balanceNeg (balanceAdd (balanceSelf a) (balanceSelf b)))
    (balanceAdd (balanceNeg (balanceSelf a)) (balanceNeg (balanceSelf b)))

theorem sub_add_cancel (a b : Int) : a-b+b=a :=
  neg_add_cancel_right a b

theorem sub_zero (a : Int) : a-0=a := add_zero a

theorem sub_eq_iff_eq_add {a b c : Int} : a-b=c ↔ a=c+b := by
  constructor
  · intro h
    exact (sub_add_cancel a b).symm.trans (congrArg (fun z : Int => z+b) h)
  · intro h
    exact (congrArg (fun z : Int => z-b) h).trans (add_neg_cancel_right c b)

theorem sub_eq_iff_eq_add_rev {a b c : Int} : a-b=c ↔ a=b+c := by
  constructor
  · intro h
    exact (sub_eq_iff_eq_add.mp h).trans (add_comm c b)
  · intro h
    exact sub_eq_iff_eq_add.mpr (h.trans (add_comm b c))

theorem sub_eq_zero_of_eq {a b : Int} (h : a=b) : a-b=0 := by
  cases h
  exact add_right_neg a

theorem sub_eq_zero {a b : Int} : a-b=0 ↔ a=b := by
  constructor
  · intro h
    exact (sub_eq_iff_eq_add.mp h).trans (zero_add b)
  · exact sub_eq_zero_of_eq

theorem sub_sub (a b c : Int) : a-b-c=a-(b+c) := by
  calc
    _ = a+((-b)+(-c)) := add_assoc a (-b) (-c)
    _ = _ := congrArg (fun z : Int => a+z) (neg_add (a:=b) (b:=c)).symm

theorem sub_sub_self (a b : Int) : a-(a-b)=b :=
  sub_eq_iff_eq_add_rev.mpr (sub_add_cancel a b).symm

theorem sub_neg (a b : Int) : a-(-b)=a+b :=
  congrArg (fun z : Int => a+z) (neg_neg b)

theorem neg_sub (a b : Int) : -(a-b)=b-a := by
  calc
    _ = (-a)+(-(-b)) := neg_add (a:=a) (b:=(-b))
    _ = (-a)+b := congrArg (fun z : Int => (-a)+z) (neg_neg b)
    _ = _ := add_comm (-a) b

theorem add_sub_assoc (a b c : Int) : a+b-c=a+(b-c) :=
  add_assoc a b (-c)

theorem add_sub_add_left (k n m : Int) : (k+n)-(k+m)=n-m := by
  apply sub_eq_iff_eq_add.mpr
  calc
    _ = k+((n-m)+m) := congrArg (fun z : Int => k+z) (sub_add_cancel n m).symm
    _ = _ := add_left_comm k (n-m) m

theorem two_mul (a : Int) : 2*a=a+a := by
  cases a with
  | ofNat n =>
    exact congrArg Int.ofNat (Nat.two_mul n)
  | negSucc n =>
    change Int.negOfNat (2*Nat.succ n)=Int.negSucc (Nat.succ (n+n))
    exact congrArg Int.negOfNat ((Nat.two_mul (Nat.succ n)).trans
      (congrArg Nat.succ (Nat.succ_add n n)))

/-! Order uses the actual Int.NonNeg definition on differences. -/

theorem nonnegWitness {x : Int} (h : Int.NonNeg x) : ∃ n : Nat, x=Int.ofNat n := by
  cases h with
  | mk n => exact ⟨n,rfl⟩

theorem leIntro {a b : Int} (n : Nat) (h : a+Int.ofNat n=b) : a≤b := by
  change Int.NonNeg (b-a)
  have he : b-a=Int.ofNat n := sub_eq_iff_eq_add_rev.mpr h.symm
  exact Eq.mp (congrArg Int.NonNeg he.symm) (Int.NonNeg.mk n)

theorem leDest {a b : Int} (h : a≤b) : ∃ n : Nat, a+Int.ofNat n=b := by
  change Int.NonNeg (b-a) at h
  obtain ⟨n,hn⟩ := nonnegWitness h
  exact ⟨n,(sub_eq_iff_eq_add_rev.mp hn).symm⟩

theorem le_refl (a : Int) : a≤a := leIntro 0 (add_zero a)

theorem le_of_eq {a b : Int} (h : a=b) : a≤b := by
  cases h
  exact le_refl a

theorem le_trans {a b c : Int} (h1 : a≤b) (h2 : b≤c) : a≤c := by
  obtain ⟨n,hn⟩ := leDest h1
  obtain ⟨m,hm⟩ := leDest h2
  apply leIntro (n+m)
  calc
    _ = a+(Int.ofNat n+Int.ofNat m) := rfl
    _ = (a+Int.ofNat n)+Int.ofNat m := (add_assoc _ _ _).symm
    _ = b+Int.ofNat m := congrArg (fun z : Int => z+Int.ofNat m) hn
    _ = _ := hm

theorem le_total (a b : Int) : a≤b ∨ b≤a := by
  cases he : b-a with
  | ofNat n =>
    exact Or.inl (Eq.mp (congrArg Int.NonNeg he.symm) (Int.NonNeg.mk n))
  | negSucc n =>
    have hn : -(b-a)=Int.ofNat (Nat.succ n) := congrArg (fun z : Int => -z) he
    have hh := (neg_sub b a).symm.trans hn
    exact Or.inr (Eq.mp (congrArg Int.NonNeg hh.symm) (Int.NonNeg.mk (Nat.succ n)))

theorem le_antisymm {a b : Int} (h1 : a≤b) (h2 : b≤a) : a=b := by
  obtain ⟨n,hn⟩ := leDest h1
  obtain ⟨m,hm⟩ := leDest h2
  have he : a+Int.ofNat (n+m)=a+0 := by
    calc
      _ = a+(Int.ofNat n+Int.ofNat m) := rfl
      _ = (a+Int.ofNat n)+Int.ofNat m := (add_assoc _ _ _).symm
      _ = b+Int.ofNat m := congrArg (fun z : Int => z+Int.ofNat m) hn
      _ = a := hm
      _ = _ := (add_zero a).symm
  have hz : n+m=0 := Int.ofNat.inj (add_left_cancel he)
  have hn0 : n=0 := Nat.le_antisymm
    (Nat.le_trans (Nat.le_add_right n m) (Nat.le_of_eq hz)) (Nat.zero_le n)
  exact (add_zero a).symm.trans
    ((congrArg (fun z : Nat => a+Int.ofNat z) hn0).symm.trans hn)

theorem add_le_add_left {a b : Int} (h : a≤b) (c : Int) : c+a≤c+b := by
  obtain ⟨n,hn⟩ := leDest h
  apply leIntro n
  exact (add_assoc c a (Int.ofNat n)).trans (congrArg (fun z : Int => c+z) hn)

theorem add_le_add_right {a b : Int} (h : a≤b) (c : Int) : a+c≤b+c := by
  have hh := add_le_add_left h c
  rw [add_comm c a, add_comm c b] at hh
  exact hh

theorem add_le_add {a b c d : Int} (h1 : a≤b) (h2 : c≤d) : a+c≤b+d :=
  le_trans (add_le_add_right h1 c) (add_le_add_left h2 b)

theorem neg_le_neg {a b : Int} (h : a≤b) : -b≤-a := by
  change Int.NonNeg ((-a)-(-b))
  have he : (-a)-(-b)=b-a := (sub_neg (-a) b).trans (add_comm (-a) b)
  exact Eq.mp (congrArg Int.NonNeg he.symm) h

theorem neg_le_of_neg_le {a b : Int} (h : -a≤b) : -b≤a := by
  have hh := neg_le_neg h
  rw [neg_neg] at hh
  exact hh

theorem neg_le_zero_iff {a : Int} : -a≤0 ↔ 0≤a :=
  ⟨fun h => neg_le_of_neg_le h, fun h => neg_le_neg h⟩

theorem sub_le_sub_left {a b : Int} (h : a≤b) (c : Int) : c-b≤c-a :=
  add_le_add_left (neg_le_neg h) c

theorem sub_le_sub_right {a b : Int} (h : a≤b) (c : Int) : a-c≤b-c :=
  add_le_add_right h (-c)

theorem sub_le_sub {a b c d : Int} (h1 : a≤b) (h2 : c≤d) : a-d≤b-c :=
  add_le_add h1 (neg_le_neg h2)

theorem sub_le_of_sub_le {a b c : Int} (h : a-b≤c) : a-c≤b := by
  have hab := add_le_add_right h b
  rw [sub_add_cancel] at hab
  have hh := add_le_add_right hab (-c)
  have he : c+b+(-c)=b :=
    (congrArg (fun z : Int => z+(-c)) (add_comm c b)).trans (add_neg_cancel_right b c)
  rw [he] at hh
  exact hh

theorem add_nonneg {a b : Int} (ha : 0≤a) (hb : 0≤b) : 0≤a+b :=
  add_le_add ha hb

theorem sub_nonneg {a b : Int} : 0≤a-b ↔ b≤a := by
  change Int.NonNeg ((a-b)-0) ↔ Int.NonNeg (a-b)
  have he := congrArg Int.NonNeg (sub_zero (a-b))
  exact ⟨Eq.mp he, Eq.mp he.symm⟩

theorem sub_nonneg_of_le {a b : Int} (h : b≤a) : 0≤a-b := sub_nonneg.mpr h

theorem lt_iff_le_and_ne {a b : Int} : a<b ↔ a≤b ∧ a≠b := by
  constructor
  · intro h
    change a+1≤b at h
    obtain ⟨n,hn⟩ := leDest h
    have he : a+Int.ofNat (Nat.succ n)=b := by
      calc
        _ = a+(1+Int.ofNat n) :=
          congrArg (fun z : Nat => a+Int.ofNat z) (Nat.add_comm n 1)
        _ = (a+1)+Int.ofNat n := (add_assoc _ _ _).symm
        _ = _ := hn
    refine ⟨leIntro (Nat.succ n) he,?_⟩
    intro hab
    have hz : Int.ofNat (Nat.succ n)=(0:Int) :=
      add_left_cancel (he.trans (hab.symm.trans (add_zero a).symm))
    exact Eq.mp (congrArg (fun z : Nat =>
      match z with | 0 => False | Nat.succ _ => True) (Int.ofNat.inj hz)) True.intro
  · intro h
    obtain ⟨n,hn⟩ := leDest h.1
    cases n with
    | zero =>
      exact False.elim (h.2 ((add_zero a).symm.trans hn))
    | succ n =>
      change a+1≤b
      apply leIntro n
      calc
        _ = a+(1+Int.ofNat n) := add_assoc _ _ _
        _ = a+Int.ofNat (Nat.succ n) :=
          congrArg (fun z : Nat => a+Int.ofNat z) (Nat.add_comm 1 n)
        _ = _ := hn

theorem le_of_lt {a b : Int} (h : a<b) : a≤b :=
  (lt_iff_le_and_ne.mp h).1

theorem lt_of_not_ge {a b : Int} (h : ¬a≤b) : b<a := by
  cases le_total a b with
  | inl hab => exact False.elim (h hab)
  | inr hba =>
    exact lt_iff_le_and_ne.mpr ⟨hba,fun he => h (le_of_eq he.symm)⟩

theorem not_le_of_gt {a b : Int} (h : b<a) : ¬a≤b :=
  fun hab => (lt_iff_le_and_ne.mp h).2 (le_antisymm (le_of_lt h) hab)

end FFBBP.StrictIntArithmetic
