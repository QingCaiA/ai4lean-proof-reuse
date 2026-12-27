import ComponentLoss
open ComponentLoss

/- A restricted test suite need not include all file subsets.
   Results are valid for all demands, including empty demands. -/
namespace Separation
universe u v
variable {A : Type u} {B : Type v}
def missOnly (b : B) (x : B) := x ≠ b

theorem omitted_iff (f : A → B) (P : A → Prop) (b : B) :
    covers f P (missOnly b) ↔ ¬imageOf f P b := by
  constructor
  · intro h hb
    exact h _ hb rfl
  · intro h y hy e
    change y = b at e
    exact h (e ▸ hy)

theorem same_files (f : A → B) (P T : A → Prop) :
    imageOf f P = imageOf f T ↔
    ∀ b, covers f P (missOnly b) ↔ covers f T (missOnly b) := by
  constructor
  · intro eq b
    rw [omitted_iff, omitted_iff, eq]
  · intro h
    funext b
    apply propext
    classical
    have hb := h b
    rw [omitted_iff, omitted_iff] at hb
    constructor
    · intro a
      exact Classical.byContradiction (fun nb => hb.mpr nb a)
    · intro a
      exact Classical.byContradiction (fun nb => hb.mp nb a)

def separatesNested (S : (B → Prop) → Prop) :=
  ∀ P T : B → Prop, (∀ b, P b → T b) →
    (∀ C, S C → ((∀ x, P x → C x) ↔ ∀ x, T x → C x)) → P = T

theorem least_suite (S : (B → Prop) → Prop) :
    separatesNested S ↔ ∀ b : B, S (missOnly b) := by
  classical
  constructor
  · intro h b
    apply Classical.byContradiction
    intro miss
    have eq : missOnly b = (fun _ => True) := by
      apply h (missOnly b) (fun _ => True) (fun _ _ => True.intro)
      intro C held
      constructor
      · intro subset
        by_cases cb : C b
        · intro z _
          by_cases e : z = b
          · exact e.symm ▸ cb
          · exact subset z e
        · have he : C = missOnly b := by
            funext z
            apply propext
            constructor
            · intro hC e
              change z = b at e
              exact cb (e ▸ hC)
            · exact subset z
          exact False.elim (miss (he ▸ held))
      · intro top x _
        exact top x True.intro
    have impossible : missOnly b b := by rw [eq]; trivial
    exact impossible rfl
  · intro all P T _sub agree
    funext b
    apply propext
    have atb := agree _ (all b)
    constructor
    · intro pb
      apply Classical.byContradiction
      intro tb
      have noT : ∀ x, T x → missOnly b x := by
        intro x tx e
        change x = b at e
        exact tb (e ▸ tx)
      exact atb.mpr noT b pb rfl
    · intro tb
      apply Classical.byContradiction
      intro pb
      have noP : ∀ x, P x → missOnly b x := by
        intro x px e
        change x = b at e
        exact pb (e ▸ px)
      exact atb.mp noP b tb rfl

#print axioms omitted_iff
#print axioms same_files
#print axioms least_suite
end Separation
