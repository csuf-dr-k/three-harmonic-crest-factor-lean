# Exact Crest-Factor Minimization for Three Equal-Amplitude Harmonics in Lean

A Lean research project to determine the exact minimum crest factor and characterize the minimizing phases of a real signal formed from its first three equal-amplitude harmonics.

**Result:** proved. First final verification (UTC) `2026-12-19T20:56:36+00:00`.

## Lean result

```lean
CFM.Three.caseA : ∃ q,
  CFM.Three.Contact.InBox q ∧
    CFM.Three.Contact.equations q = 0 ∧
      (∀ (r : CFM.Three.Contact.Vec), CFM.Three.Contact.InBox r ∧ CFM.Three.Contact.equations r = 0 → r = q) ∧
        CFM.Three.Feasible (q 0) (q 1) (q 2) (q 3) (q 7) ∧
          (∃ a b c, CFM.Three.peak a b c = q 7 / √6) ∧
            ∀ (a b c : ℝ),
              (∃ t ∈ Set.Icc 0 1, |CFM.Three.unitWave a b c t| = CFM.Three.peak a b c) ∧
                q 7 / √6 ≤ CFM.Three.peak a b c ∧
                  (CFM.Three.peak a b c = q 7 / √6 ↔
                      CFM.Three.PhaseOrbit q (Real.cos (b - 2 * a)) (Real.sin (b - 2 * a)) (Real.cos (c - 3 * a))
                        (Real.sin (c - 3 * a))) ∧
                    CFM.Three.rms a b c = 1 / 2 ∧ CFM.Three.crestFactor a b c = 2 * CFM.Three.peak a b c
```

Transitive axioms: Classical.choice, Quot.sound, propext.

The exact source and dependency pins are listed in `SHA256SUMS` and `lake-manifest.json`.

## Reproduce

On Linux, install Git, Bash, Python 3 and [Elan](https://lean-lang.org/install/manual/).
Use a fresh clone of this repository at the publication commit. Run `bash verify.sh`.
The verifier fetches the pinned dependencies and the official Mathlib cache,
recreates any generated certificates, builds the required libraries, and compares
the elaborated statements and transitive axioms with the recorded results.
It writes the dependency, audit and clean-room reports under `verification-run/`.

Allow at least 15 GiB for Lean, Mathlib and a fresh package checkout. The first run
requires an internet connection for the pinned downloads.

Build the MathResearch library and check CFM.Three.caseA in Research/Claim/Main.lean using the pinned Lean and Mathlib. The checked source embeds both rational certificates. Regeneration is optional and uses only constants in the accompanying scripts. Run isolation_pilot.py --emit with Python 3 and SymPy 1.13.3 and phase_cover_pilot.py --emit with Python 3. Lean checks all algebraic identities, bounds and phase-cover witnesses.

## Citation and license

Use `CITATION.cff` for attribution. See `LICENSE` for reuse terms.

## References

- Periodic signals with minimal power fluctuations. https://doi.org/10.1121/1.401678
- Crest factor optimization of the multisine waveform for bioimpedance spectroscopy. https://doi.org/10.1088/0967-3334/35/6/1019
- Crest-factor minimization using nonlinear Chebyshev approximation methods. https://doi.org/10.1109/19.119778
- Improved crest factor minimization of multisine excitation signals using nonlinear optimization. https://doi.org/10.1016/j.automatica.2022.110654
