# sliceseal-research

Verifying restricted data flows in selectively disclosed multi-agent traces.

When several LLM agents hand work to each other, whether a security violation happened depends on relationships
between records: was the report that left the organisation derived from the restricted document, and was that
delivery approved. Ordinary privacy redaction keeps the sentences and destroys those relationships, so a violation
can look clean; signatures on selected records cannot show that nothing was left out, so a clean history can be
accused once a grant is hidden. SliceSeal is an export method for one audit question at a time: the harness signs one
pseudonymised projection of the incident with complete per-version lists, the exporter selects the slice the
question needs, and a short verifier returns violation (with a verified offending path), clean (with coverage of
every reachable version) or incomplete. FlipPair is the benchmark of twin traces that are identical in every byte a
checker receives and opposite in verdict.

## Layout

- `src/` code: configuration, event schema and canonical digests, the pilot policy and the independent full-history
  oracle, fixtures, the finite specification check, statistics, the FlipPair simulator, disclosure probes, the signed
  incident projection, exporter, verifier, tamper suite, baselines, linkage attacker, evaluation loops, local model
  serving and the language-model studies, figures
- `tests/` CPU tests
- `notebooks/` numbered notebooks; each ends with the standard commit cell
- `reports/` outputs of the notebooks
- `figures/` figures of the paper (600 dpi)
- `docs/` plan v2 and amendments
- `tools/commit_cell.py` the single commit step

## Notebooks

| Notebook | What it does | Hardware |
|---|---|---|
| 00 | Setup, plan v2 and amendment 0, configuration, event schema, pilot policy and oracle, fixtures F01 to F14, finite specification check, statistics; gate G0 | CPU, no model calls |
| 01 | FlipPair simulator (six twin families, noise, unconditioned workflows, cross-incident groups, scaling traces) and disclosure probes; the development set of 120 pairs with acceptance on the full placeholder view | CPU, no model calls |
| 02 | Signed incident projection, exporter, verifier and tamper suite; E0 on the fixtures and the development set, fuzzing, the finite model through the real verifier, worked examples; amendment 1 | CPU, no model calls |
| 03 | Baselines B1 to B8 and ablations A1, A2, A4, linkage attacker and evaluation loops; every method on the development set; collapse check | CPU, no model calls |
| 04 | Development tamper, linkage and unconditioned runs; gate G1; choice of the clean certificate; primary outcome and margin; freeze (amendment 2) and the main set | CPU, no model calls |
| 05 | Main results: E1 decisions, witnesses, disclosure and cost on 1,200 pairs; the unconditioned cohort; E2 tampering; E3 linkage on 500 incident groups | CPU, no model calls |
| 06 | E4 ablations, E5 scaling and gate G2 (amendment 3) | CPU, no model calls |
| 07 | Language-model studies with Qwen2.5-7B-Instruct served locally: E6 ledgers (B6) and the LLM auditor over seven renderings; E7 instrumented workflow | GPU (any card), resumable, 3,660 calls |
| 07b | B6 ledgers again with a doubled token limit; E7b with the needed fact in a remembered document (amendment 5) | GPU (any card), resumable, 860 calls |
| 08 | Figures (600 dpi) and final tables | CPU, no model calls |
| 08b | Figure 9 redrawn wider so its axis label is not cut | CPU, no model calls |
| 08c | All nine figures redrawn in the house style of the series (icon diagrams, highlighted result charts), PNG and PDF | CPU, no model calls |

## Licence

MIT
