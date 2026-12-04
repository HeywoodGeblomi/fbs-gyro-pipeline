/-!
Layer-swap theorem, item level, Lean 4 core only (no Mathlib).

Items have any type `α`; `f : α → Nat` is the label (e.g. dominance layer).
A list is an arrangement (position order). One `Step` = one adjacent swap.
`inv f l` = number of position pairs i<j with f(l[i]) > f(l[j])  (strict; ties not counted).
`Nondec f r` = labels along r are non-decreasing (the target set of the README's reading (a)).

Main theorem `min_swaps_eq_inv`:
  * some non-decreasing arrangement is reachable in exactly `inv f l` swaps, and
  * every arrangement reachable in `k` swaps that is non-decreasing has `inv f l ≤ k`.
Reading (b) (front first) is the same theorem with the 0/1 key `fun x => if lab x = 1 then 0 else 1`.
-/

namespace LayerSwap
variable {α : Type}

def cntGt (f : α → Nat) (a : α) : List α → Nat
  | [] => 0
  | b :: l => (if f a > f b then 1 else 0) + cntGt f a l

def inv (f : α → Nat) : List α → Nat
  | [] => 0
  | a :: l => cntGt f a l + inv f l

inductive Step : List α → List α → Prop
  | here (a b : α) (l : List α) : Step (a :: b :: l) (b :: a :: l)
  | cons (x : α) {l l' : List α} : Step l l' → Step (x :: l) (x :: l')

def Nondec (f : α → Nat) : List α → Prop
  | [] => True
  | [_] => True
  | a :: b :: l => f a ≤ f b ∧ Nondec f (b :: l)

inductive Reach : Nat → List α → List α → Prop
  | refl (l : List α) : Reach 0 l l
  | step {k : Nat} {l m r : List α} : Step l m → Reach k m r → Reach (k + 1) l r

theorem cntGt_step (f : α → Nat) (x : α) {l l' : List α} (h : Step l l') :
    cntGt f x l = cntGt f x l' := by
  induction h with
  | here a b l => simp only [cntGt]; omega
  | cons y _ ih => simp only [cntGt]; omega

/-- An adjacent swap lowers `inv` by at most one. -/
theorem inv_step (f : α → Nat) {l l' : List α} (h : Step l l') : inv f l ≤ inv f l' + 1 := by
  induction h with
  | here a b l =>
    simp only [inv, cntGt]
    by_cases h1 : f a > f b <;> by_cases h2 : f b > f a <;> simp [h1, h2] <;> omega
  | cons x hs ih =>
    simp only [inv]; rw [cntGt_step f x hs]; omega

theorem cntGt_zero (f : α → Nat) (a : α) :
    ∀ l : List α, Nondec f (a :: l) → cntGt f a l = 0
  | [], _ => rfl
  | b :: l, h => by
    have hab : f a ≤ f b := h.1
    have hb : Nondec f (b :: l) := h.2
    have hal : Nondec f (a :: l) := by
      cases l with
      | nil => trivial
      | cons c l => exact ⟨Nat.le_trans hab hb.1, hb.2⟩
    have ih := cntGt_zero f a l hal
    simp only [cntGt, ih]
    have : ¬ f a > f b := by omega
    simp [this]

theorem inv_zero_of_nondec (f : α → Nat) : ∀ l : List α, Nondec f l → inv f l = 0
  | [], _ => rfl
  | a :: l, h => by
    have ht : Nondec f l := by
      cases l with
      | nil => trivial
      | cons b l => exact h.2
    simp only [inv, cntGt_zero f a l h, inv_zero_of_nondec f l ht]

/-- Either the list is already in target order, or some adjacent strict descent exists,
and swapping it lowers `inv` by exactly one. -/
theorem descent (f : α → Nat) :
    ∀ l : List α, Nondec f l ∨ ∃ l', Step l l' ∧ inv f l = inv f l' + 1
  | [] => Or.inl trivial
  | [_] => Or.inl trivial
  | a :: b :: rest => by
    by_cases hab : f a > f b
    · refine Or.inr ⟨b :: a :: rest, Step.here a b rest, ?_⟩
      simp only [inv, cntGt]
      have : ¬ f b > f a := by omega
      simp [hab, this]; omega
    · rcases descent f (b :: rest) with hn | ⟨l', hs, he⟩
      · exact Or.inl ⟨by omega, hn⟩
      · refine Or.inr ⟨a :: l', Step.cons a hs, ?_⟩
        show cntGt f a (b :: rest) + inv f (b :: rest) = cntGt f a l' + inv f l' + 1
        rw [cntGt_step f a hs]; omega

theorem upper (f : α → Nat) : ∀ (n : Nat) (l : List α), inv f l = n →
    ∃ r, Nondec f r ∧ Reach n l r
  | n, l, hn => by
    rcases descent f l with hnd | ⟨l', hs, he⟩
    · have h0 := inv_zero_of_nondec f l hnd
      subst hn; rw [h0]; exact ⟨l, hnd, Reach.refl l⟩
    · cases n with
      | zero => omega
      | succ m =>
        have : inv f l' = m := by omega
        obtain ⟨r, hr, hreach⟩ := upper f m l' this
        exact ⟨r, hr, Reach.step hs hreach⟩

theorem lower (f : α → Nat) {k : Nat} {l r : List α} (h : Reach k l r) (hr : Nondec f r) :
    inv f l ≤ k := by
  induction h with
  | refl l => rw [inv_zero_of_nondec f l hr]; exact Nat.le_refl 0
  | step hs _ ih => have := inv_step f hs; have := ih hr; omega

/-- Minimum adjacent swaps to reach the target set = strict out-of-order pair count. -/
theorem min_swaps_eq_inv (f : α → Nat) (l : List α) :
    (∃ r, Nondec f r ∧ Reach (inv f l) l r) ∧
    (∀ k r, Reach k l r → Nondec f r → inv f l ≤ k) :=
  ⟨upper f (inv f l) l rfl, fun _ _ h hr => lower f h hr⟩

end LayerSwap

#print axioms LayerSwap.min_swaps_eq_inv
