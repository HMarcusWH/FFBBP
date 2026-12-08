import FFBBP
import Lean

/- Review-only diagnostic. Enumerate the imported project-owned kernel
   constants, not just public source names. No proof or policy change. -/
open Lean Elab Command

set_option maxHeartbeats 0 in
set_option maxRecDepth 8192 in
run_cmd do
  let env := (← getEnv).setExporting false
  let modules := env.allImportedModuleNames
  let isProject := fun (m : Name) =>
    m.toString == "FFBBP" || m.toString.startsWith "FFBBP."
  let names : Array Name := env.constants.fold (fun acc n _ =>
    match env.getModuleIdxFor? n with
    | some i =>
      match modules[i.toNat]? with
      | some m => if isProject m then acc.push n else acc
      | none => acc
    | none => acc) #[]
  for m in modules do
    if isProject m then
      IO.println ("FFBBP_ENV_MODULE " ++ (toJson m.toString).compress)
  for n in names.qsort Name.lt do
    let some i := env.getModuleIdxFor? n | throwError "Missing owner for {n}"
    let some m := modules[i.toNat]? | throwError "Missing module for {n}"
    let some ci := env.toKernelEnv.find? n | throwError "Missing kernel constant {n}"
    let kind := match ci with
      | .thmInfo _ => "theorem"
      | .defnInfo _ => "definition"
      | .opaqueInfo _ => "opaque"
      | .axiomInfo _ => "axiom"
      | .inductInfo _ => "inductive"
      | .ctorInfo _ => "constructor"
      | .recInfo _ => "recursor"
      | .quotInfo _ => "quotient"
    let axs ← collectAxioms n
    let row := Json.mkObj [
      ("module", toJson m.toString),
      ("name", toJson n.toString),
      ("user_name", toJson (privateToUserName n).toString),
      ("private", toJson (isPrivateName n)),
      ("kind", toJson kind),
      ("unsafe", toJson ci.isUnsafe),
      ("axioms", toJson (axs.map Name.toString))]
    IO.println ("FFBBP_ENV_ROW " ++ row.compress)
  IO.println ("FFBBP_ENV_COMPLETE " ++ toString names.size)
