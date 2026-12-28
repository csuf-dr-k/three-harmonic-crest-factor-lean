# Exact Crest-Factor Minimization for Three Equal-Amplitude Harmonics in Lean

| Quantity | Exact value | Decimal approximation |
| --- | --- | ---: |
| Minimum absolute peak | $K_3 = m_\star/\sqrt{6}$ | 0.808252422661 |
| Minimum crest factor (peak / RMS) | $2m_\star/\sqrt{6}$ | 1.616504845322 |

Case A uses the first three consecutive sine harmonics starting at the fundamental,
with equal amplitudes and no DC term.

The absolute peak is the maximum magnitude over one period. The minimum ranges over all phases of the first three sine harmonics, each with amplitude $1/\sqrt{6}$. Their sum has RMS $1/2$ for every phase triple.

The algebraic number $m_\star$ is the last coordinate of the unique real tuple $(c_2,s_2,c_3,s_3,z_1,z_2,z_3,m)$ in the open box below satisfying the following contact equations. Put $w(z)=(1+iz)/(1-iz)$ and $G(z)=\operatorname{Im}(w+(c_2+i s_2)w^2+(c_3+i s_3)w^3)$, where $w=w(z)$. Both phase pairs satisfy $c_j^2+s_j^2=1$. At the three points, $G'(z_1)=G'(z_2)=G'(z_3)=0$ and $(G(z_1),G(z_2),G(z_3))=(m,-m,-m)$.

| Open box | $c_2$ | $s_2$ | $c_3$ | $s_3$ | $z_1$ | $z_2$ | $z_3$ | $m$ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lower | 0.2781 | −0.9607 | 0.5445 | 0.8385 | 1.565 | −11.64 | −0.383 | 1.9797 |
| Upper | 0.2783 | −0.9604 | 0.5448 | 0.8389 | 1.566 | −11.63 | −0.381 | 1.9800 |

All endpoints are exact rationals. [Defining polynomials and isolating box in Lean](Research/Claim/Main.lean#L193-L216).

Proof first verified in Lean at `2026-12-19T20:56:36+00:00` (UTC). The original proof snapshot is tagged `proof-v1` at commit `309a6c3f4e8d249c67a33b6ff02220ab4966abb9`.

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

On Linux, install Git, Bash, Python 3.11 or later, and [Elan](https://lean-lang.org/install/manual/).
Clone this repository, check out the commit you want to verify, and run `bash verify.sh` from the repository root.
The verifier fetches the pinned dependencies and the official Mathlib cache,
recreates any generated certificates, builds the required libraries, and compares
the elaborated statements and transitive axioms with the recorded results.
Lake builds the `MathResearch` library as part of verification.
The main declaration is in `Research/Claim/Main.lean`.
The dependency report, axiom audit, and `verification-receipt.json` are written under `verification-run/`.

Allow at least 15 GiB for Lean, Mathlib and a fresh package checkout. The first run
requires an internet connection for the pinned downloads.

The checked Lean source contains the two rational certificates. Optional regeneration
uses Python 3 and SymPy 1.13.3. From the repository root, the following commands
emit the certificate code for comparison with the blocks in the checked source.

```bash
python3 Research/Claim/generators/contraction_certificate.py --emit
python3 Research/Claim/generators/phase_cover_certificate.py --emit
```

## Citation and license

Use `CITATION.cff` for attribution. See `LICENSE` for reuse terms.

The source credits lemmas adapted from the [two-harmonic Lean proof](https://github.com/csuf-dr-k/two-harmonic-crest-factor-lean/blob/c08c67e5033821650e32a1687db20511fa218a65/Research/Claim/Main.lean) by Keaton Coletti and Pawel Kalczynski (Apache-2.0).

## Prior numerical results

Ojarand, Min, and Annus reported a numerical crest-factor estimate for three equal-amplitude consecutive harmonics in Table 2. This repository gives the exact global minimum and a Lean-verified description of every minimizing phase vector. [Ojarand, Min, and Annus (2014), Table 2](https://doi.org/10.1088/0967-3334/35/6/1019).

## References

- Periodic signals with minimal power fluctuations. https://doi.org/10.1121/1.401678
- Crest factor optimization of the multisine waveform for bioimpedance spectroscopy. https://doi.org/10.1088/0967-3334/35/6/1019
- Crest-factor minimization using nonlinear Chebyshev approximation methods. https://doi.org/10.1109/19.119778
- Improved crest factor minimization of multisine excitation signals using nonlinear optimization. https://doi.org/10.1016/j.automatica.2022.110654
