import FFBBP.Foundations.Structural
import FFBBP.Foundations.FiniteConditioning
import FFBBP.Foundations.FiniteTwoWeightNormalization

namespace FFBBP.ObservationEvidence

open FiniteLaw StructuralFoundations
universe u v w z

/-- Division of two nonnegative rational masses at a positive divisor. -/
def likelihoodRatio (a b : Ratio) (hb : 0 < b.num) : Ratio :=
  ⟨a.num * b.den, a.den * b.num, Nat.mul_pos a.positive hb⟩

theorem likelihoodRatioOneOfEqual {a b : Ratio}
    (hb : 0 < b.num) (equal : RatioEq a b) :
    RatioEq (likelihoodRatio a b hb) oneRatio := by
  change (a.num * b.den) * 1 = 1 * (a.den * b.num)
  exact (Nat.mul_one _).trans
    (equal.trans ((Nat.mul_comm _ _).trans (Nat.one_mul _).symm))

/-- Equal finite observation laws can have different atom lists and
    denominators. On a positive event their Bayes factor is one and
    multiplying any prior odds by this factor preserves those odds. -/
theorem priorOddsOfCommonLaw {X : Type u} (L K : Law X)
    (agree : LawAgree L K) (E : X → Bool) (positive : 0 < eventCount K.atoms E)
    (odds : Ratio) :
    RatioEq (likelihoodRatio (probability L E) (probability K E) positive) oneRatio ∧
    RatioEq (ratioMul odds (likelihoodRatio (probability L E) (probability K E) positive)) odds := by
  have unit := likelihoodRatioOneOfEqual positive (agree E)
  refine ⟨unit, ratioEqTrans (ratioMulCongr (ratioEqRefl odds) unit) ?_⟩
  change (odds.num * 1) * odds.den = odds.num * (odds.den * 1)
  exact (congrArg (fun n : Nat => n * odds.den) (Nat.mul_one _)).trans
    (congrArg (fun d : Nat => odds.num * d) (Nat.mul_one _).symm)

/-- Normalized two-hypothesis posterior. Clearing both positive likelihood
    denominators gives integer posterior weights on their common scale. -/
def binaryPosterior (p q : Nat) (hp : 0 < p) (a b : Ratio) (ha : 0 < a.num) :
    Law Bool :=
  FiniteTwoWeightNormalization.twoWeightLaw
    (p * (a.num * b.den)) (q * (b.num * a.den))
    (Nat.mul_pos hp (Nat.mul_pos ha b.positive))

/-- Equal event likelihoods preserve the entire two-hypothesis prior law,
    including both posterior probabilities after their common normalization. -/
theorem normalizedPosteriorOfCommonLaw {X : Type u} (L K : Law X)
    (agree : LawAgree L K) (E : X → Bool) (positive : 0 < eventCount L.atoms E)
    (p q : Nat) (hp : 0 < p) :
    LawAgree (binaryPosterior p q hp (probability L E) (probability K E) positive)
      (FiniteTwoWeightNormalization.twoWeightLaw p q hp) := by
  let a := probability L E
  let b := probability K E
  let k := a.num * b.den
  have hk : 0 < k := Nat.mul_pos positive b.positive
  have equal : k = b.num * a.den := agree E
  intro H
  change RatioEq (probability (FiniteTwoWeightNormalization.twoWeightLaw
    (p * k) (q * (b.num * a.den)) (Nat.mul_pos hp hk)) H) _
  rw [← equal]
  exact FiniteTwoWeightNormalization.commonWeightAgreement p q k hp hk H

/-- Conditional likelihood ratio contributed by an exact copy of an
    observed event. The two finite hypotheses may have different laws. -/
theorem duplicateConditionalLikelihoodRatio {X : Type u} (L K : Law X)
    (E : X → Bool) (hL : 0 < eventCount L.atoms E) (hK : 0 < eventCount K.atoms E) :
    ∃ positive : 0 < (probability (condition K E hK) E).num,
      RatioEq (likelihoodRatio (probability (condition L E hL) E)
        (probability (condition K E hK) E) positive) oneRatio := by
  let b := probability (condition K E hK) E
  have unit : RatioEq b oneRatio := conditionCertain K E hK
  have same : b.num = b.den :=
    (Nat.mul_one b.num).symm.trans (unit.trans (Nat.one_mul b.den))
  have positive : 0 < b.num :=
    Eq.mp (congrArg (fun n : Nat => 0 < n) same.symm) b.positive
  exact ⟨positive, likelihoodRatioOneOfEqual positive
    (ratioEqTrans (conditionCertain L E hL) (ratioEqSymm unit))⟩

/-- Reversible encoding preserves the identified set at each law,
    including unattained laws. An exact copy has first projection as
    its left inverse. Equality is pointwise in the target value. -/
