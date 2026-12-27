import Std

/- A structural check for comparing two demands under the same observation
   map.  P is the narrower component demand; G is the wider demand.
   No finiteness, surjectivity or injectivity hypothesis is used.
   A query is an arbitrary predicate on the observed labels. -/

namespace ComponentLoss

universe u v w
variable {A : Type u} {B : Type v} {D : Type w}

/-- The file (or other observed label) set of a source demand. -/
def imageOf (f : A → B) (P : A → Prop) (y : B) : Prop :=
  ∃ x, P x ∧ f x = y

/-- A query supplies every label in the demand. -/
def covers (f : A → B) (P : A → Prop) (C : B → Prop) : Prop :=
  ∀ y, imageOf f P y → C y

/-- Success on the narrower demand and failure on the wider one. -/
def loss (f : A → B) (P G : A → Prop) (C : B → Prop) : Prop :=
  covers f P C ∧ ¬ covers f G C

variable {f : A → B} {P G : A → Prop}

/-- A removed source can be invisible at file resolution exactly when
    some retained source already represents its file. -/
theorem image_eq_iff_represented (f : A → B) (sub : ∀ x, P x → G x) :
    imageOf f P = imageOf f G ↔
      ∀ b, G b → ¬ P b → ∃ p, P p ∧ f p = f b := by
  constructor
  · intro h b gb _
    have mem : imageOf f G (f b) := ⟨b, gb, rfl⟩
    rw [← h] at mem
    exact mem
  · intro h
    funext y
    apply propext
    constructor
    · rintro ⟨x, px, eq⟩
      exact ⟨x, sub x px, eq⟩
    · rintro ⟨b, gb, rfl⟩
      by_cases pb : P b
      · exact ⟨b, pb, rfl⟩
      · exact h b gb pb

/-- Equality is equivalent to agreement for *all* subsets of the file
    universe.  An arbitrary restricted pool need not contain these tests. -/
theorem image_eq_iff_all_queries (f : A → B) (P G : A → Prop) :
    imageOf f P = imageOf f G ↔
      ∀ C : B → Prop, covers f P C ↔ covers f G C := by
  constructor
  · intro eq C
    unfold covers
    rw [eq]
  · intro q
    have pg : covers f P (imageOf f G) :=
      (q (imageOf f G)).mpr (fun _ hy => hy)
    have gp : covers f G (imageOf f P) :=
      (q (imageOf f P)).mp (fun _ hy => hy)
    exact funext (fun y => propext ⟨pg y, gp y⟩)

theorem all_queries_iff_represented (f : A → B) (sub : ∀ x, P x → G x) :
    (∀ C : B → Prop, covers f P C ↔ covers f G C) ↔
      ∀ b, G b → ¬ P b → ∃ p, P p ∧ f p = f b :=
  (image_eq_iff_all_queries f P G).symm.trans (image_eq_iff_represented f sub)

/-- Widening a demand can never create a success under a fixed query. -/
theorem covers_mono (sub : ∀ x, P x → G x) (C : B → Prop) :
    covers f G C → covers f P C := by
  rintro h y ⟨x, px, eq⟩
  exact h y ⟨x, sub x px, eq⟩

/-- Exact loss at a specified query: it covers P but omits a file named
    by some source in G outside P.  In fact this identity also holds for
    demands that are not nested. -/
theorem loss_iff_extra_uncovered (f : A → B) (P G : A → Prop) (C : B → Prop) :
    loss f P G C ↔
      covers f P C ∧ ∃ b, G b ∧ ¬ P b ∧ ¬ C (f b) := by
  constructor
  · rintro ⟨ok, bad⟩
    refine ⟨ok, ?_⟩
    apply Classical.byContradiction
    intro no
    apply bad
    rintro y ⟨b, gb, rfl⟩
    exact Classical.byContradiction (fun miss =>
      no ⟨b, gb, fun pb => miss (ok (f b) ⟨b, pb, rfl⟩), miss⟩)
  · rintro ⟨ok, b, gb, _, miss⟩
    exact ⟨ok, fun h => miss (h (f b) ⟨b, gb, rfl⟩)⟩

/-- Passing from one label resolution to a coarser one cannot separate
    images that already agree. -/
theorem image_comp (f : A → B) (g : B → D) (P : A → Prop) :
    imageOf (g ∘ f) P = imageOf g (imageOf f P) := by
  funext z
  apply propext
  constructor
  · rintro ⟨x, px, eq⟩
    exact ⟨f x, ⟨x, px, rfl⟩, eq⟩
  · rintro ⟨y, ⟨x, px, rfl⟩, eq⟩
    exact ⟨x, px, eq⟩

theorem image_eq_coarsen (g : B → D) (h : imageOf f P = imageOf f G) :
    imageOf (g ∘ f) P = imageOf (g ∘ f) G := by
  rw [image_comp, image_comp, h]

/-- Coarse tests are precisely the corresponding pullback tests on fine labels. -/
theorem covers_comp (f : A → B) (g : B → D) (P : A → Prop) (C : D → Prop) :
    covers (g ∘ f) P C ↔ covers f P (C ∘ g) := by
  constructor
  · rintro h y ⟨x, px, rfl⟩
    exact h (g (f x)) ⟨x, px, rfl⟩
  · rintro h z ⟨x, px, rfl⟩
    exact h (f x) ⟨x, px, rfl⟩

theorem loss_comp (f : A → B) (g : B → D) (P G : A → Prop) (C : D → Prop) :
    loss (g ∘ f) P G C ↔ loss f P G (C ∘ g) := by
  unfold loss
  rw [covers_comp, covers_comp]

#print axioms image_eq_iff_represented
#print axioms image_eq_iff_all_queries
#print axioms all_queries_iff_represented
#print axioms covers_mono
#print axioms loss_iff_extra_uncovered
#print axioms image_comp
#print axioms image_eq_coarsen
#print axioms covers_comp
#print axioms loss_comp

end ComponentLoss
