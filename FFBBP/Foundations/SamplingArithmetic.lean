import FFBBP.Foundations.FiniteArithmetic

namespace FFBBP.SamplingArithmetic
open FiniteLaw.Arithmetic

/- Explicit symbolic natural-number identities. A deterministic authoring
   rewrite pass expands and orders polynomials, emitting only ordinary
   constructive Lean equality proofs using the accepted arithmetic. -/

private theorem addSwap (a b c : Nat) : a + (b + c) = b + (a + c) :=
  ((Nat.add_assoc a b c).symm.trans
    (congrArg (fun z : Nat => z + c) (Nat.add_comm a b))).trans
      (Nat.add_assoc b a c)

theorem exactDifference (a b c : Nat) (h : a = b + c) :
    a - b = c := by
  calc
    _ = (b + c) - b := congrArg (fun z : Nat => z - b) h
    _ = (c + b) - b := congrArg (fun z : Nat => z - b) (Nat.add_comm b c)
    _ = _ := repairSubCancel _ _

theorem squareSum (a b : Nat) :
    ((a + b) * (a + b)) = (((a * a) + ((a * b) + (a * b))) + (b * b)) := by
  have hl : ((a + b) * (a + b)) = ((a * a) + ((a * b) + ((a * b) + (b * b)))) := by
    calc
      ((a + b) * (a + b)) = ((a * (a + b)) + (b * (a + b))) := addMul (a) (b) ((a + b))
      _ = (((a * a) + (a * b)) + (b * (a + b))) := congrArg (fun z : Nat => (z + (b * (a + b)))) (repairMulAdd (a) (a) (b))
      _ = ((a * a) + ((a * b) + (b * (a + b)))) := Nat.add_assoc ((a * a)) ((a * b)) ((b * (a + b)))
      _ = ((a * a) + ((a * b) + ((b * a) + (b * b)))) := congrArg (fun z : Nat => ((a * a) + z)) (congrArg (fun z : Nat => ((a * b) + z)) (repairMulAdd (b) (a) (b)))
      _ = ((a * a) + ((a * b) + ((a * b) + (b * b)))) := congrArg (fun z : Nat => ((a * a) + z)) (congrArg (fun z : Nat => ((a * b) + z)) (congrArg (fun z : Nat => (z + (b * b))) (Nat.mul_comm (b) (a))))
  have hr : (((a * a) + ((a * b) + (a * b))) + (b * b)) = ((a * a) + ((a * b) + ((a * b) + (b * b)))) := by
    calc
      (((a * a) + ((a * b) + (a * b))) + (b * b)) = ((a * a) + (((a * b) + (a * b)) + (b * b))) := Nat.add_assoc ((a * a)) (((a * b) + (a * b))) ((b * b))
      _ = ((a * a) + ((a * b) + ((a * b) + (b * b)))) := congrArg (fun z : Nat => ((a * a) + z)) (Nat.add_assoc ((a * b)) ((a * b)) ((b * b)))
  exact hl.trans hr.symm

theorem rawSumExpansion (a b s u t v : Nat) :
    ((a * b) * (((t * b) + ((s * u) + (s * u))) + (a * v))) = ((((a * t) * (b * b)) + (((s * b) * (a * u)) + ((s * b) * (a * u)))) + ((a * a) * (b * v))) := by
  have hl : ((a * b) * (((t * b) + ((s * u) + (s * u))) + (a * v))) = ((a * (a * (b * v))) + ((a * (b * (b * t))) + ((a * (b * (s * u))) + (a * (b * (s * u)))))) := by
    calc
      ((a * b) * (((t * b) + ((s * u) + (s * u))) + (a * v))) = (((a * b) * ((t * b) + ((s * u) + (s * u)))) + ((a * b) * (a * v))) := repairMulAdd ((a * b)) (((t * b) + ((s * u) + (s * u)))) ((a * v))
      _ = ((((a * b) * (t * b)) + ((a * b) * ((s * u) + (s * u)))) + ((a * b) * (a * v))) := congrArg (fun z : Nat => (z + ((a * b) * (a * v)))) (repairMulAdd ((a * b)) ((t * b)) (((s * u) + (s * u))))
      _ = (((a * b) * (t * b)) + (((a * b) * ((s * u) + (s * u))) + ((a * b) * (a * v)))) := Nat.add_assoc (((a * b) * (t * b))) (((a * b) * ((s * u) + (s * u)))) (((a * b) * (a * v)))
      _ = ((a * (b * (t * b))) + (((a * b) * ((s * u) + (s * u))) + ((a * b) * (a * v)))) := congrArg (fun z : Nat => (z + (((a * b) * ((s * u) + (s * u))) + ((a * b) * (a * v))))) (repairMulAssoc (a) (b) ((t * b)))
      _ = ((a * (b * (b * t))) + (((a * b) * ((s * u) + (s * u))) + ((a * b) * (a * v)))) := congrArg (fun z : Nat => (z + (((a * b) * ((s * u) + (s * u))) + ((a * b) * (a * v))))) (congrArg (fun z : Nat => (a * z)) (congrArg (fun z : Nat => (b * z)) (Nat.mul_comm (t) (b))))
      _ = ((a * (b * (b * t))) + ((((a * b) * (s * u)) + ((a * b) * (s * u))) + ((a * b) * (a * v)))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => (z + ((a * b) * (a * v)))) (repairMulAdd ((a * b)) ((s * u)) ((s * u))))
      _ = ((a * (b * (b * t))) + (((a * b) * (s * u)) + (((a * b) * (s * u)) + ((a * b) * (a * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (Nat.add_assoc (((a * b) * (s * u))) (((a * b) * (s * u))) (((a * b) * (a * v))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + (((a * b) * (s * u)) + ((a * b) * (a * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => (z + (((a * b) * (s * u)) + ((a * b) * (a * v))))) (repairMulAssoc (a) (b) ((s * u))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * b) * (a * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * b) * (a * v)))) (repairMulAssoc (a) (b) ((s * u)))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (a * (b * (a * v)))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (repairMulAssoc (a) (b) ((a * v)))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (a * (a * (b * v)))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (a * z)) (mulSwap (b) (a) (v)))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((a * (a * (b * v))) + (a * (b * (s * u)))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (Nat.add_comm ((a * (b * (s * u)))) ((a * (a * (b * v))))))
      _ = ((a * (b * (b * t))) + ((a * (a * (b * v))) + ((a * (b * (s * u))) + (a * (b * (s * u)))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * (b * v)))) ((a * (b * (s * u)))))
      _ = ((a * (a * (b * v))) + ((a * (b * (b * t))) + ((a * (b * (s * u))) + (a * (b * (s * u)))))) := addSwap ((a * (b * (b * t)))) ((a * (a * (b * v)))) (((a * (b * (s * u))) + (a * (b * (s * u)))))
  have hr : ((((a * t) * (b * b)) + (((s * b) * (a * u)) + ((s * b) * (a * u)))) + ((a * a) * (b * v))) = ((a * (a * (b * v))) + ((a * (b * (b * t))) + ((a * (b * (s * u))) + (a * (b * (s * u)))))) := by
    calc
      ((((a * t) * (b * b)) + (((s * b) * (a * u)) + ((s * b) * (a * u)))) + ((a * a) * (b * v))) = (((a * t) * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * (b * v)))) := Nat.add_assoc (((a * t) * (b * b))) ((((s * b) * (a * u)) + ((s * b) * (a * u)))) (((a * a) * (b * v)))
      _ = ((a * (t * (b * b))) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * (b * v)))) := congrArg (fun z : Nat => (z + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * (b * v))))) (repairMulAssoc (a) (t) ((b * b)))
      _ = ((a * (b * (t * b))) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * (b * v)))) := congrArg (fun z : Nat => (z + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * (b * v))))) (congrArg (fun z : Nat => (a * z)) (mulSwap (t) (b) (b)))
      _ = ((a * (b * (b * t))) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * (b * v)))) := congrArg (fun z : Nat => (z + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * (b * v))))) (congrArg (fun z : Nat => (a * z)) (congrArg (fun z : Nat => (b * z)) (Nat.mul_comm (t) (b))))
      _ = ((a * (b * (b * t))) + (((s * b) * (a * u)) + (((s * b) * (a * u)) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (Nat.add_assoc (((s * b) * (a * u))) (((s * b) * (a * u))) (((a * a) * (b * v))))
      _ = ((a * (b * (b * t))) + ((s * (b * (a * u))) + (((s * b) * (a * u)) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + ((a * a) * (b * v))))) (repairMulAssoc (s) (b) ((a * u))))
      _ = ((a * (b * (b * t))) + ((s * (a * (b * u))) + (((s * b) * (a * u)) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + ((a * a) * (b * v))))) (congrArg (fun z : Nat => (s * z)) (mulSwap (b) (a) (u))))
      _ = ((a * (b * (b * t))) + ((a * (s * (b * u))) + (((s * b) * (a * u)) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + ((a * a) * (b * v))))) (mulSwap (s) (a) ((b * u))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + (((s * b) * (a * u)) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + ((a * a) * (b * v))))) (congrArg (fun z : Nat => (a * z)) (mulSwap (s) (b) (u))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((s * (b * (a * u))) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * (b * v)))) (repairMulAssoc (s) (b) ((a * u)))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((s * (a * (b * u))) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * (b * v)))) (congrArg (fun z : Nat => (s * z)) (mulSwap (b) (a) (u)))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((a * (s * (b * u))) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * (b * v)))) (mulSwap (s) (a) ((b * u)))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * a) * (b * v))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * (b * v)))) (congrArg (fun z : Nat => (a * z)) (mulSwap (s) (b) (u)))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (a * (a * (b * v)))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (repairMulAssoc (a) (a) ((b * v)))))
      _ = ((a * (b * (b * t))) + ((a * (b * (s * u))) + ((a * (a * (b * v))) + (a * (b * (s * u)))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (Nat.add_comm ((a * (b * (s * u)))) ((a * (a * (b * v))))))
      _ = ((a * (b * (b * t))) + ((a * (a * (b * v))) + ((a * (b * (s * u))) + (a * (b * (s * u)))))) := congrArg (fun z : Nat => ((a * (b * (b * t))) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * (b * v)))) ((a * (b * (s * u)))))
      _ = ((a * (a * (b * v))) + ((a * (b * (b * t))) + ((a * (b * (s * u))) + (a * (b * (s * u)))))) := addSwap ((a * (b * (b * t)))) ((a * (a * (b * v)))) (((a * (b * (s * u))) + (a * (b * (s * u)))))
  exact hl.trans hr.symm

