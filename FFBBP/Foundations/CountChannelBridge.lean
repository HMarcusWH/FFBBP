import FFBBP.Foundations.IndexedCountLaws

namespace FFBBP.CountChannelBridge

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open FiniteChannels
open IndexedCountLaws
open ConditionalMoments (ratioByComponents)
open FiniteProbability (CountChannelRow countSum channelNormalized inputL1
  pairRowL1 scaleRow addRows channelOutput m14_finiteTVContraction)

/-- The input rows use the same positions on both sides. -/
def inputPairs : List CountChannelRow → List (Nat × Nat)
  | [] => []
  | r :: rs => (r.p,r.q) :: inputPairs rs

theorem inputPairsLength (rs : List CountChannelRow) :
    (inputPairs rs).length = rs.length := by
  induction rs with
  | nil => rfl
  | cons r rs ih => exact congrArg Nat.succ ih

theorem inputPairL1 (rs : List CountChannelRow) :
    pairRowL1 (inputPairs rs) = inputL1 rs := by
  induction rs with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun z : Nat => FiniteProbability.gap r.p r.q+z) ih

/-- A row of positive mass d is represented by its actual indexed weights. -/
def weightsLaw (ws : List Nat) (d : Nat) (hd : 0 < d)
    (h : countSum ws = d) : Law Nat :=
  ⟨indexedAtoms 0 ws, Eq.mp
    (congrArg (fun z : Nat => 0 < z) ((indexedAtomsMass 0 ws).trans h).symm) hd⟩

def rowLaw (r : CountChannelRow) (d : Nat) (hd : 0 < d)
    (h : countSum r.weights = d) : Law Nat :=
  weightsLaw r.weights d hd h

theorem rowLawMass (r : CountChannelRow) (d : Nat) (hd : 0 < d)
    (h : countSum r.weights = d) :
    totalMass (rowLaw r d hd h).atoms = d :=
  (indexedAtomsMass 0 r.weights).trans h

/-- Out-of-range positions are distinguishable from represented rows. -/
def rowAt? : List CountChannelRow → Nat → Option CountChannelRow
  | [], _ => none
  | r :: _, 0 => some r
  | _ :: rs, n+1 => rowAt? rs n

theorem rowAtExists (rs : List CountChannelRow) (n : Nat)
    (hn : n < rs.length) : ∃ r, rowAt? rs n = some r := by
  induction rs generalizing n with
  | nil => exact False.elim (Nat.not_lt_zero _ hn)
  | cons r rs ih =>
    cases n with
    | zero => exact ⟨r,rfl⟩
    | succ n => exact ih n (Nat.lt_of_succ_lt_succ hn)

/-- A positive point row of mass d is used only as the total-function
    default outside the represented row positions. -/
def rowWeightsAt (d : Nat) : List CountChannelRow → Nat → List Nat
  | [], _ => [d]
  | r :: _, 0 => r.weights
  | _ :: rs, n+1 => rowWeightsAt d rs n

theorem rowWeightsAtMass (d : Nat) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (n : Nat) :
    countSum (rowWeightsAt d rs n) = d := by
  induction rs generalizing n with
  | nil => exact Nat.add_zero d
  | cons r rs ih =>
    cases n with
    | zero => exact hn.1
    | succ n => exact ih hn.2 n

theorem rowWeightsAtOccurrence (d : Nat) (rs : List CountChannelRow)
    (n : Nat) (r : CountChannelRow) (h : rowAt? rs n = some r) :
    rowWeightsAt d rs n = r.weights := by
  induction rs generalizing n with
  | nil => cases h
  | cons a rs ih =>
    cases n with
    | zero =>
      have he : a = r := Option.some.inj h
      exact congrArg (fun z : CountChannelRow => z.weights) he
    | succ n => exact ih n h

