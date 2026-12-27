import Lean

/- Recheck the four modules as a single collection against Std alone.
   The graph exporter uses the same constants we send to the kernel.
   No project objects are imported into the base environment. -/
open Lean

def renderNames (names : Array Name) : Json :=
  toJson <| (names.map Name.toString).qsort (· < ·)

def checkClients (decls : Std.HashMap Name ConstantInfo) : IO Unit := do
  for client in ["direct", "chain"] do
    let some p := decls[("Packed." ++ client).toName]? | throw <| IO.userError "missing packed client"
    let some s := decls[("Split." ++ client).toName]? | throw <| IO.userError "missing split client"
    unless p.type == s.type do throw <| IO.userError s!"changed statement: {client}"

def main : IO Unit := do
  initSearchPath (← findSysroot)
  let base ← importModules #[{module := `Std}] {} 0
  let mut decls : Std.HashMap Name ConstantInfo := {}
  let mut owners : Std.HashMap Name Name := {}
  for m in [`ComponentLoss, `Separation, `Facts, `Example] do
    let (md, _) ← readModuleData (← findOLean m)
    for c in md.constants do
      let n := c.name
      if base.contains n || decls.contains n then throw <| IO.userError s!"overlap: {n}"
      if c.isUnsafe || c.isPartial then throw <| IO.userError s!"unsafe or partial: {n}"
      match c with
      | .axiomInfo _ => throw <| IO.userError s!"added axiom: {n}"
      | .thmInfo _ | .defnInfo _ => pure ()
      | _ => throw <| IO.userError s!"unexpected declaration: {n}"
      decls := decls.insert n c
      owners := owners.insert n m
  checkClients decls
  let checked ← Environment.replay decls base
  let mut rows : Array Json := #[]
  for (n, c) in decls do
    unless checked.contains n do throw <| IO.userError s!"kernel skipped {n}"
    let (_, state) := ((CollectAxioms.collect n).run checked).run {}
    for ax in state.axioms do
      unless [`propext, `Classical.choice, `Quot.sound].contains ax do
        throw <| IO.userError s!"unexpected axiom: {ax} in {n}"
    let some v := c.value? | throw <| IO.userError s!"missing body: {n}"
    let kind := match c with | .thmInfo _ => "theorem" | _ => "def"
    rows := rows.push <| Json.mkObj [
      ("name", toJson n.toString), ("module", toJson owners[n]!.toString),
      ("kind", toJson kind), ("axioms", renderNames state.axioms),
      ("values", renderNames <| v.getUsedConstants.filter decls.contains),
      ("types", renderNames <| c.type.getUsedConstants.filter decls.contains)]
  IO.println (toJson rows).compress
