# Exact Crest-Factor Minimization for Three Equal-Amplitude Harmonics in Lean

| Quantity | Exact value | Decimal approximation |
| --- | --- | ---: |
| Minimum absolute peak (Case A) | $K_3 = m_\star/\sqrt{6}$ | 0.808252422661 |
| Minimum crest factor (peak / RMS) | $2m_\star/\sqrt{6}$ | 1.616504845322 |

The absolute peak is the maximum magnitude over one period. The minimum ranges over all phases of the first three sine harmonics, each with amplitude $1/\sqrt{6}$. Their sum has RMS $1/2$ for every phase triple.

The algebraic number $m_\star$ is the last coordinate of the unique real tuple $(c_2,s_2,c_3,s_3,z_1,z_2,z_3,m)$ in the open box below satisfying the following contact equations. Put $w(z)=(1+iz)/(1-iz)$ and $G(z)=\operatorname{Im}(w+(c_2+i s_2)w^2+(c_3+i s_3)w^3)$, where $w=w(z)$. Both phase pairs satisfy $c_j^2+s_j^2=1$. At the three points, $G'(z_1)=G'(z_2)=G'(z_3)=0$ and $(G(z_1),G(z_2),G(z_3))=(m,-m,-m)$.

| Open box | $c_2$ | $s_2$ | $c_3$ | $s_3$ | $z_1$ | $z_2$ | $z_3$ | $m$ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lower | 0.2781 | −0.9607 | 0.5445 | 0.8385 | 1.565 | −11.64 | −0.383 | 1.9797 |
| Upper | 0.2783 | −0.9604 | 0.5448 | 0.8389 | 1.566 | −11.63 | −0.381 | 1.9800 |

All endpoints are exact rationals. [Defining polynomials and isolating box in Lean](Research/Claim/Main.lean#L193-L216).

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
