import FFBBP.Foundations.FiniteEventBounds
import FFBBP.Foundations.FiniteMoments

namespace FFBBP.FixedEventCounterexamples

open FiniteLaw

/-! Two closed textbook probability counterexamples. These finite fixtures
are not general confidence-sequence constructions or stochastic-process
implementations. All probability statements refer to actual weighted laws. -/

inductive Atom where
  | a
  | b
  | neither

/-! Use the primitive recursor instead of wildcard equation-compiler
    matchers. Constructor order is a, b, neither. -/
def eventA (x : Atom) : Bool :=
  Atom.rec (motive := fun _ => Bool) true false false x

def eventB (x : Atom) : Bool :=
  Atom.rec (motive := fun _ => Bool) false true false x

theorem labelsDisjoint (x : Atom) : (eventA x && eventB x) = false :=
  Atom.rec (motive := fun z => (eventA z && eventB z) = false)
    rfl rfl rfl x

theorem labelsDisjointWitness (x : Atom) (ha : eventA x = true)
    (hb : eventB x = true) : False := by
  have impossible : false = true → False := fun h =>
    Eq.mpr (congrArg (fun b : Bool =>
      Bool.rec (motive := fun _ => Prop) False True b) h) True.intro
  exact Atom.rec (motive := fun z => eventA z = true → eventB z = true → False)
    (fun _ h => impossible h) (fun h _ => impossible h)
    (fun h _ => impossible h) x ha hb

/-- G98: two disjoint failure events of mass one out of twenty. -/
def g98Law : Law Atom :=
  ⟨[(.a,1),(.b,1),(.neither,18)], by decide⟩

def jointFailure (x : Atom) : Bool := eventA x || eventB x

def jointSuccess (x : Atom) : Bool := !(jointFailure x)

theorem g98Mass : totalMass g98Law.atoms = 20 := rfl

theorem g98MarginalFailures :
    RatioEq (probability g98Law eventA) ⟨1,20,by decide⟩ ∧
    RatioEq (probability g98Law eventB) ⟨1,20,by decide⟩ :=
  ⟨rfl,rfl⟩

theorem g98MarginalSuccesses :
    RatioEq (probability g98Law (fun x => !(eventA x))) ⟨19,20,by decide⟩ ∧
    RatioEq (probability g98Law (fun x => !(eventB x))) ⟨19,20,by decide⟩ :=
  ⟨rfl,rfl⟩

theorem g98Intersection :
    RatioEq (probability g98Law (fun x => eventA x && eventB x)) zeroRatio :=
  rfl

theorem g98UnionAdditive :
    RatioEq (ratioAdd (probability g98Law eventA) (probability g98Law eventB))
      (probability g98Law jointFailure) :=
  probabilityDisjointUnion g98Law eventA eventB labelsDisjointWitness

theorem g98Union :
    RatioEq (probability g98Law jointFailure) ⟨1,10,by decide⟩ :=
  rfl

theorem g98Complement :
    RatioEq (ratioAdd (probability g98Law jointFailure)
      (probability g98Law jointSuccess)) oneRatio :=
  probabilityComplement g98Law jointFailure

theorem g98JointSuccess :
    RatioEq (probability g98Law jointSuccess) ⟨9,10,by decide⟩ :=
  rfl

/-- The joint success probability is strictly less than 19/20. -/
theorem g98BelowTarget :
    (probability g98Law jointSuccess).num*20 <
      19*(probability g98Law jointSuccess).den := by decide

/-- G99: a fixed three-state, three-snapshot example. -/
def g99Law : Law Atom :=
  ⟨[(.a,9),(.b,9),(.neither,182)], by decide⟩

inductive Expert where
  | a
  | b

inductive Snapshot where
  | initial
  | first
  | frozen

def ownEvent (e : Expert) : Atom → Bool :=
  Expert.rec (motive := fun _ => Atom → Bool) eventA eventB e

/-- All recorded levels have common denominator 191. -/
def levelDen : Nat := 191

def frozenNumerator (e : Expert) (x : Atom) : Nat :=
  Bool.rec (motive := fun _ => Nat) 11 (21*levelDen) (ownEvent e x)

def levelNumerator (e : Expert) (t : Snapshot) (x : Atom) : Nat :=
  Snapshot.rec (motive := fun _ => Nat) levelDen
    (frozenNumerator e x) (frozenNumerator e x) t

def levelValue (e : Expert) (t : Snapshot) (x : Atom) : Ratio :=
  ⟨levelNumerator e t x,levelDen,by decide⟩

def levelMean (e : Expert) (t : Snapshot) : Ratio :=
  ratioMul (expectation g99Law (levelNumerator e t)) ⟨1,levelDen,by decide⟩

def crosses (e : Expert) (t : Snapshot) (x : Atom) : Bool :=
  decide (20*levelDen < levelNumerator e t x)

def everCrosses (e : Expert) (x : Atom) : Bool :=
  crosses e .initial x || crosses e .first x || crosses e .frozen x

theorem g99Mass : totalMass g99Law.atoms = 200 := rfl

theorem g99LevelPositive (e : Expert) (t : Snapshot) (x : Atom) :
    0 < (levelValue e t x).num := by
  cases e <;> cases t <;> cases x <;> decide