theorem reversibleIdentifiedSet {Θ : Type u} {L : Type v} {V : Type w}
    {C : Type z} (O : Θ → L) (q : Θ → V) (encode : L → C)
    (decode : C → L) (recover : ∀ l, decode (encode l) = l)
    (l : L) (v' : V) :
    IdentifiedSet (fun t => encode (O t)) q (encode l) v' ↔ IdentifiedSet O q l v' := by
  constructor
  · intro h
    obtain ⟨t, hl, hv⟩ := h
    exact ⟨t, (recover _).symm.trans ((congrArg decode hl).trans (recover _)), hv⟩
  · exact (m14_coarseningInclusion O q encode l).2 v'

theorem duplicateIdentifiedSet {Θ : Type u} {L : Type v} {V : Type w}
    (O : Θ → L) (q : Θ → V) (l : L) (v' : V) :
    IdentifiedSet (fun t => (O t, O t)) q (l, l) v' ↔ IdentifiedSet O q l v' :=
  reversibleIdentifiedSet O q (fun x => (x, x)) Prod.fst (fun _ => rfl) l v'

/-- An attained law retains the existence of a model as a proposition. -/
abbrev Attained {Θ : Type u} {L : Type v} (O : Θ → L) :=
  { l : L // ∃ t, O t = l }

def attainedLaw {Θ : Type u} {L : Type v} (O : Θ → L) (t : Θ) : Attained O :=
  ⟨O t, ⟨t, rfl⟩⟩

/-- The choice-free content over arbitrary model spaces is a unique
    target value at each attained law. No value is assigned off the image. -/
theorem identifiableIffUniqueValue {Θ : Type u} {L : Type v} {V : Type w}
    (O : Θ → L) (q : Θ → V) :
    Identifiable O q ↔ ∀ l : Attained O,
      ∃ value, IdentifiedSet O q l.val value ∧
        ∀ other, IdentifiedSet O q l.val other → other = value := by
  constructor
  · intro ident l
    obtain ⟨t, ht⟩ := l.property
    refine ⟨q t, ⟨t, ht, rfl⟩, ?_⟩
    intro other witness
    obtain ⟨s, hs, hq⟩ := witness
    exact hq.symm.trans (ident s t (hs.trans ht.symm))
  · intro unique a b hab
    obtain ⟨_, _, h⟩ := unique (attainedLaw O b)
    exact (h (q a) ⟨a, hab, rfl⟩).trans (h (q b) ⟨b, rfl, rfl⟩).symm

/-- Construct a representative in each attained fiber by searching a
    finite, exhaustive model list with decidable observation-law equality. -/
private def selectModel {Θ : Type u} {L : Type v} [DecidableEq L]
    (O : Θ → L) (l : L) : (models : List Θ) →
    (∃ t, t ∈ models ∧ O t = l) → {t : Θ // O t = l}
  | [], witness => False.elim (by obtain ⟨_, h, _⟩ := witness; cases h)
  | t :: rest, witness =>
    if hit : O t = l then ⟨t, hit⟩ else
      selectModel O l rest (by
        obtain ⟨s, hs, he⟩ := witness
        cases hs with
        | head => exact False.elim (hit he)
        | tail _ hm => exact ⟨s, hm, he⟩)

/-- An actual factor function on attained laws, unique there pointwise.
    A representative function is explicit constructively and the finite
    specialization below supplies it by enumeration. -/
theorem identifiableIffAttainedFactor {Θ : Type u} {L : Type v} {V : Type w}
    (O : Θ → L) (q : Θ → V) (pick : (l : Attained O) → {t : Θ // O t = l.val}) :
    Identifiable O q ↔ ∃ f : Attained O → V,
      (∀ t, f (attainedLaw O t) = q t) ∧
      (∀ g : Attained O → V, (∀ t, g (attainedLaw O t) = q t) → ∀ l, g l = f l) := by
  constructor
  · intro ident
    refine ⟨fun l => q (pick l).val, fun t => ident _ _ (pick (attainedLaw O t)).property, ?_⟩
    intro g hg l
    have hl : attainedLaw O (pick l).val = l := Subtype.ext (pick l).property
    exact (congrArg g hl).symm.trans (hg (pick l).val)
  · intro factor a b h
    obtain ⟨f, hf, _⟩ := factor
    exact (hf a).symm.trans ((congrArg f (Subtype.ext h)).trans (hf b))

theorem finiteAttainedFactor {Θ : Type u} {L : Type v} {V : Type w} [DecidableEq L]
    (O : Θ → L) (q : Θ → V) (models : List Θ) (exhaustive : ∀ t, t ∈ models) :
    Identifiable O q ↔ ∃ f : Attained O → V,
      (∀ t, f (attainedLaw O t) = q t) ∧
      (∀ g : Attained O → V, (∀ t, g (attainedLaw O t) = q t) → ∀ l, g l = f l) := by
  apply identifiableIffAttainedFactor
  intro l
  apply selectModel O l.val models
  obtain ⟨t, ht⟩ := l.property
  exact ⟨t, exhaustive t, ht⟩

end FFBBP.ObservationEvidence