def indexedKernel (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (n : Nat) : Law Nat :=
  weightsLaw (rowWeightsAt d rs n) d hd (rowWeightsAtMass d rs hn n)

theorem indexedKernelMass (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (n : Nat) :
    kernelMass (indexedKernel d hd rs hn) n = d :=
  (indexedAtomsMass 0 (rowWeightsAt d rs n)).trans (rowWeightsAtMass d rs hn n)

theorem indexedKernelOccurrence (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (n : Nat) (r : CountChannelRow)
    (h : rowAt? rs n = some r) :
    (indexedKernel d hd rs hn n).atoms = indexedAtoms 0 r.weights :=
  congrArg (indexedAtoms 0) (rowWeightsAtOccurrence d rs n r h)

/-- Every raw input occurrence (including zero mass) selects an actual
    represented row; the total-function default cannot be selected here. -/
theorem indexedInputRowExists (rs : List CountChannelRow) (left : Bool) (n : Nat)
    (h : inputOccurs n (pairAtoms 0 left (inputPairs rs))) :
    ∃ r, rowAt? rs n = some r := by
  have hk := pairAtomsCover 0 left (inputPairs rs) n h
  have hu : n < 0+(inputPairs rs).length :=
    indexKeysUpper 0 (inputPairs rs).length n hk
  have he : 0+(inputPairs rs).length = rs.length :=
    (Nat.zero_add _).trans (inputPairsLength rs)
  exact rowAtExists rs n (Eq.mp (congrArg (fun z : Nat => n<z) he) hu)

theorem pairWeightAdd (left : Bool) (a b : Nat × Nat) :
    pairWeight left (a.1+b.1,a.2+b.2) = pairWeight left a+pairWeight left b := by
  cases left <;> rfl

theorem pairWeightMul (left : Bool) (p q w : Nat) :
    pairWeight left (w*p,w*q) = w*pairWeight left (p,q) := by
  cases left <;> rfl

theorem selectedPlus (b : Bool) (a c : Nat) :
    selected b (a+c) = selected b a+selected b c := by
  cases b <;> rfl

/-- The legacy per-row multiplication is the actual row atom rescaling. -/
theorem scaleRowAtoms (i : Nat) (left : Bool) (p q : Nat) (ws : List Nat) :
    pairAtoms i left (scaleRow p q ws) =
      scaleAtoms (pairWeight left (p,q)) (indexedAtoms i ws) := by
  induction ws generalizing i with
  | nil => rfl
  | cons w ws ih =>
    change (i,pairWeight left (w*p,w*q)) :: pairAtoms (i+1) left (scaleRow p q ws) =
      (i,w*pairWeight left (p,q)) ::
        scaleAtoms (pairWeight left (p,q)) (indexedAtoms (i+1) ws)
    exact (congrArg (fun z : Nat =>
        (i,z) :: pairAtoms (i+1) left (scaleRow p q ws))
        (pairWeightMul left p q w)).trans
      (congrArg (fun zs : List (Nat × Nat) => (i,w*pairWeight left (p,q)) :: zs)
        (ih (i+1)))

theorem scaleRowEvent (i : Nat) (left : Bool) (p q : Nat)
    (ws : List Nat) (E : Nat → Bool) :
    eventCount (pairAtoms i left (scaleRow p q ws)) E =
      eventCount (indexedAtoms i ws) E * pairWeight left (p,q) :=
  (congrArg (fun zs : List (Nat × Nat) => eventCount zs E)
    (scaleRowAtoms i left p q ws)).trans (scaleEventCount _ _ E)

/-- Arbitrary event linearity for the exact old right-zero-padding
    addition: the longer suffix is retained, in its original positions. -/
theorem addRowsEvent (i : Nat) (left : Bool) (xs ys : List (Nat × Nat))
    (E : Nat → Bool) :
    eventCount (pairAtoms i left (addRows xs ys)) E =
      eventCount (pairAtoms i left xs) E + eventCount (pairAtoms i left ys) E := by
  induction xs generalizing i ys with
  | nil => exact (Nat.zero_add _).symm
  | cons x xs ih =>
    cases ys with
    | nil => exact (Nat.add_zero _).symm
    | cons y ys =>
      let a := selected (E i) (pairWeight left x)
      let b := selected (E i) (pairWeight left y)
      let s := eventCount (pairAtoms (i+1) left xs) E
      let t := eventCount (pairAtoms (i+1) left ys) E
      have hh : selected (E i) (pairWeight left (x.1+y.1,x.2+y.2)) = a+b :=
        (congrArg (selected (E i)) (pairWeightAdd left x y)).trans
          (selectedPlus (E i) (pairWeight left x) (pairWeight left y))
      change selected (E i) (pairWeight left (x.1+y.1,x.2+y.2)) +
        eventCount (pairAtoms (i+1) left (addRows xs ys)) E =
        (a+s)+(b+t)
      exact (repairAddCongr hh (ih (i+1) ys)).trans (addFour a b s t)

/-- Constructive maximum of two lengths; its least-upper-bound
    characterization below avoids an assumed padding convention. -/
def columnMax : Nat → Nat → Nat
  | 0, b => b
  | a+1, 0 => a+1
  | a+1, b+1 => columnMax a b + 1

theorem columnMaxLeft (a b : Nat) : a ≤ columnMax a b := by
  induction a generalizing b with
  | zero => exact Nat.zero_le _
  | succ a ih =>
    cases b with
    | zero => exact Nat.le_refl _
    | succ b => exact Nat.succ_le_succ (ih b)

theorem columnMaxRight (a b : Nat) : b ≤ columnMax a b := by
  induction a generalizing b with
  | zero => exact Nat.le_refl _
  | succ a ih =>
    cases b with
    | zero => exact Nat.zero_le _
    | succ b => exact Nat.succ_le_succ (ih b)

theorem columnMaxLeast (a b c : Nat) (ha : a ≤ c) (hb : b ≤ c) :
    columnMax a b ≤ c := by
  induction a generalizing b c with
  | zero => exact hb
  | succ a ih =>
    cases b with
    | zero => exact ha
    | succ b =>
      cases c with
      | zero => exact False.elim ((Nat.not_le_of_lt (Nat.zero_lt_succ a)) ha)
      | succ c =>
        have h := ih b c
          (Nat.le_of_succ_le_succ ha)
          (Nat.le_of_succ_le_succ hb)
        exact Nat.succ_le_succ h

theorem scaleRowLength (p q : Nat) (ws : List Nat) :
    (scaleRow p q ws).length = ws.length := by
  induction ws with
  | nil => rfl
  | cons w ws ih => exact congrArg Nat.succ ih

theorem addRowsLength (xs ys : List (Nat × Nat)) :
    (addRows xs ys).length = columnMax xs.length ys.length := by
  induction xs generalizing ys with
  | nil => rfl
  | cons x xs ih =>
    cases ys with
    | nil => rfl
    | cons y ys => exact congrArg Nat.succ (ih ys)

def maxRowLength : List CountChannelRow → Nat
  | [] => 0
  | r :: rs => columnMax r.weights.length (maxRowLength rs)

theorem maxRowLengthBound (rs : List CountChannelRow) (n : Nat)
    (r : CountChannelRow) (h : rowAt? rs n = some r) :
    r.weights.length ≤ maxRowLength rs := by
  induction rs generalizing n with
  | nil => cases h
  | cons a rs ih =>
    cases n with
    | zero =>
      have he : a = r := Option.some.inj h
      subst r
      exact columnMaxLeft a.weights.length (maxRowLength rs)
    | succ n =>
      exact Nat.le_trans (ih n h) (columnMaxRight a.weights.length (maxRowLength rs))

theorem maxRowLengthLeast (rs : List CountChannelRow) (c : Nat)
    (h : ∀ n r, rowAt? rs n = some r → r.weights.length ≤ c) :
    maxRowLength rs ≤ c := by
  induction rs with
  | nil => exact Nat.zero_le _
  | cons r rs ih =>
    exact columnMaxLeast _ _ c (h 0 r rfl)
      (ih (fun n a ha => h (n+1) a ha))

theorem channelOutputLength (rs : List CountChannelRow) :
    (channelOutput rs).length = maxRowLength rs := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    exact ((addRowsLength (scaleRow r.p r.q r.weights) (channelOutput rs)).trans
      (congrArg (fun n : Nat => columnMax n (channelOutput rs).length)
        (scaleRowLength r.p r.q r.weights))).trans
      (congrArg (columnMax r.weights.length) ih)

theorem channelOutputCover (rs : List CountChannelRow) (left : Bool) :
    covers (indexKeys 0 (maxRowLength rs)) (pairAtoms 0 left (channelOutput rs)) :=
  Eq.mp (congrArg (fun n : Nat => covers (indexKeys 0 n)
    (pairAtoms 0 left (channelOutput rs))) (channelOutputLength rs))
    (pairAtomsCover 0 left (channelOutput rs))

/-- The entire arbitrary-event count of the actual ragged legacy
    output agrees with the weighted row event sum on actual inputs. -/
theorem channelOutputWeightedEvent (d : Nat) (hd : 0 < d)
    (rs : List CountChannelRow) (hn : channelNormalized d rs)
    (left : Bool) (E : Nat → Bool) :
    eventCount (pairAtoms 0 left (channelOutput rs)) E =
      weightedSum (pairAtoms 0 left (inputPairs rs))
        (fun n => eventCount (indexedKernel d hd rs hn n).atoms E) := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    let f := fun n => eventCount (indexedKernel d hd (r::rs) hn n).atoms E
    let g := fun n => eventCount (indexedKernel d hd rs hn.2 n).atoms E
    let w := pairWeight left (r.p,r.q)
    have hshift : weightedSum (pairAtoms 1 left (inputPairs rs)) f =
        weightedSum (pairAtoms 0 left (inputPairs rs)) g :=
      indexedWeightedShift 0 (pairWeights left (inputPairs rs)) f
    calc
      _ = eventCount (pairAtoms 0 left (scaleRow r.p r.q r.weights)) E +
          eventCount (pairAtoms 0 left (channelOutput rs)) E :=
        addRowsEvent 0 left _ _ E
      _ = eventCount (indexedAtoms 0 r.weights) E*w +
          weightedSum (pairAtoms 0 left (inputPairs rs)) g :=
        repairAddCongr (scaleRowEvent 0 left r.p r.q r.weights E) (ih hn.2)
      _ = w*eventCount (indexedAtoms 0 r.weights) E +
          weightedSum (pairAtoms 1 left (inputPairs rs)) f :=
        repairAddCongr (Nat.mul_comm _ _) hshift.symm
      _ = _ := rfl

theorem channelOutputEvent (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (left : Bool) (E : Nat → Bool) :
    eventCount (pairAtoms 0 left (channelOutput rs)) E =
      eventCount (channelAtoms (indexedKernel d hd rs hn)
        (pairAtoms 0 left (inputPairs rs))) E :=
  (channelOutputWeightedEvent d hd rs hn left E).trans
    (channelAtomsEvent (indexedKernel d hd rs hn)
      (pairAtoms 0 left (inputPairs rs)) E).symm

theorem channelOutputAtomCount (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (left : Bool) (y : Nat) :
    atomCount (pairAtoms 0 left (channelOutput rs)) y =
      atomCount (channelAtoms (indexedKernel d hd rs hn)
        (pairAtoms 0 left (inputPairs rs))) y :=
  channelOutputEvent d hd rs hn left (fun x => decide (x=y))

theorem channelOutputMass (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (left : Bool) :
    totalMass (pairAtoms 0 left (channelOutput rs)) =
      totalMass (pairAtoms 0 left (inputPairs rs))*d := by
  calc
    _ = eventCount (pairAtoms 0 left (channelOutput rs)) (fun _ => true) :=
      (eventCountWhole _).symm
    _ = eventCount (channelAtoms (indexedKernel d hd rs hn)
          (pairAtoms 0 left (inputPairs rs))) (fun _ => true) :=
      channelOutputEvent d hd rs hn left (fun _ => true)
    _ = totalMass (channelAtoms (indexedKernel d hd rs hn)
          (pairAtoms 0 left (inputPairs rs))) := eventCountWhole _
    _ = _ := channelAtomsMass (indexedKernel d hd rs hn)
      (pairAtoms 0 left (inputPairs rs)) d
      (fun n _ => indexedKernelMass d hd rs hn n)

/-- Equal positive input totals are explicit, not inferred merely from
    the old channel row-normalization premise. -/
def legacyInputLaw (rs : List CountChannelRow) (left : Bool)
    (M : Nat) (hM : 0 < M) (h : totalMass (pairAtoms 0 left (inputPairs rs)) = M) :
    Law Nat := pairLaw 0 left (inputPairs rs) M hM h

def legacyOutputLaw (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (left : Bool)
    (M : Nat) (hM : 0 < M) (h : totalMass (pairAtoms 0 left (inputPairs rs)) = M) :
    Law Nat :=
  pairLaw 0 left (channelOutput rs) (M*d) (Nat.mul_pos hM hd)
    ((channelOutputMass d hd rs hn left).trans (congrArg (fun n : Nat => n*d) h))

theorem legacyOutputMass (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (left : Bool)
    (M : Nat) (hM : 0 < M) (h : totalMass (pairAtoms 0 left (inputPairs rs)) = M) :
    totalMass (legacyOutputLaw d hd rs hn left M hM h).atoms = M*d :=
  (channelOutputMass d hd rs hn left).trans (congrArg (fun n : Nat => n*d) h)

theorem legacyOutputAgreement (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (left : Bool)
    (M : Nat) (hM : 0 < M) (h : totalMass (pairAtoms 0 left (inputPairs rs)) = M) :
    LawAgree (legacyOutputLaw d hd rs hn left M hM h)
      (commonMassLaw (legacyInputLaw rs left M hM h) (indexedKernel d hd rs hn)
        d hd (fun n _ => indexedKernelMass d hd rs hn n)) := by
  intro E
  let L := legacyInputLaw rs left M hM h
  let K := indexedKernel d hd rs hn
  have he : eventCount (legacyOutputLaw d hd rs hn left M hM h).atoms E =
      eventCount (commonMassLaw L K d hd (fun n _ => indexedKernelMass d hd rs hn n)).atoms E :=
    channelOutputEvent d hd rs hn left E
  have hm : totalMass (legacyOutputLaw d hd rs hn left M hM h).atoms =
      totalMass (commonMassLaw L K d hd (fun n _ => indexedKernelMass d hd rs hn n)).atoms :=
    (channelOutputMass d hd rs hn left).trans
      (commonMassOutputMass L K d hd (fun n _ => indexedKernelMass d hd rs hn n)).symm
  exact ratioByComponents _ _ he hm

theorem legacyCanonicalAgreement (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (left : Bool)
    (M : Nat) (hM : 0 < M) (h : totalMass (pairAtoms 0 left (inputPairs rs)) = M) :
    LawAgree (legacyOutputLaw d hd rs hn left M hM h)
      (channelLaw (legacyInputLaw rs left M hM h) (indexedKernel d hd rs hn)) := by
  let L := legacyInputLaw rs left M hM h
  let K := indexedKernel d hd rs hn
  let ks := support L.atoms
  have he : LawAgree (commonMassLaw L K d hd (fun n _ => indexedKernelMass d hd rs hn n))
      (channelLaw L K) :=
    commonMassAgreement L K (scaledRow K ks) d (channelScale K ks) hd
      (channelScalePositive K ks) (fun n _ => indexedKernelMass d hd rs hn n)
      (coveringRowMass L K ks (ownSupportCovers L))
      (fun x _ => lawAgreeSymm (scaledRowAgreement K ks x))
  exact lawAgreeTrans (legacyOutputAgreement d hd rs hn left M hM h) he

theorem legacyInputVariation (rs : List CountChannelRow)
    (M : Nat) (hM : 0 < M)
    (hl : totalMass (pairAtoms 0 true (inputPairs rs)) = M)
    (hq : totalMass (pairAtoms 0 false (inputPairs rs)) = M) :
    RatioEq (totalVariation (legacyInputLaw rs true M hM hl)
      (legacyInputLaw rs false M hM hq))
      ⟨inputL1 rs,2*M,Nat.mul_pos (Nat.zero_lt_succ 1) hM⟩ :=
  ratioEqTrans (indexedPairVariation 0 (inputPairs rs) M hM hl hq)
    (ratioByComponents _ _ (inputPairL1 rs) rfl)

theorem legacyOutputVariation (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (M : Nat) (hM : 0 < M)
    (hl : totalMass (pairAtoms 0 true (inputPairs rs)) = M)
    (hq : totalMass (pairAtoms 0 false (inputPairs rs)) = M) :
    RatioEq (totalVariation (legacyOutputLaw d hd rs hn true M hM hl)
      (legacyOutputLaw d hd rs hn false M hM hq))
      ⟨pairRowL1 (channelOutput rs),2*(M*d),
        Nat.mul_pos (Nat.zero_lt_succ 1) (Nat.mul_pos hM hd)⟩ :=
  indexedPairVariation 0 (channelOutput rs) (M*d) (Nat.mul_pos hM hd)
    ((channelOutputMass d hd rs hn true).trans (congrArg (fun n : Nat => n*d) hl))
    ((channelOutputMass d hd rs hn false).trans (congrArg (fun n : Nat => n*d) hq))

/-- C06: lift the ORIGINAL count-channel inequality through the
    proved exact half-L1 representations. Not a restatement of the
    new generic channel contraction theorem. -/
theorem legacyCountContraction (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (M : Nat) (hM : 0 < M)
    (hl : totalMass (pairAtoms 0 true (inputPairs rs)) = M)
    (hq : totalMass (pairAtoms 0 false (inputPairs rs)) = M) :
    RatioLE (totalVariation (legacyOutputLaw d hd rs hn true M hM hl)
      (legacyOutputLaw d hd rs hn false M hM hq))
      (totalVariation (legacyInputLaw rs true M hM hl) (legacyInputLaw rs false M hM hq)) := by
  let a := pairRowL1 (channelOutput rs)
  let b := inputL1 rs
  let R : Ratio := ⟨a,2*(M*d),Nat.mul_pos (Nat.zero_lt_succ 1) (Nat.mul_pos hM hd)⟩
  let S : Ratio := ⟨b,2*M,Nat.mul_pos (Nat.zero_lt_succ 1) hM⟩
  have h : a ≤ d*b := (m14_finiteTVContraction d rs hd hn).2
  have he : RatioLE R S := by
    change a*(2*M) ≤ b*(2*(M*d))
    calc
      _ ≤ (d*b)*(2*M) := repairMulLeRight h (2*M)
      _ = b*(d*(2*M)) := (repairMulAssoc _ _ _).trans (mulSwap _ _ _)
      _ = b*(2*(M*d)) :=
        congrArg (fun n : Nat => b*n)
          ((mulSwap d 2 M).trans (congrArg (fun n : Nat => 2*n) (Nat.mul_comm d M)))
  exact (ratioLeCongr (legacyOutputVariation d hd rs hn M hM hl hq)
    (legacyInputVariation rs M hM hl hq)).mpr he

/-- Same count-derived bound on the actual canonical output laws. -/
theorem legacyCanonicalContraction (d : Nat) (hd : 0 < d) (rs : List CountChannelRow)
    (hn : channelNormalized d rs) (M : Nat) (hM : 0 < M)
    (hl : totalMass (pairAtoms 0 true (inputPairs rs)) = M)
    (hq : totalMass (pairAtoms 0 false (inputPairs rs)) = M) :
    RatioLE (totalVariation
      (channelLaw (legacyInputLaw rs true M hM hl) (indexedKernel d hd rs hn))
      (channelLaw (legacyInputLaw rs false M hM hq) (indexedKernel d hd rs hn)))
      (totalVariation (legacyInputLaw rs true M hM hl) (legacyInputLaw rs false M hM hq)) := by
  have he := variationCongr
    (legacyOutputLaw d hd rs hn true M hM hl) (legacyOutputLaw d hd rs hn false M hM hq)
    (channelLaw (legacyInputLaw rs true M hM hl) (indexedKernel d hd rs hn))
    (channelLaw (legacyInputLaw rs false M hM hq) (indexedKernel d hd rs hn))
    (legacyCanonicalAgreement d hd rs hn true M hM hl)
    (legacyCanonicalAgreement d hd rs hn false M hM hq)
  exact (ratioLeCongr he (ratioEqRefl _)).mp (legacyCountContraction d hd rs hn M hM hl hq)

end FFBBP.CountChannelBridge
