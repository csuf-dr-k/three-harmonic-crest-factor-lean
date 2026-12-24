/-
Copyright (c) 2026 Keaton Coletti and Pawel Kalczynski. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Keaton Coletti, Pawel Kalczynski
-/
module

public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
public import Mathlib.Tactic.Linarith
public import Mathlib.Tactic.Ring

/-! The three-harmonic waveform and its half-period envelope. -/

set_option autoImplicit false

@[expose] public section

namespace CFM.Three

/-- The original Case A waveform with time measured in periods. -/
noncomputable def unitWave (a b c t : ℝ) : ℝ :=
  (Real.sin (2 * Real.pi * t + a) + Real.sin (4 * Real.pi * t + b) +
    Real.sin (6 * Real.pi * t + c)) / Real.sqrt 6

/-- Gauge-fixed, unscaled waveform in angular time. -/
noncomputable def wave (a b x : ℝ) : ℝ :=
  Real.sin x + Real.sin (2 * x + a) + Real.sin (3 * x + b)

/-- The epigraph of the original period peak, with phases unconstrained. -/
def HasPeakAtMost (a b c s : ℝ) : Prop :=
  ∀ t ∈ Set.Icc (0 : ℝ) 1, |unitWave a b c t| ≤ s

/-- Shorter notation for the odd-even reduction used in the proof search. -/
noncomputable def envelope (a b x : ℝ) : ℝ :=
  |Real.sin x + Real.sin (3 * x + b)| + |Real.sin (2 * x + a)|

-- This proof is adapted from the Apache-2.0 CFM.Two.paired_abs [https://github.com/csuf-dr-k/two-harmonic-crest-factor-lean/blob/c08c67e5033821650e32a1687db20511fa218a65/Research/Claim/Main.lean] proof
-- of Keaton Coletti and Pawel Kalczynski.
private theorem paired_abs (u v : ℝ) : max |u + v| |-u + v| = |u| + |v| := by
  apply le_antisymm
  · exact max_le (abs_add_le _ _) (by simpa only [abs_neg] using abs_add_le (-u) v)
  · by_cases hu : 0 ≤ u <;> by_cases hv : 0 ≤ v
    · calc
        |u| + |v| = |u + v| := by
          rw [abs_of_nonneg hu, abs_of_nonneg hv, abs_of_nonneg (add_nonneg hu hv)]
        _ ≤ _ := le_max_left _ _
    · calc
        |u| + |v| = |-u + v| := by
          rw [abs_of_nonneg hu, abs_of_nonpos (le_of_not_ge hv),
            abs_of_nonpos (show -u + v ≤ 0 by linarith)]
          ring
        _ ≤ _ := le_max_right _ _
    · calc
        |u| + |v| = |-u + v| := by
          rw [abs_of_nonpos (le_of_not_ge hu), abs_of_nonneg hv,
            abs_of_nonneg (show 0 ≤ -u + v by linarith)]
        _ ≤ _ := le_max_right _ _
    · calc
        |u| + |v| = |u + v| := by
          rw [abs_of_nonpos (le_of_not_ge hu), abs_of_nonpos (le_of_not_ge hv),
            abs_of_nonpos (show u + v ≤ 0 by linarith)]
          ring
        _ ≤ _ := le_max_left _ _

theorem paired_wave (a b x : ℝ) :
    max |wave a b x| |wave a b (x + Real.pi)| = envelope a b x := by
  let u := Real.sin x + Real.sin (3 * x + b)
  let v := Real.sin (2 * x + a)
  have hfirst : wave a b x = u + v := by
    unfold wave
    dsimp [u, v]
    ring
  have hsecond : wave a b (x + Real.pi) = -u + v := by
    unfold wave
    rw [show 2 * (x + Real.pi) + a = (2 * x + a) + 2 * Real.pi by ring,
      show 3 * (x + Real.pi) + b = ((3 * x + b) + 2 * Real.pi) + Real.pi by ring,
      Real.sin_add_pi, Real.sin_add_two_pi, Real.sin_add_pi, Real.sin_add_two_pi]
    dsimp [u, v]
    ring
  change max |wave a b x| |wave a b (x + Real.pi)| = |u| + |v|
  rw [hfirst, hsecond, paired_abs]

theorem wave_upper_iff (a b m : ℝ) :
    (∀ x : ℝ, |wave a b x| ≤ m) ↔ ∀ x : ℝ, envelope a b x ≤ m := by
  constructor
  · intro h x
    rw [← paired_wave]
    exact max_le (h x) (h (x + Real.pi))
  · intro h x
    have hx := h x
    rw [← paired_wave] at hx
    exact (le_max_left _ _).trans hx

end CFM.Three

#print axioms CFM.Three.paired_wave
#print axioms CFM.Three.wave_upper_iff