theorem varianceSumExpansion (a b s u vl vk : Nat) :
    (((((s * s) + vl) * (b * b)) + (((s * b) * (a * u)) + ((s * b) * (a * u)))) + ((a * a) * ((u * u) + vk))) = ((((s * b) + (a * u)) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))) := by
  have hl : (((((s * s) + vl) * (b * b)) + (((s * b) * (a * u)) + ((s * b) * (a * u)))) + ((a * a) * ((u * u) + vk))) = ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((b * (b * (s * s))) + (b * (b * vl))))))) := by
    calc
      (((((s * s) + vl) * (b * b)) + (((s * b) * (a * u)) + ((s * b) * (a * u)))) + ((a * a) * ((u * u) + vk))) = ((((s * s) + vl) * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk)))) := Nat.add_assoc ((((s * s) + vl) * (b * b))) ((((s * b) * (a * u)) + ((s * b) * (a * u)))) (((a * a) * ((u * u) + vk)))
      _ = ((((s * s) * (b * b)) + (vl * (b * b))) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk)))) := congrArg (fun z : Nat => (z + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) (addMul ((s * s)) (vl) ((b * b)))
      _ = (((s * s) * (b * b)) + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) := Nat.add_assoc (((s * s) * (b * b))) ((vl * (b * b))) (((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))
      _ = ((s * (s * (b * b))) + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) := congrArg (fun z : Nat => (z + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk)))))) (repairMulAssoc (s) (s) ((b * b)))
      _ = ((s * (b * (s * b))) + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) := congrArg (fun z : Nat => (z + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk)))))) (congrArg (fun z : Nat => (s * z)) (mulSwap (s) (b) (b)))
      _ = ((s * (b * (b * s))) + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) := congrArg (fun z : Nat => (z + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk)))))) (congrArg (fun z : Nat => (s * z)) (congrArg (fun z : Nat => (b * z)) (Nat.mul_comm (s) (b))))
      _ = ((b * (s * (b * s))) + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) := congrArg (fun z : Nat => (z + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk)))))) (mulSwap (s) (b) ((b * s)))
      _ = ((b * (b * (s * s))) + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) := congrArg (fun z : Nat => (z + ((vl * (b * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk)))))) (congrArg (fun z : Nat => (b * z)) (mulSwap (s) (b) (s)))
      _ = ((b * (b * (s * s))) + ((b * (vl * b)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => (z + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) (mulSwap (vl) (b) (b)))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => (z + ((((s * b) * (a * u)) + ((s * b) * (a * u))) + ((a * a) * ((u * u) + vk))))) (congrArg (fun z : Nat => (b * z)) (Nat.mul_comm (vl) (b))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + (((s * b) * (a * u)) + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (Nat.add_assoc (((s * b) * (a * u))) (((s * b) * (a * u))) (((a * a) * ((u * u) + vk)))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((s * (b * (a * u))) + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk))))) (repairMulAssoc (s) (b) ((a * u)))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((s * (a * (b * u))) + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk))))) (congrArg (fun z : Nat => (s * z)) (mulSwap (b) (a) (u)))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (s * (b * u))) + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk))))) (mulSwap (s) (a) ((b * u)))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + ((a * a) * ((u * u) + vk))))) (congrArg (fun z : Nat => (a * z)) (mulSwap (s) (b) (u)))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((s * (b * (a * u))) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * ((u * u) + vk)))) (repairMulAssoc (s) (b) ((a * u))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((s * (a * (b * u))) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * ((u * u) + vk)))) (congrArg (fun z : Nat => (s * z)) (mulSwap (b) (a) (u))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((a * (s * (b * u))) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * ((u * u) + vk)))) (mulSwap (s) (a) ((b * u))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * a) * ((u * u) + vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * ((u * u) + vk)))) (congrArg (fun z : Nat => (a * z)) (mulSwap (s) (b) (u))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (((a * a) * (u * u)) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (repairMulAdd ((a * a)) ((u * u)) (vk)))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * vk))) (repairMulAssoc (a) (a) ((u * u)))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + (a * (a * vk))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (repairMulAssoc (a) (a) (vk))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + ((a * (b * (s * u))) + (a * (a * vk))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * (u * u)))) ((a * (a * vk))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + ((a * (a * vk)) + (a * (b * (s * u)))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (Nat.add_comm ((a * (b * (s * u)))) ((a * (a * vk)))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (a * (u * u))) + ((a * (b * (s * u))) + ((a * (a * vk)) + (a * (b * (s * u)))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * (u * u)))) (((a * (a * vk)) + (a * (b * (s * u)))))))
      _ = ((b * (b * (s * s))) + ((b * (b * vl)) + ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + (a * (b * (s * u)))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * vk))) ((a * (b * (s * u)))))))
      _ = ((b * (b * (s * s))) + ((a * (a * (u * u))) + ((b * (b * vl)) + ((a * (a * vk)) + ((a * (b * (s * u))) + (a * (b * (s * u)))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (addSwap ((b * (b * vl))) ((a * (a * (u * u)))) (((a * (a * vk)) + ((a * (b * (s * u))) + (a * (b * (s * u)))))))
      _ = ((b * (b * (s * s))) + ((a * (a * (u * u))) + ((a * (a * vk)) + ((b * (b * vl)) + ((a * (b * (s * u))) + (a * (b * (s * u)))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (addSwap ((b * (b * vl))) ((a * (a * vk))) (((a * (b * (s * u))) + (a * (b * (s * u)))))))
      _ = ((b * (b * (s * s))) + ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((b * (b * vl)) + (a * (b * (s * u)))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (congrArg (fun z : Nat => ((a * (a * vk)) + z)) (addSwap ((b * (b * vl))) ((a * (b * (s * u)))) ((a * (b * (s * u)))))))
      _ = ((b * (b * (s * s))) + ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (congrArg (fun z : Nat => ((a * (a * vk)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (Nat.add_comm ((b * (b * vl))) ((a * (b * (s * u))))))))
      _ = ((a * (a * (u * u))) + ((b * (b * (s * s))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))) := addSwap ((b * (b * (s * s)))) ((a * (a * (u * u)))) (((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))
      _ = ((a * (a * (u * u))) + ((a * (a * vk)) + ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (addSwap ((b * (b * (s * s)))) ((a * (a * vk))) (((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))
      _ = ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((b * (b * (s * s))) + ((a * (b * (s * u))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (congrArg (fun z : Nat => ((a * (a * vk)) + z)) (addSwap ((b * (b * (s * s)))) ((a * (b * (s * u)))) (((a * (b * (s * u))) + (b * (b * vl))))))
      _ = ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((b * (b * (s * s))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (congrArg (fun z : Nat => ((a * (a * vk)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (addSwap ((b * (b * (s * s)))) ((a * (b * (s * u)))) ((b * (b * vl))))))
  have hr : ((((s * b) + (a * u)) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))) = ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((b * (b * (s * s))) + (b * (b * vl))))))) := by
    calc
      ((((s * b) + (a * u)) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))) = ((((s * b) * ((s * b) + (a * u))) + ((a * u) * ((s * b) + (a * u)))) + (((b * b) * vl) + ((a * a) * vk))) := congrArg (fun z : Nat => (z + (((b * b) * vl) + ((a * a) * vk)))) (addMul ((s * b)) ((a * u)) (((s * b) + (a * u))))
      _ = (((s * b) * ((s * b) + (a * u))) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk)))) := Nat.add_assoc (((s * b) * ((s * b) + (a * u)))) (((a * u) * ((s * b) + (a * u)))) ((((b * b) * vl) + ((a * a) * vk)))
      _ = ((((s * b) * (s * b)) + ((s * b) * (a * u))) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk)))) := congrArg (fun z : Nat => (z + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) (repairMulAdd ((s * b)) ((s * b)) ((a * u)))
      _ = (((s * b) * (s * b)) + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := Nat.add_assoc (((s * b) * (s * b))) (((s * b) * (a * u))) ((((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))
      _ = ((s * (b * (s * b))) + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk)))))) (repairMulAssoc (s) (b) ((s * b)))
      _ = ((s * (b * (b * s))) + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk)))))) (congrArg (fun z : Nat => (s * z)) (congrArg (fun z : Nat => (b * z)) (Nat.mul_comm (s) (b))))
      _ = ((b * (s * (b * s))) + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk)))))) (mulSwap (s) (b) ((b * s)))
      _ = ((b * (b * (s * s))) + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => (z + (((s * b) * (a * u)) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk)))))) (congrArg (fun z : Nat => (b * z)) (mulSwap (s) (b) (s)))
      _ = ((b * (b * (s * s))) + ((s * (b * (a * u))) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => (z + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) (repairMulAssoc (s) (b) ((a * u))))
      _ = ((b * (b * (s * s))) + ((s * (a * (b * u))) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => (z + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) (congrArg (fun z : Nat => (s * z)) (mulSwap (b) (a) (u))))
      _ = ((b * (b * (s * s))) + ((a * (s * (b * u))) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => (z + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) (mulSwap (s) (a) ((b * u))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => (z + (((a * u) * ((s * b) + (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) (congrArg (fun z : Nat => (a * z)) (mulSwap (s) (b) (u))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((((a * u) * (s * b)) + ((a * u) * (a * u))) + (((b * b) * vl) + ((a * a) * vk))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + (((b * b) * vl) + ((a * a) * vk)))) (repairMulAdd ((a * u)) ((s * b)) ((a * u)))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + (((a * u) * (s * b)) + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (Nat.add_assoc (((a * u) * (s * b))) (((a * u) * (a * u))) ((((b * b) * vl) + ((a * a) * vk)))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (u * (s * b))) + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk))))) (repairMulAssoc (a) (u) ((s * b)))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (u * (b * s))) + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk))))) (congrArg (fun z : Nat => (a * z)) (congrArg (fun z : Nat => (u * z)) (Nat.mul_comm (s) (b))))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (u * s))) + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk))))) (congrArg (fun z : Nat => (a * z)) (mulSwap (u) (b) (s)))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + (((a * u) * (a * u)) + (((b * b) * vl) + ((a * a) * vk))))) (congrArg (fun z : Nat => (a * z)) (congrArg (fun z : Nat => (b * z)) (Nat.mul_comm (u) (s))))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * (u * (a * u))) + (((b * b) * vl) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + (((b * b) * vl) + ((a * a) * vk)))) (repairMulAssoc (a) (u) ((a * u))))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + (((b * b) * vl) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => (z + (((b * b) * vl) + ((a * a) * vk)))) (congrArg (fun z : Nat => (a * z)) (mulSwap (u) (a) (u))))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + ((b * (b * vl)) + ((a * a) * vk)))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (congrArg (fun z : Nat => (z + ((a * a) * vk))) (repairMulAssoc (b) (b) (vl))))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + ((b * (b * vl)) + (a * (a * vk))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (congrArg (fun z : Nat => ((b * (b * vl)) + z)) (repairMulAssoc (a) (a) (vk))))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + ((a * (a * vk)) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (Nat.add_comm ((b * (b * vl))) ((a * (a * vk)))))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + ((a * (b * (s * u))) + ((a * (a * vk)) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * (u * u)))) (((a * (a * vk)) + (b * (b * vl))))))
      _ = ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * vk))) ((b * (b * vl))))))
      _ = ((b * (b * (s * s))) + ((a * (a * (u * u))) + ((a * (b * (s * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * (u * u)))) (((a * (a * vk)) + ((a * (b * (s * u))) + (b * (b * vl))))))
      _ = ((b * (b * (s * s))) + ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((b * (b * (s * s))) + z)) (congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (addSwap ((a * (b * (s * u)))) ((a * (a * vk))) (((a * (b * (s * u))) + (b * (b * vl))))))
      _ = ((a * (a * (u * u))) + ((b * (b * (s * s))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))) := addSwap ((b * (b * (s * s)))) ((a * (a * (u * u)))) (((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))
      _ = ((a * (a * (u * u))) + ((a * (a * vk)) + ((b * (b * (s * s))) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (addSwap ((b * (b * (s * s)))) ((a * (a * vk))) (((a * (b * (s * u))) + ((a * (b * (s * u))) + (b * (b * vl))))))
      _ = ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((b * (b * (s * s))) + ((a * (b * (s * u))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (congrArg (fun z : Nat => ((a * (a * vk)) + z)) (addSwap ((b * (b * (s * s)))) ((a * (b * (s * u)))) (((a * (b * (s * u))) + (b * (b * vl))))))
      _ = ((a * (a * (u * u))) + ((a * (a * vk)) + ((a * (b * (s * u))) + ((a * (b * (s * u))) + ((b * (b * (s * s))) + (b * (b * vl))))))) := congrArg (fun z : Nat => ((a * (a * (u * u))) + z)) (congrArg (fun z : Nat => ((a * (a * vk)) + z)) (congrArg (fun z : Nat => ((a * (b * (s * u))) + z)) (addSwap ((b * (b * (s * s)))) ((a * (b * (s * u)))) ((b * (b * vl))))))
  exact hl.trans hr.symm

theorem firstStepExpand (d s m p : Nat) :
    (d * ((s * d) + (m * p))) = (((d * s) * d) + ((m * d) * p)) := by
  have hl : (d * ((s * d) + (m * p))) = ((d * (d * s)) + (d * (m * p))) := by
    calc
      (d * ((s * d) + (m * p))) = ((d * (s * d)) + (d * (m * p))) := repairMulAdd (d) ((s * d)) ((m * p))
      _ = ((d * (d * s)) + (d * (m * p))) := congrArg (fun z : Nat => (z + (d * (m * p)))) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (s) (d)))
  have hr : (((d * s) * d) + ((m * d) * p)) = ((d * (d * s)) + (d * (m * p))) := by
    calc
      (((d * s) * d) + ((m * d) * p)) = ((d * (s * d)) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (repairMulAssoc (d) (s) (d))
      _ = ((d * (d * s)) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (s) (d)))
      _ = ((d * (d * s)) + (m * (d * p))) := congrArg (fun z : Nat => ((d * (d * s)) + z)) (repairMulAssoc (m) (d) (p))
      _ = ((d * (d * s)) + (d * (m * p))) := congrArg (fun z : Nat => ((d * (d * s)) + z)) (mulSwap (m) (d) (p))
  exact hl.trans hr.symm

theorem firstStepCollect (n p m d : Nat) :
    ((((n * p) * m) * d) + ((m * d) * p)) = (((n + 1) * p) * (m * d)) := by
  have hl : ((((n * p) * m) * d) + ((m * d) * p)) = ((d * (m * (n * p))) + (d * (m * p))) := by
    calc
      ((((n * p) * m) * d) + ((m * d) * p)) = (((n * p) * (m * d)) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (repairMulAssoc ((n * p)) (m) (d))
      _ = ((n * (p * (m * d))) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (repairMulAssoc (n) (p) ((m * d)))
      _ = ((n * (p * (d * m))) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (Nat.mul_comm (m) (d))))
      _ = ((n * (d * (p * m))) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (congrArg (fun z : Nat => (n * z)) (mulSwap (p) (d) (m)))
      _ = ((n * (d * (m * p))) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (p) (m))))
      _ = ((d * (n * (m * p))) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (mulSwap (n) (d) ((m * p)))
      _ = ((d * (m * (n * p))) + ((m * d) * p)) := congrArg (fun z : Nat => (z + ((m * d) * p))) (congrArg (fun z : Nat => (d * z)) (mulSwap (n) (m) (p)))
      _ = ((d * (m * (n * p))) + (m * (d * p))) := congrArg (fun z : Nat => ((d * (m * (n * p))) + z)) (repairMulAssoc (m) (d) (p))
      _ = ((d * (m * (n * p))) + (d * (m * p))) := congrArg (fun z : Nat => ((d * (m * (n * p))) + z)) (mulSwap (m) (d) (p))
  have hr : (((n + 1) * p) * (m * d)) = ((d * (m * (n * p))) + (d * (m * p))) := by
    calc
      (((n + 1) * p) * (m * d)) = ((n + 1) * (p * (m * d))) := repairMulAssoc ((n + 1)) (p) ((m * d))
      _ = ((n * (p * (m * d))) + (1 * (p * (m * d)))) := addMul (n) (1) ((p * (m * d)))
      _ = ((n * (p * (d * m))) + (1 * (p * (m * d)))) := congrArg (fun z : Nat => (z + (1 * (p * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (Nat.mul_comm (m) (d))))
      _ = ((n * (d * (p * m))) + (1 * (p * (m * d)))) := congrArg (fun z : Nat => (z + (1 * (p * (m * d))))) (congrArg (fun z : Nat => (n * z)) (mulSwap (p) (d) (m)))
      _ = ((n * (d * (m * p))) + (1 * (p * (m * d)))) := congrArg (fun z : Nat => (z + (1 * (p * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (p) (m))))
      _ = ((d * (n * (m * p))) + (1 * (p * (m * d)))) := congrArg (fun z : Nat => (z + (1 * (p * (m * d))))) (mulSwap (n) (d) ((m * p)))
      _ = ((d * (m * (n * p))) + (1 * (p * (m * d)))) := congrArg (fun z : Nat => (z + (1 * (p * (m * d))))) (congrArg (fun z : Nat => (d * z)) (mulSwap (n) (m) (p)))
      _ = ((d * (m * (n * p))) + (p * (m * d))) := congrArg (fun z : Nat => ((d * (m * (n * p))) + z)) (Nat.one_mul ((p * (m * d))))
      _ = ((d * (m * (n * p))) + (p * (d * m))) := congrArg (fun z : Nat => ((d * (m * (n * p))) + z)) (congrArg (fun z : Nat => (p * z)) (Nat.mul_comm (m) (d)))
      _ = ((d * (m * (n * p))) + (d * (p * m))) := congrArg (fun z : Nat => ((d * (m * (n * p))) + z)) (mulSwap (p) (d) (m))
      _ = ((d * (m * (n * p))) + (d * (m * p))) := congrArg (fun z : Nat => ((d * (m * (n * p))) + z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (p) (m)))
  exact hl.trans hr.symm

theorem varianceStepExpand (d m v p q : Nat) :
    ((d * d) * (((d * d) * v) + ((m * m) * (p * q)))) = ((((d * d) * v) * (d * d)) + ((p * q) * ((m * d) * (m * d)))) := by
  have hl : ((d * d) * (((d * d) * v) + ((m * m) * (p * q)))) = ((d * (d * (d * (d * v)))) + (d * (d * (m * (m * (p * q)))))) := by
    calc
      ((d * d) * (((d * d) * v) + ((m * m) * (p * q)))) = (((d * d) * ((d * d) * v)) + ((d * d) * ((m * m) * (p * q)))) := repairMulAdd ((d * d)) (((d * d) * v)) (((m * m) * (p * q)))
      _ = ((d * (d * ((d * d) * v))) + ((d * d) * ((m * m) * (p * q)))) := congrArg (fun z : Nat => (z + ((d * d) * ((m * m) * (p * q))))) (repairMulAssoc (d) (d) (((d * d) * v)))
      _ = ((d * (d * (d * (d * v)))) + ((d * d) * ((m * m) * (p * q)))) := congrArg (fun z : Nat => (z + ((d * d) * ((m * m) * (p * q))))) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (repairMulAssoc (d) (d) (v))))
      _ = ((d * (d * (d * (d * v)))) + (d * (d * ((m * m) * (p * q))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (repairMulAssoc (d) (d) (((m * m) * (p * q))))
      _ = ((d * (d * (d * (d * v)))) + (d * (d * (m * (m * (p * q)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (repairMulAssoc (m) (m) ((p * q)))))
  have hr : ((((d * d) * v) * (d * d)) + ((p * q) * ((m * d) * (m * d)))) = ((d * (d * (d * (d * v)))) + (d * (d * (m * (m * (p * q)))))) := by
    calc
      ((((d * d) * v) * (d * d)) + ((p * q) * ((m * d) * (m * d)))) = (((d * d) * (v * (d * d))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (repairMulAssoc ((d * d)) (v) ((d * d)))
      _ = ((d * (d * (v * (d * d)))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (repairMulAssoc (d) (d) ((v * (d * d))))
      _ = ((d * (d * (d * (v * d)))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (v) (d) (d))))
      _ = ((d * (d * (d * (d * v)))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (v) (d)))))
      _ = ((d * (d * (d * (d * v)))) + (p * (q * ((m * d) * (m * d))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (repairMulAssoc (p) (q) (((m * d) * (m * d))))
      _ = ((d * (d * (d * (d * v)))) + (p * (q * (m * (d * (m * d)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (repairMulAssoc (m) (d) ((m * d)))))
      _ = ((d * (d * (d * (d * v)))) + (p * (q * (m * (d * (d * m)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (m) (d))))))
      _ = ((d * (d * (d * (d * v)))) + (p * (q * (d * (m * (d * m)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (mulSwap (m) (d) ((d * m)))))
      _ = ((d * (d * (d * (d * v)))) + (p * (q * (d * (d * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (m) (d) (m)))))
      _ = ((d * (d * (d * (d * v)))) + (p * (d * (q * (d * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (p * z)) (mulSwap (q) (d) ((d * (m * m)))))
      _ = ((d * (d * (d * (d * v)))) + (p * (d * (d * (q * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (d) ((m * m)))))
      _ = ((d * (d * (d * (d * v)))) + (p * (d * (d * (m * (q * m)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (m) (m)))))
      _ = ((d * (d * (d * (d * v)))) + (p * (d * (d * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (Nat.mul_comm (q) (m))))))
      _ = ((d * (d * (d * (d * v)))) + (d * (p * (d * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (mulSwap (p) (d) ((d * (m * (m * q)))))
      _ = ((d * (d * (d * (d * v)))) + (d * (d * (p * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (d) ((m * (m * q)))))
      _ = ((d * (d * (d * (d * v)))) + (d * (d * (m * (p * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (m) ((m * q)))))
      _ = ((d * (d * (d * (d * v)))) + (d * (d * (m * (m * (p * q)))))) := congrArg (fun z : Nat => ((d * (d * (d * (d * v)))) + z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (p) (m) (q)))))
  exact hl.trans hr.symm

theorem varianceStepCollect (n p q m d : Nat) :
    ((((n * (p * q)) * (m * m)) * (d * d)) + ((p * q) * ((m * d) * (m * d)))) = (((n + 1) * (p * q)) * ((m * d) * (m * d))) := by
  have hl : ((((n * (p * q)) * (m * m)) * (d * d)) + ((p * q) * ((m * d) * (m * d)))) = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (d * (m * (m * (p * q)))))) := by
    calc
      ((((n * (p * q)) * (m * m)) * (d * d)) + ((p * q) * ((m * d) * (m * d)))) = (((n * (p * q)) * ((m * m) * (d * d))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (repairMulAssoc ((n * (p * q))) ((m * m)) ((d * d)))
      _ = ((n * ((p * q) * ((m * m) * (d * d)))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (repairMulAssoc (n) ((p * q)) (((m * m) * (d * d))))
      _ = ((n * (p * (q * ((m * m) * (d * d))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (repairMulAssoc (p) (q) (((m * m) * (d * d)))))
      _ = ((n * (p * (q * (m * (m * (d * d)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (repairMulAssoc (m) (m) ((d * d))))))
      _ = ((n * (p * (q * (m * (d * (m * d)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (m) (d) (d))))))
      _ = ((n * (p * (q * (m * (d * (d * m)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (m) (d)))))))
      _ = ((n * (p * (q * (d * (m * (d * m)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (mulSwap (m) (d) ((d * m))))))
      _ = ((n * (p * (q * (d * (d * (m * m)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (m) (d) (m))))))
      _ = ((n * (p * (d * (q * (d * (m * m)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (mulSwap (q) (d) ((d * (m * m))))))
      _ = ((n * (p * (d * (d * (q * (m * m)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (d) ((m * m))))))
      _ = ((n * (p * (d * (d * (m * (q * m)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (m) (m))))))
      _ = ((n * (p * (d * (d * (m * (m * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (Nat.mul_comm (q) (m)))))))
      _ = ((n * (d * (p * (d * (m * (m * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (mulSwap (p) (d) ((d * (m * (m * q))))))
      _ = ((n * (d * (d * (p * (m * (m * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (d) ((m * (m * q))))))
      _ = ((n * (d * (d * (m * (p * (m * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (m) ((m * q))))))
      _ = ((n * (d * (d * (m * (m * (p * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (p) (m) (q))))))
      _ = ((d * (n * (d * (m * (m * (p * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (mulSwap (n) (d) ((d * (m * (m * (p * q))))))
      _ = ((d * (d * (n * (m * (m * (p * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (d * z)) (mulSwap (n) (d) ((m * (m * (p * q))))))
      _ = ((d * (d * (m * (n * (m * (p * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (n) (m) ((m * (p * q))))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => (z + ((p * q) * ((m * d) * (m * d))))) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (n) (m) ((p * q))))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * ((m * d) * (m * d))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (repairMulAssoc (p) (q) (((m * d) * (m * d))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * (m * (d * (m * d)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (repairMulAssoc (m) (d) ((m * d)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * (m * (d * (d * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (m) (d))))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * (d * (m * (d * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (mulSwap (m) (d) ((d * m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * (d * (d * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (m) (d) (m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (d * (q * (d * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (mulSwap (q) (d) ((d * (m * m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (d * (d * (q * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (d) ((m * m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (d * (d * (m * (q * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (m) (m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (d * (d * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (Nat.mul_comm (q) (m))))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (p * (d * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (mulSwap (p) (d) ((d * (m * (m * q)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (d * (p * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (d) ((m * (m * q)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (d * (m * (p * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (m) ((m * q)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (d * (m * (m * (p * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (p) (m) (q)))))
  have hr : (((n + 1) * (p * q)) * ((m * d) * (m * d))) = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (d * (m * (m * (p * q)))))) := by
    calc
      (((n + 1) * (p * q)) * ((m * d) * (m * d))) = ((n + 1) * ((p * q) * ((m * d) * (m * d)))) := repairMulAssoc ((n + 1)) ((p * q)) (((m * d) * (m * d)))
      _ = ((n * ((p * q) * ((m * d) * (m * d)))) + (1 * ((p * q) * ((m * d) * (m * d))))) := addMul (n) (1) (((p * q) * ((m * d) * (m * d))))
      _ = ((n * (p * (q * ((m * d) * (m * d))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (repairMulAssoc (p) (q) (((m * d) * (m * d)))))
      _ = ((n * (p * (q * (m * (d * (m * d)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (repairMulAssoc (m) (d) ((m * d))))))
      _ = ((n * (p * (q * (m * (d * (d * m)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (m) (d)))))))
      _ = ((n * (p * (q * (d * (m * (d * m)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (mulSwap (m) (d) ((d * m))))))
      _ = ((n * (p * (q * (d * (d * (m * m)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (m) (d) (m))))))
      _ = ((n * (p * (d * (q * (d * (m * m)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (mulSwap (q) (d) ((d * (m * m))))))
      _ = ((n * (p * (d * (d * (q * (m * m)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (d) ((m * m))))))
      _ = ((n * (p * (d * (d * (m * (q * m)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (m) (m))))))
      _ = ((n * (p * (d * (d * (m * (m * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (Nat.mul_comm (q) (m)))))))
      _ = ((n * (d * (p * (d * (m * (m * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (mulSwap (p) (d) ((d * (m * (m * q))))))
      _ = ((n * (d * (d * (p * (m * (m * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (d) ((m * (m * q))))))
      _ = ((n * (d * (d * (m * (p * (m * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (m) ((m * q))))))
      _ = ((n * (d * (d * (m * (m * (p * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (p) (m) (q))))))
      _ = ((d * (n * (d * (m * (m * (p * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (mulSwap (n) (d) ((d * (m * (m * (p * q))))))
      _ = ((d * (d * (n * (m * (m * (p * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (d * z)) (mulSwap (n) (d) ((m * (m * (p * q))))))
      _ = ((d * (d * (m * (n * (m * (p * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (n) (m) ((m * (p * q))))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (1 * ((p * q) * ((m * d) * (m * d))))) := congrArg (fun z : Nat => (z + (1 * ((p * q) * ((m * d) * (m * d)))))) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (n) (m) ((p * q))))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + ((p * q) * ((m * d) * (m * d)))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (Nat.one_mul (((p * q) * ((m * d) * (m * d)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * ((m * d) * (m * d))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (repairMulAssoc (p) (q) (((m * d) * (m * d))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * (m * (d * (m * d)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (repairMulAssoc (m) (d) ((m * d)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * (m * (d * (d * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (m) (d))))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * (d * (m * (d * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (mulSwap (m) (d) ((d * m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (q * (d * (d * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (m) (d) (m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (d * (q * (d * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (mulSwap (q) (d) ((d * (m * m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (d * (d * (q * (m * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (d) ((m * m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (d * (d * (m * (q * m)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (q) (m) (m)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (p * (d * (d * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (Nat.mul_comm (q) (m))))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (p * (d * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (mulSwap (p) (d) ((d * (m * (m * q)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (d * (p * (m * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (d) ((m * (m * q)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (d * (m * (p * (m * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (mulSwap (p) (m) ((m * q)))))
      _ = ((d * (d * (m * (m * (n * (p * q)))))) + (d * (d * (m * (m * (p * q)))))) := congrArg (fun z : Nat => ((d * (d * (m * (m * (n * (p * q)))))) + z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (p) (m) (q)))))
  exact hl.trans hr.symm

theorem empiricalVarianceRegroup (v d n : Nat) :
    (v * (n * (d * d))) = (((d * d) * v) * n) := by
  have hl : (v * (n * (d * d))) = (d * (d * (n * v))) := by
    calc
      (v * (n * (d * d))) = (v * (d * (n * d))) := congrArg (fun z : Nat => (v * z)) (mulSwap (n) (d) (d))
      _ = (v * (d * (d * n))) := congrArg (fun z : Nat => (v * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (n) (d)))
      _ = (d * (v * (d * n))) := mulSwap (v) (d) ((d * n))
      _ = (d * (d * (v * n))) := congrArg (fun z : Nat => (d * z)) (mulSwap (v) (d) (n))
      _ = (d * (d * (n * v))) := congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (v) (n)))
  have hr : (((d * d) * v) * n) = (d * (d * (n * v))) := by
    calc
      (((d * d) * v) * n) = ((d * d) * (v * n)) := repairMulAssoc ((d * d)) (v) (n)
      _ = (d * (d * (v * n))) := repairMulAssoc (d) (d) ((v * n))
      _ = (d * (d * (n * v))) := congrArg (fun z : Nat => (d * z)) (congrArg (fun z : Nat => (d * z)) (Nat.mul_comm (v) (n)))
  exact hl.trans hr.symm

theorem empiricalVarianceCollect (n p q m : Nat) :
    (((n * (p * q)) * (m * m)) * n) = ((p * q) * ((m * m) * (n * n))) := by
  have hl : (((n * (p * q)) * (m * m)) * n) = (m * (m * (n * (n * (p * q))))) := by
    calc
      (((n * (p * q)) * (m * m)) * n) = ((n * (p * q)) * ((m * m) * n)) := repairMulAssoc ((n * (p * q))) ((m * m)) (n)
      _ = (n * ((p * q) * ((m * m) * n))) := repairMulAssoc (n) ((p * q)) (((m * m) * n))
      _ = (n * (p * (q * ((m * m) * n)))) := congrArg (fun z : Nat => (n * z)) (repairMulAssoc (p) (q) (((m * m) * n)))
      _ = (n * (p * (q * (m * (m * n))))) := congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (repairMulAssoc (m) (m) (n))))
      _ = (n * (p * (m * (q * (m * n))))) := congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (mulSwap (q) (m) ((m * n))))
      _ = (n * (p * (m * (m * (q * n))))) := congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (q) (m) (n))))
      _ = (n * (p * (m * (m * (n * q))))) := congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (m * z)) (Nat.mul_comm (q) (n)))))
      _ = (n * (m * (p * (m * (n * q))))) := congrArg (fun z : Nat => (n * z)) (mulSwap (p) (m) ((m * (n * q))))
      _ = (n * (m * (m * (p * (n * q))))) := congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (p) (m) ((n * q))))
      _ = (n * (m * (m * (n * (p * q))))) := congrArg (fun z : Nat => (n * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (p) (n) (q))))
      _ = (m * (n * (m * (n * (p * q))))) := mulSwap (n) (m) ((m * (n * (p * q))))
      _ = (m * (m * (n * (n * (p * q))))) := congrArg (fun z : Nat => (m * z)) (mulSwap (n) (m) ((n * (p * q))))
  have hr : ((p * q) * ((m * m) * (n * n))) = (m * (m * (n * (n * (p * q))))) := by
    calc
      ((p * q) * ((m * m) * (n * n))) = (p * (q * ((m * m) * (n * n)))) := repairMulAssoc (p) (q) (((m * m) * (n * n)))
      _ = (p * (q * (m * (m * (n * n))))) := congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (q * z)) (repairMulAssoc (m) (m) ((n * n))))
      _ = (p * (m * (q * (m * (n * n))))) := congrArg (fun z : Nat => (p * z)) (mulSwap (q) (m) ((m * (n * n))))
      _ = (p * (m * (m * (q * (n * n))))) := congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (q) (m) ((n * n))))
      _ = (p * (m * (m * (n * (q * n))))) := congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (q) (n) (n))))
      _ = (p * (m * (m * (n * (n * q))))) := congrArg (fun z : Nat => (p * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (n * z)) (Nat.mul_comm (q) (n)))))
      _ = (m * (p * (m * (n * (n * q))))) := mulSwap (p) (m) ((m * (n * (n * q))))
      _ = (m * (m * (p * (n * (n * q))))) := congrArg (fun z : Nat => (m * z)) (mulSwap (p) (m) ((n * (n * q))))
      _ = (m * (m * (n * (p * (n * q))))) := congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (m * z)) (mulSwap (p) (n) ((n * q))))
      _ = (m * (m * (n * (n * (p * q))))) := congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (m * z)) (congrArg (fun z : Nat => (n * z)) (mulSwap (p) (n) (q))))
  exact hl.trans hr.symm

theorem empiricalMeanCollect (n p m : Nat) :
    ((n * p) * m) = (p * (m * n)) := by
  have hl : ((n * p) * m) = (m * (n * p)) := by
    calc
      ((n * p) * m) = (n * (p * m)) := repairMulAssoc (n) (p) (m)
      _ = (n * (m * p)) := congrArg (fun z : Nat => (n * z)) (Nat.mul_comm (p) (m))
      _ = (m * (n * p)) := mulSwap (n) (m) (p)
  have hr : (p * (m * n)) = (m * (n * p)) := by
    calc
      (p * (m * n)) = (m * (p * n)) := mulSwap (p) (m) (n)
      _ = (m * (n * p)) := congrArg (fun z : Nat => (m * z)) (Nat.mul_comm (p) (n))
  exact hl.trans hr.symm

theorem fairVarianceCross (r n : Nat) :
    ((r * r) * (4 * n)) = (1 * (n * ((r + r) * (r + r)))) := by
  have hl : ((r * r) * (4 * n)) = ((n * (r * r)) + ((n * (r * r)) + ((n * (r * r)) + (n * (r * r))))) := by
    calc
      ((r * r) * (4 * n)) = (r * (r * (4 * n))) := repairMulAssoc (r) (r) ((4 * n))
      _ = (r * (r * (((1 + 1) * (1 + 1)) * n))) := congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (z * n)) ((rfl : (4 : Nat) = (1 + 1) * (1 + 1)))))
      _ = (r * (r * ((1 + 1) * ((1 + 1) * n)))) := congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (repairMulAssoc ((1 + 1)) ((1 + 1)) (n)))
      _ = (r * (r * ((1 * ((1 + 1) * n)) + (1 * ((1 + 1) * n))))) := congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (addMul (1) (1) (((1 + 1) * n))))
      _ = (r * ((r * (1 * ((1 + 1) * n))) + (r * (1 * ((1 + 1) * n))))) := congrArg (fun z : Nat => (r * z)) (repairMulAdd (r) ((1 * ((1 + 1) * n))) ((1 * ((1 + 1) * n))))
      _ = ((r * (r * (1 * ((1 + 1) * n)))) + (r * (r * (1 * ((1 + 1) * n))))) := repairMulAdd (r) ((r * (1 * ((1 + 1) * n)))) ((r * (1 * ((1 + 1) * n))))
      _ = ((r * (r * ((1 + 1) * n))) + (r * (r * (1 * ((1 + 1) * n))))) := congrArg (fun z : Nat => (z + (r * (r * (1 * ((1 + 1) * n)))))) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (Nat.one_mul (((1 + 1) * n)))))
      _ = ((r * (r * ((1 * n) + (1 * n)))) + (r * (r * (1 * ((1 + 1) * n))))) := congrArg (fun z : Nat => (z + (r * (r * (1 * ((1 + 1) * n)))))) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (addMul (1) (1) (n))))
      _ = ((r * ((r * (1 * n)) + (r * (1 * n)))) + (r * (r * (1 * ((1 + 1) * n))))) := congrArg (fun z : Nat => (z + (r * (r * (1 * ((1 + 1) * n)))))) (congrArg (fun z : Nat => (r * z)) (repairMulAdd (r) ((1 * n)) ((1 * n))))
      _ = (((r * (r * (1 * n))) + (r * (r * (1 * n)))) + (r * (r * (1 * ((1 + 1) * n))))) := congrArg (fun z : Nat => (z + (r * (r * (1 * ((1 + 1) * n)))))) (repairMulAdd (r) ((r * (1 * n))) ((r * (1 * n))))
      _ = ((r * (r * (1 * n))) + ((r * (r * (1 * n))) + (r * (r * (1 * ((1 + 1) * n)))))) := Nat.add_assoc ((r * (r * (1 * n)))) ((r * (r * (1 * n)))) ((r * (r * (1 * ((1 + 1) * n)))))
      _ = ((r * (r * n)) + ((r * (r * (1 * n))) + (r * (r * (1 * ((1 + 1) * n)))))) := congrArg (fun z : Nat => (z + ((r * (r * (1 * n))) + (r * (r * (1 * ((1 + 1) * n))))))) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (Nat.one_mul (n))))
      _ = ((r * (n * r)) + ((r * (r * (1 * n))) + (r * (r * (1 * ((1 + 1) * n)))))) := congrArg (fun z : Nat => (z + ((r * (r * (1 * n))) + (r * (r * (1 * ((1 + 1) * n))))))) (congrArg (fun z : Nat => (r * z)) (Nat.mul_comm (r) (n)))
      _ = ((n * (r * r)) + ((r * (r * (1 * n))) + (r * (r * (1 * ((1 + 1) * n)))))) := congrArg (fun z : Nat => (z + ((r * (r * (1 * n))) + (r * (r * (1 * ((1 + 1) * n))))))) (mulSwap (r) (n) (r))
      _ = ((n * (r * r)) + ((r * (r * n)) + (r * (r * (1 * ((1 + 1) * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (z + (r * (r * (1 * ((1 + 1) * n)))))) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (Nat.one_mul (n)))))
      _ = ((n * (r * r)) + ((r * (n * r)) + (r * (r * (1 * ((1 + 1) * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (z + (r * (r * (1 * ((1 + 1) * n)))))) (congrArg (fun z : Nat => (r * z)) (Nat.mul_comm (r) (n))))
      _ = ((n * (r * r)) + ((n * (r * r)) + (r * (r * (1 * ((1 + 1) * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (z + (r * (r * (1 * ((1 + 1) * n)))))) (mulSwap (r) (n) (r)))
      _ = ((n * (r * r)) + ((n * (r * r)) + (r * (r * ((1 + 1) * n))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (Nat.one_mul (((1 + 1) * n))))))
      _ = ((n * (r * r)) + ((n * (r * r)) + (r * (r * ((1 * n) + (1 * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (addMul (1) (1) (n)))))
      _ = ((n * (r * r)) + ((n * (r * r)) + (r * ((r * (1 * n)) + (r * (1 * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (r * z)) (repairMulAdd (r) ((1 * n)) ((1 * n)))))
      _ = ((n * (r * r)) + ((n * (r * r)) + ((r * (r * (1 * n))) + (r * (r * (1 * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (repairMulAdd (r) ((r * (1 * n))) ((r * (1 * n)))))
      _ = ((n * (r * r)) + ((n * (r * r)) + ((r * (r * n)) + (r * (r * (1 * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (z + (r * (r * (1 * n))))) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (Nat.one_mul (n))))))
      _ = ((n * (r * r)) + ((n * (r * r)) + ((r * (n * r)) + (r * (r * (1 * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (z + (r * (r * (1 * n))))) (congrArg (fun z : Nat => (r * z)) (Nat.mul_comm (r) (n)))))
      _ = ((n * (r * r)) + ((n * (r * r)) + ((n * (r * r)) + (r * (r * (1 * n)))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (z + (r * (r * (1 * n))))) (mulSwap (r) (n) (r))))
      _ = ((n * (r * r)) + ((n * (r * r)) + ((n * (r * r)) + (r * (r * n))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (r * z)) (congrArg (fun z : Nat => (r * z)) (Nat.one_mul (n))))))
      _ = ((n * (r * r)) + ((n * (r * r)) + ((n * (r * r)) + (r * (n * r))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (r * z)) (Nat.mul_comm (r) (n)))))
      _ = ((n * (r * r)) + ((n * (r * r)) + ((n * (r * r)) + (n * (r * r))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (mulSwap (r) (n) (r))))
  have hr : (1 * (n * ((r + r) * (r + r)))) = ((n * (r * r)) + ((n * (r * r)) + ((n * (r * r)) + (n * (r * r))))) := by
    calc
      (1 * (n * ((r + r) * (r + r)))) = (n * ((r + r) * (r + r))) := Nat.one_mul ((n * ((r + r) * (r + r))))
      _ = (n * ((r * (r + r)) + (r * (r + r)))) := congrArg (fun z : Nat => (n * z)) (addMul (r) (r) ((r + r)))
      _ = ((n * (r * (r + r))) + (n * (r * (r + r)))) := repairMulAdd (n) ((r * (r + r))) ((r * (r + r)))
      _ = ((n * ((r * r) + (r * r))) + (n * (r * (r + r)))) := congrArg (fun z : Nat => (z + (n * (r * (r + r))))) (congrArg (fun z : Nat => (n * z)) (repairMulAdd (r) (r) (r)))
      _ = (((n * (r * r)) + (n * (r * r))) + (n * (r * (r + r)))) := congrArg (fun z : Nat => (z + (n * (r * (r + r))))) (repairMulAdd (n) ((r * r)) ((r * r)))
      _ = ((n * (r * r)) + ((n * (r * r)) + (n * (r * (r + r))))) := Nat.add_assoc ((n * (r * r))) ((n * (r * r))) ((n * (r * (r + r))))
      _ = ((n * (r * r)) + ((n * (r * r)) + (n * ((r * r) + (r * r))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => (n * z)) (repairMulAdd (r) (r) (r))))
      _ = ((n * (r * r)) + ((n * (r * r)) + ((n * (r * r)) + (n * (r * r))))) := congrArg (fun z : Nat => ((n * (r * r)) + z)) (congrArg (fun z : Nat => ((n * (r * r)) + z)) (repairMulAdd (n) ((r * r)) ((r * r))))
  exact hl.trans hr.symm

theorem fairMeanCross (r : Nat) :
    (r * 2) = (1 * (r + r)) := by
  have hl : (r * 2) = (r + r) := by
    calc
      (r * 2) = (r * (1 + 1)) := congrArg (fun z : Nat => (r * z)) ((rfl : (2 : Nat) = 1 + 1))
      _ = ((r * 1) + (r * 1)) := repairMulAdd (r) (1) (1)
      _ = (r + (r * 1)) := congrArg (fun z : Nat => (z + (r * 1))) (Nat.mul_one (r))
      _ = (r + r) := congrArg (fun z : Nat => (r + z)) (Nat.mul_one (r))
  have hr : (1 * (r + r)) = (r + r) := by
    calc
      (1 * (r + r)) = (r + r) := Nat.one_mul ((r + r))

  exact hl.trans hr.symm

end FFBBP.SamplingArithmetic
