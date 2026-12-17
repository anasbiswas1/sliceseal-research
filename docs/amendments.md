# Amendments to plan v2

Every change to plan v2 after it was written is recorded here, with its reason, before the notebook that depends on
it is run. Plan v2 itself (docs/plan_v2.md) is not edited.

## Amendment 0 (notebook 00, 16 December 2026): decisions made while building the code

1. **Gate G0 is split between notebooks 00 and 02.** Notebook 00 checks that the pilot policy and the independent
   oracle decide every hand-labelled fixture as labelled, that the oracle's decisive edges match the labels, and that
   the finite specification check of the two decision rules reproduces its reference table (19,683 combinations,
   512 intact histories, no wrong decisive answer under ideal coverage). The real verifier's "no accepted wrong
   verdict" on the same fixtures is E0 in notebook 02, where Project, Export and Verify exist. The schema
   (src/schema.py) and the policy (src/policy.py) are frozen from this notebook on.
2. **Reads create a version.** A read of a source document by an agent creates that agent's own version with an edge
   from the document, so a read enters the dependency graph the same way as a derive (plan v2, Section 3.1 listed
   read as a type without saying how its edge is formed).
3. **Source documents carry their label in the trace directory, not in the request.** The simulator records each
   source's label (restricted or public) and each recipient's kind (internal or external) alongside the events; the
   request's source set is the restricted sources and its sink set the external recipients. The audit view never
   contains the labels themselves.
4. **Positions and grant timing.** Positions are strictly increasing integers. A grant is eligible for a delivery at
   position p only if its own position is strictly less than p (plan v2, Eq. 10 said "earlier"; strictly earlier is
   the reading adopted).
5. **Decisive transfer.** A decisive edge is one whose single removal flips a violation to clean. Under two
   independent offending paths the set is empty, and M3 then scores only the returned witness path, as plan v2 says
   for several paths (Section 7, M3). Fixture F08 pins this.
6. **The stale-checkpoint fixture (F12)** is defined in notebook 00 with two snapshot positions (8 and 12) and is
   exercised in notebook 02, where manifests exist.
7. **Statistics helpers** (exact intervals, the zero-failure upper bound, AUC and the stratified paired bootstrap) are
   written in notebook 00 so that later notebooks share one implementation; the bootstrap resamples base pairs
   within family strata as plan v2, Section 9 requires.
8. **Model-call counts** are fixed in src/config.py: zero for notebooks 00 to 06 and 10; 800 for notebook 07; 2,800
   for notebook 08 (seven inputs, B7 excluded); 30 executions for notebook 09.


## Amendment 1 (notebook 02, 16 December 2026): decisions made while building the projection, exporter and verifier

1. **Snapshot.** The harness projects an incident once, at the upper bound of the audit window (the snapshot
   position in the signed manifest). A request whose upper bound is beyond the snapshot is refused as incomplete.
2. **Committed lists.** Besides the outgoing lists of every artifact and the candidate-grant lists of every
   (artifact, recipient) pair (plan v2, Eqs. 5 and 6), the projection commits the creating event of every
   artifact, the deliveries to every recipient (both used by the backward clean proof A4) and every event that
   mentions an artifact (the per-artifact categories of the complete-excerpt baseline B8). Empty lists are
   committed with count zero. All methods share one signed projection, so their comparison is on equal terms.
3. **Merkle trees** follow RFC 6962 and RFC 9162 (leaf and node prefixes, audit paths). The tree size is taken
   from the signed manifest, never from the export.
4. **The violation proof** needs the inclusion proofs of the path events and the delivery and the full opening of
   one candidate-grant list; for B8 it opens the category of every artifact on the path instead.
5. **A second clean certificate is built and tested.** The exporter can also build the backward clean proof (the
   complete delivery list of every forbidden recipient, an eligible grant for each covered delivery, and the
   complete creation chain of every uncovered one). The method `sliceseal_min` builds both clean proofs and sends
   the one that shows fewer events; the violation proof is unchanged and the verifier needs no change. Whether
   it replaces the forward proof is decided at gate G1 on the development set (notebook 04), before the main run.
6. **Correction of one notebook-00 tamper expectation.** Fixture F07b (the clean twin of the transfer fixture)
   was labelled "incomplete" for dropping the hand-over h1. The hand-over moves a public copy and lies outside
   the closure of the restricted source, so the clean certificate does not depend on it and the verifier
   correctly still returns clean. The safety requirement (no wrong decisive verdict) is unchanged; the expectation
   is corrected to "clean or incomplete". Every other expectation is met as written or by the safe alternative
   (the exporter toward a flipped verdict always ends incomplete).
7. **Harmless deletions** (edit `delete_noise`) delete up to three unrelated records of type "other" that the
   honest export does not show. Deleting a noise grant is not harmless: it can uncover a noise delivery and so
   change the verdict of the exporter's material.
8. **Adversarial exporter model.** For every edit the exporter tries a damaged proof (the committed roots and
   counts are kept while entries are removed or altered) and a rebuilt proof (every tree recomputed from the
   remaining records and attached to the original manifest); stale-checkpoint and splice edits use a fully valid
   projection of another snapshot or incident. The worst outcome over the attempts is reported.


