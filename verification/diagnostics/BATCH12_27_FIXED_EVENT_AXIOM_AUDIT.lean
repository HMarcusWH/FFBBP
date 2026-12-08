import FFBBP.Foundations.FixedEventCounterexamples

/- Diagnostic only. Reconstruct the R1 wildcard definitions over the same
   finite type to isolate the suspected equation-compiler dependencies.
   Nonempty upstream reports here are not accepted proof dependencies. -/
namespace FFBBP.Batch1227Diagnostic
open FFBBP.FixedEventCounterexamples

def r1EventA : Atom → Bool
  | .a => true
  | _ => false

def r1EventB : Atom → Bool
  | .b => true
  | _ => false

#print axioms r1EventA
#print axioms r1EventB
#print axioms Atom.rec
#print axioms Atom.casesOn
#print axioms Expert.rec
#print axioms Snapshot.rec
#print axioms Bool.rec
#print axioms Bool.noConfusion
#print axioms eventA
#print axioms eventB
#print axioms jointFailure
#print axioms jointSuccess
#print axioms g98Law
#print axioms g99Law
#print axioms ownEvent
#print axioms levelDen
#print axioms frozenNumerator
#print axioms levelNumerator
#print axioms levelValue
#print axioms levelMean
#print axioms crosses
#print axioms everCrosses
#print axioms fixtureWinner
#print axioms reportedNumerator
#print axioms reportedCrossing
#print axioms averageNumerator
#print axioms averageMean
#print axioms averageCrossing
#print axioms Nat.mul_one
#print axioms Nat.one_mul
#print axioms FiniteLaw.probabilityDisjointUnion
#print axioms FiniteLaw.probabilityComplement

end FFBBP.Batch1227Diagnostic