theorem g99InitialLevel (e : Expert) (x : Atom) :
    RatioEq (levelValue e .initial x) oneRatio := by
  change levelDen * 1 = 1 * levelDen
  exact (Nat.mul_one levelDen).trans
    (Nat.one_mul levelDen).symm

theorem g99FrozenLevels (e : Expert) (x : Atom) :
    levelNumerator e .frozen x = levelNumerator e .first x := rfl

theorem g99WeightedNumerators (e : Expert) (t : Snapshot) :
    weightedSum g99Law.atoms (levelNumerator e t) = 38200 := by
  cases e <;> cases t <;> rfl

theorem g99UnitMeans (e : Expert) (t : Snapshot) :
    RatioEq (levelMean e t) oneRatio := by
  cases e <;> cases t <;> rfl

theorem g99InitialNoCrossing (e : Expert) (x : Atom) :
    crosses e .initial x = false := rfl

theorem g99CrossingLabels (e : Expert) (x : Atom) :
    crosses e .first x = ownEvent e x ∧
      crosses e .frozen x = ownEvent e x := by
  cases e <;> cases x <;> exact ⟨rfl,rfl⟩

theorem g99EverCrossingLabel (e : Expert) (x : Atom) :
    everCrosses e x = ownEvent e x := by
  cases e <;> cases x <;> rfl

theorem g99InitialCrossingProbability (e : Expert) :
    RatioEq (probability g99Law (crosses e .initial)) zeroRatio := by
  cases e <;> rfl

theorem g99IndividualCrossings (e : Expert) :
    RatioEq (probability g99Law (crosses e .first)) ⟨9,200,by decide⟩ ∧
    RatioEq (probability g99Law (crosses e .frozen)) ⟨9,200,by decide⟩ := by
  cases e <;> exact ⟨rfl,rfl⟩

theorem g99EverCrossingProbability (e : Expert) :
    RatioEq (probability g99Law (everCrosses e)) ⟨9,200,by decide⟩ := by
  cases e <;> rfl

theorem g99IndividualBelowTarget (e : Expert) :
    (probability g99Law (everCrosses e)).num*20 <
      (probability g99Law (everCrosses e)).den := by
  cases e <;> decide

theorem g99FrozenDisjoint (x : Atom) :
    (crosses .a .frozen x && crosses .b .frozen x) = false := by
  cases x <;> rfl

/-- The fixed comparison of the two first-snapshot values in this
    particular example. The equality branch selects A. -/
def fixtureWinner (x : Atom) : Expert :=
  if levelNumerator .b .first x ≤ levelNumerator .a .first x
    then .a else .b

def reportedNumerator (x : Atom) : Nat :=
  levelNumerator (fixtureWinner x) .frozen x

def reportedCrossing (x : Atom) : Bool :=
  decide (20*levelDen < reportedNumerator x)

theorem g99WinnerCases :
    fixtureWinner .a = Expert.a ∧ fixtureWinner .b = Expert.b ∧
    fixtureWinner .neither = Expert.a :=
  ⟨rfl,rfl,rfl⟩

theorem g99TieEqual :
    levelNumerator .a .first .neither = levelNumerator .b .first .neither ∧
    levelNumerator .a .frozen .neither = levelNumerator .b .frozen .neither :=
  ⟨rfl,rfl⟩

theorem g99ReportedUnion (x : Atom) :
    reportedCrossing x = (crosses .a .frozen x || crosses .b .frozen x) := by
  cases x <;> rfl

theorem g99ReportedUnionAdditive :
    RatioEq (ratioAdd (probability g99Law eventA) (probability g99Law eventB))
      (probability g99Law jointFailure) :=
  probabilityDisjointUnion g99Law eventA eventB labelsDisjointWitness

theorem g99ReportedProbability :
    RatioEq (probability g99Law reportedCrossing) ⟨9,100,by decide⟩ :=
  rfl

theorem g99ReportedAboveTarget :
    (probability g99Law reportedCrossing).den <
      (probability g99Law reportedCrossing).num*20 := by decide

/-- The equal average of the two recorded levels, with denominator 382. -/
def averageNumerator (t : Snapshot) (x : Atom) : Nat :=
  levelNumerator .a t x + levelNumerator .b t x

def averageMean (t : Snapshot) : Ratio :=
  ratioMul (expectation g99Law (averageNumerator t))
    ⟨1,2*levelDen,by decide⟩

def averageCrossing (t : Snapshot) (x : Atom) : Bool :=
  decide (20*(2*levelDen) < averageNumerator t x)

theorem g99AverageUnitMean (t : Snapshot) :
    RatioEq (averageMean t) oneRatio := by
  cases t <;> rfl

theorem g99AverageBelowThreshold (t : Snapshot) (x : Atom) :
    averageNumerator t x < 20*(2*levelDen) := by
  cases t <;> cases x <;> decide

theorem g99AverageNoCrossing (t : Snapshot) (x : Atom) :
    averageCrossing t x = false := by
  cases t <;> cases x <;> rfl

theorem g99AverageCrossingProbability (t : Snapshot) :
    RatioEq (probability g99Law (averageCrossing t)) zeroRatio := by
  cases t <;> rfl

end FFBBP.FixedEventCounterexamples