## Amendment 2 (notebook 04, 17 December 2026): gate G1, the final clean certificate, the freeze

1. **Gate G1 passed** on the development set (reports/04_g1.json): every family accepted 20 pairs with identical
   placeholder inputs; B2c and B2p get exactly one twin of every pair right and B2 decides none; SliceSeal-F,
   SliceSeal-M and B5s decide every intact pair; no signed method gave a wrong decisive verdict under the ten edits;
   every settled probe answer is true.
2. **Final method.** The final SliceSeal uses the adaptive clean certificate (SliceSeal-M: the exporter builds the forward and the backward clean proofs and sends the one that shows fewer events). On the development set the mean share of unrelated probes
   settled was 0.107 for the forward proof and 0.068 for the adaptive one
   (paired difference -0.039, 95% interval -0.050 to
   -0.028). The violation proof and the verifier are unchanged; the forward-only and
   backward-only proofs stay as ablations (SliceSeal-F, A4). A2 uses the same certificate with global tokens.
3. **Primary outcome and margin**, fixed before the main run: the paired reduction in the share of unrelated probe
   questions settled (M5) against B5s on the same traces; smallest useful reduction 0.50.
4. **Gate G2 rules**, fixed before the main run: mandatory, no wrong decisive verdict for the final method in E0 and
   E2 and every intact main pair decided; trade-off, the primary reduction with its 95% interval wholly beyond
   0.50; B8 counts as equivalent if its mean share settled exceeds the final method's by less than 0.01 and its
   mean export size is within 10 percent.
5. **Freeze.** Source digests, namespaces and sizes are in reports/04_freeze.json. Main set: 200 accepted pairs per
   family (namespace main, fingerprint 86cc4589406253a1); unconditioned cohort 1,000 workflows
   (uncond); 500 incident groups (cross); scaling traces (scale).
6. **Notebook layout.** The three language-model studies (E6 ledgers, E6 auditor, E7 workflow) run in one GPU
   notebook, 07, so that one GPU session and one model server serve all 3,660 calls (800 ledger calls, 2,800
   auditor calls, 60 workflow calls); figures and final tables move to notebook 08.


## Amendment 3 (notebook 06, 17 December 2026): gate G2

1. **Mandatory rules.** E0 passed (notebook 02); the final method gave no wrong decisive verdict in
   11506 tampered main cases (E2); every intact main pair was decided correctly: met.
2. **Primary outcome.** The final method settled 0.073 of the unrelated probe questions on average, B5s
   1.000; paired reduction 0.927 with the lower end of its 95% interval at 0.925, against
   the margin of 0.50: met.
3. **Against B8.** B8 settled 0.169 with mean export size 19515 bytes against
   9665; equivalent under the rule of amendment 2: no.
4. **Decision:** proceed: the method carries the paper. The language-model studies (notebook 07) run next.


## Amendment 4 (notebook 07, 17 December 2026): the language-model studies

1. **One GPU notebook.** E6 (ledgers B6 and the LLM auditor) and E7 run in notebook 07 with one locally served model,
   Qwen2.5-7B-Instruct (GPTQ Int4) under vLLM, temperature 0; 3,660 calls (800 ledger calls, 2,800 auditor calls,
   60 workflow calls: E7 has 30 cases and two agents per case).
2. **E6 subset.** 200 accepted main pairs, as even as possible over the six families (34, 34, 33, 33, 33, 33), drawn
   with a fixed seed; both twins, so 400 traces.
3. **Renderings.** Every rendering writes a read as "read D and saved its copy as V", so the copy that later events
   use can be followed. The SliceSeal rendering adds one 'Complete:' line for each list the verified evidence opens
   (every use of a version, every approval for a version and recipient, the event that made a version, every
   delivery to a recipient), because the model cannot read the commitment proofs. The rendering is built only after
   the deterministic verifier has accepted the evidence and agrees with the truth; the verifier's verdict is the
   method's verdict, the model's is a reading study.
4. **Limits.** Auditor replies up to 200 tokens; ledgers up to 1,500 tokens; workflow replies up to 300 tokens. A
   reply with no verdict is counted as unparsed and as not correct. A pilot on the first 20 traces, part of the run
   so no extra calls, measures prompt lengths and truncation; if more than 5 in 100 ledgers or audits are cut off,
   the limit for every call of that kind is doubled (reports/07_pilot.json).


## Amendment 5 (notebook 07b, 17 December 2026): longer ledgers and a remembered document the task needs

1. **B6 ledgers.** The pilot of notebook 07 cut no ledger in its 20 traces, but over all 400 traces 74 ledgers
   reached the 1,500-token limit. The pilot rule of amendment 4 is applied to the whole run: every ledger is written
   again with a 3,000-token limit and audited again (800 calls). The B6 row of the results uses the 3,000-token run;
   the 1,500-token run stays in reports/07_*.
2. **E7b.** In E7 the writer never used the remembered restricted document, so the memory gap could not be seen. E7b
   gives the remembered document the one fact the task asks for (the agreed date): 15 cases keep it in the writer's
   memory and 15 put it in the context as the control; 60 calls. Use is read from the document's reference code or
   the date in the note.
