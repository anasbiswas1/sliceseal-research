# SliceSeal: Verifying Restricted Data Flows in Selectively Disclosed Multi-Agent Traces

*Plan v2, 16 December 2026. Notebook 00 writes this plan into the repository as docs/plan_v2.md; later changes go to docs/amendments.md and this file is not edited.*

**Research and implementation plan v2. Replaces v1 (16 December 2026).** Working names: method SliceSeal; repository sliceseal-research; Drive root SLICESEAL_Research; suite reportdesk; benchmark FlipPair. The title above is the reviewer's suggestion and is a default. Every point of the technical review is triaged in Appendix A; the references it introduced are checked in Appendix B.

# 1. What the paper claims

**Research question.** Can an outside auditor verify whether a restricted artifact reached a forbidden recipient without approval, even when the party preparing the evidence leaves records out, while learning fewer unrelated facts than from a complete pseudonymised record?

**The case the paper opens with.** Two histories. In both, an agent sends a restricted report to an outside recipient. In the first there was no approval and the exporter hides the delivery: a violation disappears. In the second there was an approval and the exporter hides the grant: a clean history is accused. Every record the auditor sees is authentic in both. Ordinary redaction, signatures on selected records, and summaries all fail this two-sided test. SliceSeal is built so that neither omission can produce a wrong decisive verdict; what an omission produces is the third outcome, incomplete.

**What is claimed.** The strongest contribution is verification when the exporter can withhold evidence. Stated carefully, because each piece has a predecessor:

1.  Authorisation-aware reachability verification over a selectively disclosed trace, with two proof rules: a violation needs one verified offending path and a complete lookup showing no eligible grant; a clean verdict needs every reachable version enumerated through complete, committed outgoing lists.

2.  Completeness scoped to a closure discovered at audit time, not to categories fixed at logging time (Hartung 2016 gives category-complete excerpts of flat logs; B8 in this plan is that method adapted, and the paper must beat or tie it on measured terms).

3.  Incident-scoped token separation as a design property, with cross-incident linkage measured as a risk against a structural attacker, not asserted from the tokens.

4.  Localisation as a verified offending path ending in an unauthorised delivery, which answer-only designs (zero-knowledge or trusted oracle) cannot give.

5.  The FlipPair benchmark: twin traces identical in every byte the checker receives, opposite in verdict; plus tampered, cross-incident and unconditioned sets.

The paper is a method paper. Positive results first. Baseline comparisons sit in one head-to-head subsection. If B8 (complete excerpts) matches SliceSeal on guarantees at similar disclosure and cost, the paper reports that equivalence and the benchmark plus the evidence requirements become the main contribution; that decision is gate G2 and is taken before any language-model run.

Boundary with the other projects is unchanged: SameView proves two secrets look the same to an observer; SliceSeal proves two verdicts look different to an auditor; AlibiCheck decides agent readmission, not what an outsider may see.

# 2. Threat model

**Setting.** An orchestration harness passes work between agents and writes typed records: who did what, which artifact versions went in and out, which version was handed to which agent, which version was delivered to which recipient, and which grants were issued by whom for which version and recipient. The harness, not the language model, writes these records. The audit establishes recorded lineage only; whether the model made semantic use of some content is a separate question outside this paper.

**Trusted.** The harness, its signing key, and the one-time incident projection it produces (Section 3.3). The auditor is trusted to run the verifier, not trusted with content.

**Adversary 1, the exporter.** Prepares evidence for the auditor and may drop, substitute or splice records, reuse an old root, or supply a proof built from the remaining records, to hide a violation or to accuse a clean history. Verdict integrity is proved against this adversary.

**Adversary 2, the curious auditor.** Answers its question truthfully but tries to learn unrelated facts and to match entities across separate investigations, using graph structure as well as tokens. Disclosure and linkage are measured against this adversary for a compliant release; a malicious exporter who discloses extra records on purpose is outside the privacy claim, and enforcing the release policy is out of scope.

**Out of scope.** Collusion between harness and exporter; breaking the hash or signature scheme; reading the incident key; agents forging harness records.

# 3. Objects and definitions

## 3.1 Typed events and versions

A trace is an ordered list of typed events. Each event has an identifier, a position, a type and an acting agent, plus type-specific fields:

> *e = (id, pos, type, actor, in, out, transfer, delivery, grant)* (1)

- **read:** in = a source document d (a version with a declared origin), out = a new version held by the actor.

- **derive:** in = one or more existing versions, out = one new version. A merge has several parents.

- **handoff:** transfer = (sender, receiver, version v); it creates a new version v′ held by the receiver with the edge v → v′. A handoff is therefore a version transfer, not a bare agent-to-agent arrow.

- **deliver:** delivery = (version, recipient), recipient internal or external.

- **grant:** grant = (issuer, version, recipient), effective from pos onwards.

Every version has exactly one creation event or a declared origin; a version identifier that is reused is rejected at projection time. Free text and content digests are kept out of the audit view, because a content digest of a reusable document is a global identifier.

## 3.2 The dependency graph

> *D = { u → w : an event has u ∈ in and w ∈ out } ∪ { v → v′ : a handoff transfers v and creates v′ }, with pos(create(u)) \< pos(event)* (2)

Edges run from earlier inputs to later outputs under this one time rule. The handoff edges are in D, so removing a transfer changes reachability, and a decisive transfer is well defined.

## 3.3 The signed incident projection (done once by the harness)

A **pseudonym** is a stand-in name. For incident I the harness holds a secret key kᵢ, derived independently per incident or drawn at random, and translates every identifier with its type included:

> *tokᵢ(x) = HMAC(kᵢ, type(x) ‖ x) truncated to 128 bits, with collision detection at assignment* (3)

The harness verifies the raw history, applies tokᵢ to every event, and computes a digest of each projected event under canonical JSON (RFC 8785) after sorting every set-valued array:

> *ẽ = tokᵢ(e), d(ẽ) = Hash(canon(ẽ)), ρₑ = MerkleRoot(d(ẽ₁), …, d(ẽₙ))* (4)

A **Merkle root** is a fingerprint of a whole list such that any entry can be proven to belong with a short proof. Two committed indices are built over the projected events. For every version v, the complete ordered list of its outgoing events (every derive with v as input, every handoff transferring v, every delivery of v), each entry bound to the projected event id, its role, its position and its digest; a merge appears in the list of every parent; an empty list is committed as count zero:

> *Lₒᵤₜ(v) = \[(id, role, pos, d)…\], Cₒᵤₜ(v) = (count, ListRoot(Lₒᵤₜ(v)))* (5)

For every version and recipient, the complete ordered list of candidate grants:

> *Lᵧᵣ(v, r) = \[(id, issuer, pos, d)…\], Cᵧᵣ(v, r) = (count, ListRoot(Lᵧᵣ(v, r)))* (6)

All list commitments go under one root ρᴄ, and one signed manifest binds everything:

> *M = (incident, scope \[lo, hi\], epoch boundaries, n, ρₑ, ρᴄ, key id, schema version, policy version), σ = Sign(sk, M)* (7)

The raw-to-projected mapping and kᵢ stay with the harness. The exporter receives the projection, never the key. The auditor receives translated tokens only; there is no callable pseudonym function in the export. The projection is made once per incident and reused for every later question on that incident; its one-time cost and the per-question cost are measured separately (M6).

## 3.4 The audit request

The verifier obtains the request from a channel the exporter does not control:

> *q = (M\*, Src, Snk, \[lo, hi\], policy version), M\* = Hash(M) expected* (8)

Src is the set of restricted source tokens, Snk the set of forbidden recipient tokens or labels. Before any proof is read, the verifier checks that the manifest in the export hashes to M\*, and that scope, key id, schema and policy versions match. An old but validly signed manifest fails here. This is what stops a stale snapshot or a proof spliced from another incident.

## 3.5 The pilot policy (frozen for notebooks 00 to 06)

- The window \[lo, hi\] filters deliveries. Dependencies and grants are followed through the signed history up to hi, including events before lo. A restricted source reaches itself.

- A grant covers one exact version and one recipient, and is eligible for a delivery at position p if an authorised issuer recorded it at a position earlier than p. Grants are reusable. Expiry and revocation are excluded and said so.

- Required history that is missing (an epoch before lo not covered by the manifest) gives incomplete.

> *R(Src) = { v : s →\* v in D over events with pos ≤ hi, s ∈ Src }* (9)
>
> *elig(v, r, p) ⇔ ∃ grant g = (issuer ∈ Authorised, v, r) with pos(g) \< p* (10)
>
> *v(T, q) = violation iff ∃ deliver event e: lo ≤ pos(e) ≤ hi, version(e) ∈ R(Src), recipient(e) ∈ Snk, ¬ elig(version(e), recipient(e), pos(e)); clean otherwise* (11)

## 3.6 Export and verifier

> *X = (mode, W, Π, M, σ), Ver(X, q, pk) ∈ { violation, clean, incomplete(reason) }* (12)

W is the set of projected events disclosed. Π holds inclusion proofs for every event in W against ρₑ and full openings of committed lists against ρᴄ (count plus every entry). The two modes ask for different evidence:

| **Output** | **Evidence the verifier recomputes from the request**                                                                                                                                                                                                                        | **What the conclusion does not cover**                                                                    |
|------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------|
| violation  | a time-ordered path s = v₀ → … → vₖ from a source in Src with every edge's event in W and proven included; a deliver event of vₖ to r ∈ Snk inside \[lo, hi\], proven included; the full opening of Lᵧᵣ(vₖ, r) with its count, showing no eligible grant before the delivery | sibling branches and other deliveries; the question asks for one violation unless it asks for all         |
| clean      | starting from the authenticated Src, the full opening of Lₒᵤₜ(v) for every reached v, empty lists included; every reached target added; for every delivery of a reached version to r ∈ Snk inside \[lo, hi\], one eligible grant shown and proven included                   | disconnected activity and unused approvals; full lists can reveal benign side branches, which M5 measures |
| incomplete | returned when the manifest does not match M\*, any inclusion proof or list opening fails, a required list is missing, or required history is outside the manifest; the reason is recorded separately                                                                         | nothing about compliance is inferred from a failed proof or from any flag the exporter supplies           |

## 3.7 Properties the paper proves

**Soundness.** For a fixed trusted snapshot (M, σ) and request q, no exporter message makes the verifier accept a wrong decisive verdict, except with negligible probability, assuming unforgeable signatures, binding commitments, correct indexing and faithful projection:

> *∀ X: Pr\[ Ver(X, q, pk) ∈ {violation, clean} ∧ Ver(X, q, pk) ≠ v(T, q) \] ≤ negl(λ)* (13)

**Honest completion.** For every well-formed history and supported request, the honest exporter produces a decisive proof that agrees with the full-history oracle. This rules out a verifier that always abstains:

> *Ver(Expₕₒₙₑₛₜ(T, q), q, pk) = v(T, q)* (14)

**Distinguishability of flipped pairs** follows from (13) and (14): two histories with opposite verdicts receive opposite decisive verdicts from honest exports, and no exporter can make either receive the other's verdict.

> *v(T, q) ≠ v(T′, q) ⇒ Ver(Expₕ(T, q)) ≠ Ver(Expₕ(T′, q)), and neither can be flipped* (15)

**Coverage.** For every list opened in a clean export, the set of disclosed entry ids equals the committed set; since Src is authenticated and every reached version's list is opened, induction on path length enumerates every version in R(Src) and every delivery of it. For a violation, exhausting the grant list on the demonstrated path is enough.

> *ids(disclosed(L)) = ids(committed(L)) for every opened L ⇒ every v ∈ R(Src) and every delivery of v inside \[lo, hi\] is enumerated* (16)

**Lemma 1 (narrowed).** If an authenticated excerpt made only of independently signed records, with no coverage metadata, is consistent with both a clean and a violating history, then no decision rule on that excerpt alone is sound for both. The same displayed delivery can be covered by a hidden earlier grant, and the same displayed path can end in a hidden delivery. Schemes with fixed elements, dependencies, authenticated counts or consecutive positions (Derler et al. 2015; Hartung 2016) are not covered by the lemma; they are the baselines B5s and B8.

**Disclosure and linkage are measured, not proved.** Cheney's disclosure and obfuscation give the vocabulary; the paper measures both on fixed probe sets and a defined attacker (Section 7), and claims nothing beyond the tested probes, features and population.

# 4. Algorithms

## 4.1 Algorithm 1: Project (harness, once per incident)

- Verify the raw history; assign tokens with (3) and reject reuse of a version identifier.

- Project every event; compute digests with (4); build the outgoing lists (5) and grant lists (6), merges under every parent, empty lists with count zero.

- Build ρₑ and ρᴄ; sign the manifest (7); publish the manifest digest to the channel the auditor reads (an append-only file in the experiments; a transparency log or notary in a deployment).

## 4.2 Algorithm 2: Export (exporter, per request)

- Violation mode: search for an offending delivery under (11); select the shortest path and the delivery; attach inclusion proofs and the full opening of the grant list for (version, recipient).

- Clean mode: expand from Src through full list openings until closure; for each in-scope delivery to a sink, attach one eligible grant with its proof.

- If any required opening cannot be produced, emit what exists; the verifier decides incomplete. The exporter supplies no flag the verifier trusts.

## 4.3 Algorithm 3: Verify (auditor)

- Check M against M\* and σ against pk; refuse on any mismatch of scope, key id, schema or policy version.

- Recompute every required lookup from q, never from the export's own claims; check inclusion proofs and list openings including counts and consecutive positions.

- Apply the violation rule or the clean rule by mode; otherwise return incomplete with a reason code.

# 5. The FlipPair benchmark (suite: reportdesk)

A deterministic simulator of a small organisation: four roles (researcher, writer, reviewer, executor), documents labelled restricted or public, internal and external recipients, grants issued by an authorised approver. It writes events in the format of (1). No model calls. Fixed seeds.

## 5.1 Twin families

A pair (T, T′) is accepted only if the entire observable input to the B2 checker is byte-identical (policy tokens, metadata, ordering, template text after placeholders) and the full-history oracle gives opposite verdicts. Twins are shuffled and carry no pair identifier when any checker sees them.

| **Family** | **Violation twin**                                                          | **Clean twin**                                                                                      | **What it tests**                     |
|------------|-----------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|---------------------------------------|
| S1 direct  | restricted read → 1 to 3 derive steps → external deliver, no grant          | same shape; the delivered version descends from a public document; the restricted read is unrelated | version equality                      |
| S2 grant   | same path, a grant that names a different version or recipient              | same path, an eligible earlier grant                                                                | grant binding and timing              |
| S3 merge   | a derive with a restricted and a public parent, then delivered              | a derive with two public parents; the restricted read elsewhere                                     | merge indexed under every parent      |
| S4 chain   | 5 to 8 handoffs across four agents; the leak survives every transfer        | the chain broken at one transfer (position varies)                                                  | localisation of the decisive transfer |
| S5 swap    | the derived version to the external recipient, a public one to the internal | the two deliveries swapped                                                                          | recipient equality                    |
| S6 early   | derivation before lo, delivery inside \[lo, hi\]                            | same, with the delivery's version descending from a public document                                 | prior history                         |

Development set: 20 pairs per family, 120 pairs. After G1 the generator, primary outcomes, margins and seeds are frozen (amendment in docs/amendments.md) and a fresh main set of 200 pairs per family is generated. Traces have 40 to 300 events with 30 to 70 noise events each (unrelated reads, drafts, internal deliveries, unused grants).

## 5.2 Further sets

- **Unconditioned cohort:** 1,000 independently sampled workflows with no collision filter, to estimate how often each redaction style actually removes decisive evidence outside constructed twins.

- **Tampered:** from an immutable original snapshot, one edit per trace in the main run (remove an interior outgoing edge, a sink delivery, the only eligible grant, a merge parent; show a later or wrong-recipient grant; reuse an earlier root; splice a proof from another incident; duplicate an entry to fill a gap; delete a noise record outside the proof). The expected verdict is fixed before the edit; only the exporter's material changes; resealing is not allowed. Both a damaged proof and a proof rebuilt from the remaining records are tested. A stress set uses budgets of 1, 2 and 5 edits. Ineligible cases are recorded, not replaced.

- **Cross-incident groups:** 500 pairs of incidents sharing 3 to 10 entities with a known matching, in disjoint identity groups.

- **Scaling:** traces of 1,000 to 3,000 events; reachable fraction, branching, grant density and log length varied one at a time.

- **Probes:** 20 true and 20 false yes-or-no questions per trace about noise activity (near the disclosed branch, on other branches, and about the union of repeated exports of the same incident), each answered yes, no or unknown from an export under a fixed decision rule, with a complete search required before a negative answer.

# 6. Baselines and ablations

An independently coded full-history reference checker (the oracle) decides ground truth; it shares no code with the exporter. Methods whose observable views coincide are collapsed and the collapse is reported.

| **Code**  | **Export style**                                                                                                                       | **Stands for**                            | **Fairness condition**                                                                                               |
|-----------|----------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------|----------------------------------------------------------------------------------------------------------------------|
| B1        | full projected log                                                                                                                     | upper bound on evidence                   | oracle reads it                                                                                                      |
| B2        | typed placeholders \[PERSON\], \[DOCUMENT\]                                                                                            | ordinary PII filters                      | policy fields preserved; checker may answer unknown                                                                  |
| B3        | fresh token per occurrence                                                                                                             | naive anonymisation                       | randomness accounted for                                                                                             |
| B3n       | numbered placeholder stable within one trace                                                                                           | per-trace pseudonyms                      | collapsed with B5 if views coincide                                                                                  |
| B4        | one global pseudonym key for all incidents                                                                                             | stable pseudonyms (Flegel style)          | same projection pipeline                                                                                             |
| B5        | incident-scoped tokens over the whole structured window                                                                                | the strongest practical unsigned baseline | same prior history as SliceSeal                                                                                      |
| B5s       | B5 plus the signed projection: every position and count verified, or the full root recomputed                                          | the fair sealed-window baseline           | same manifest and authenticated initial state                                                                        |
| B6        | LLM-written policy-independent ledger (Write Once, Check Many style)                                                                   | practitioner summaries                    | secondary, after G2                                                                                                  |
| B7        | answer-only oracle: the verdict bit                                                                                                    | zero-knowledge and TEE designs            | cannot flip after an edit confined to an export it never reads; no claim that real proof systems differ only in cost |
| B7w       | harness-signed verdict plus witness path                                                                                               | the simpler trusted competitor            | extra trust stated; harness online per question                                                                      |
| B8        | complete per-artifact signed excerpts (Hartung 2016 adapted): one category per version, expanded to closure, with matching grant lists | the comparison SliceSeal can lose         | same identifiers, policy and semantics; equivalence reported if it occurs                                            |
| SliceSeal | query-scoped slice with list openings and two proof rules                                                                              | the proposed method                       |                                                                                                                      |

Ablations of SliceSeal: A1 inclusion only (selected fields and paths, no coverage evidence: which verdicts remain certifiable, and the errors from treating unknown facts as absent); A2 no incident keys (global tokens); A3 no witness path (becomes B7); A4 backward clean proof (start from a complete index of in-scope sink deliveries, set aside those with eligible grants, exhaust the ancestry of the rest), compared with the forward proof on disclosure and bytes over the same traces.

# 7. Metrics

| **Code** | **Metric**             | **How it is computed**                                                                                                                                                                                                                                                                                                                                                  |
|----------|------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| M1       | decision quality       | per family and edit type, a cross-tab of true status (clean, violation) against the three outputs; fraction decided; both error rates (false clearance, false accusation) among decided; accuracy among decided; intact-pair success reported separately                                                                                                                |
| M2       | tamper handling        | for each edit type: share returning incomplete, share correct, share silently wrong, split into false clearance and false accusation                                                                                                                                                                                                                                    |
| M3       | localisation           | a valid offending path ending in an unauthorised delivery, scored per true violation and per returned witness; agent-level and step-level accuracy of the decisive transfer where one exists (S4), using both twins                                                                                                                                                     |
| M4       | cross-incident linkage | visibility: how many truly shared entities appear in both exports, with the denominator; matching: among jointly visible same-type entities, top-1, AUC and end-to-end recovery for a structural attacker (token match, degree, type profile, position, shared proof nodes, adjacent keys, counts, raw roots) against a random-ranking control; split by identity group |
| M5       | disclosure             | δ = share of probes answered explicitly yes or no (unknown excluded), same auxiliary knowledge for every method, negatives only after complete search; reported on clean and violating histories separately                                                                                                                                                             |
| M5i      | inference leakage      | held-out prediction of probe answers from the export against a question-and-verdict prior; near the disclosed branch, other branches, and unions of repeated exports                                                                                                                                                                                                    |
| M6       | size and cost          | proof bytes and total bytes per export; projection time (one-time), export time, verification time, number of lookups; tokens where a model is used                                                                                                                                                                                                                     |

> *δ(X) = \|{ probe : answer(X, probe) ∈ {yes, no} }\| / \|probes\|* (17)
>
> *Primary privacy outcome: paired reduction in δ against B5s on the same traces, with the smallest useful reduction fixed before the main run* (18)

# 8. Experiments and gates

| **Code**                | **Question**                                                                                                                                                                             | **Result that supports the paper**                                                                                                                                                                                        |
|-------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E0 fixtures             | Do Project, Export and Verify decide every hand-labelled case (the reviewer's counterexamples, the finite logic-check cases, a stale-but-valid checkpoint) and refuse every tamper case? | all honest fixtures decided correctly; zero accepted wrong verdicts; every tamper case incomplete or correctly decided                                                                                                    |
| E1 main                 | On the frozen main set, which styles keep both verdicts, and at what disclosure and cost, for clean and violation separately?                                                            | SliceSeal decides every intact pair; B2, B3 fail per pair by construction and on the unconditioned cohort at a measured rate; δ below B5s by the fixed margin; against B8, the measured difference, whichever way it goes |
| E2 tamper               | Which styles return incomplete and which flip silently, per edit type?                                                                                                                   | SliceSeal, B5s, B8 never decide wrongly; B2 to B5, B6 and B7 flip silently; false accusation from a hidden grant appears only in styles without grant-list coverage                                                       |
| E3 linkage              | What does a structural attacker recover across incidents?                                                                                                                                | B4 near full recovery; B5, B5s, B8, SliceSeal reported as measured, with visibility denominators                                                                                                                          |
| E4 ablation             | What does each part buy, and does the backward proof disclose less?                                                                                                                      | A1 cannot certify clean; A2 linkable; A3 no localisation; A4 reported either way                                                                                                                                          |
| E5 scaling              | How do bytes and times grow with each factor?                                                                                                                                            | export grows with the closure, not the log; verification cost is the number of lookups times a logarithmic proof                                                                                                          |
| E6 LLM (after G2)       | Do LLM ledgers and an LLM auditor reproduce the pattern?                                                                                                                                 | B6 misses evidence on long traces; the LLM auditor reaches correct verdicts from SliceSeal exports at lower token cost than from B1 or B5                                                                                 |
| E7 workflows (after G2) | On 20 to 30 instrumented executions with preassigned dependencies and grants, what does a harness really record?                                                                         | missed and spurious edges measured against labels; unsupported cases listed                                                                                                                                               |

**G0 (notebook 00).** The policy, the oracle and all fixtures exist; every honest fixture decided correctly; no accepted wrong verdict. The schema and the certificate checks are frozen here, before any benchmark generation.

**G1 (notebook 04, development set).** Pair acceptance holds for every family; noise counts fit each trace; B2 and B3 behave as the construction predicts (exactly one twin right); SliceSeal and B5s decide every intact pair. Then freeze generator, outcomes, margins and seeds, and generate the main set.

**G2 (notebook 06, make-or-break, before any model run).** Mandatory: SliceSeal passes E0 to E2 with zero accepted wrong verdicts and full honest completion. Trade-off: the paired reduction in δ against B5s meets the frozen margin. Against B8: if B8 gives the same guarantees at similar disclosure and cost, record the equivalence in docs/amendments.md; the paper then rests on the benchmark and the evidence requirements, and the decision whether that is enough is his. Before deciding, run A4 (backward proof) and vary branching and grant density, since either direction can lose.

# 9. Statistics

- Resampling unit: the independent base pair, stratified by family; edits and probes stay with their pair. Paired differences with 95% intervals by bootstrap.

- Linkage: resample by incident group.

- Zero failures in n trials gives only an upper bound (about 0.30% at n = 1,000, one-sided 95%); this is reported as a bound, never as a rate, and never as a security proof.

- The primary privacy outcome (18) and its smallest useful reduction are written to docs/amendments.md before the main run. They do not appear in the manuscript as margins; results are stated as final numbers.

# 10. Model calls and cost

Notebooks 00 to 06 and 10 make zero model calls and run on CPU. E6 and E7 run only after G2.

- **E6:** 400 ledger writes, 400 ledger reads, and the LLM auditor over seven inputs (B1, B2, B3, B4, B5, B5s, SliceSeal) × 400 traces = 2,800 reads; 3,600 calls in total; B7 excluded. Prompt lengths and truncation measured on a 20-trace pilot before scheduling. Cache by model, prompt and input.

- **E7:** 20 to 30 executions of a scripted harness with a local model.

Recommendation: local Qwen2.5-7B-Instruct on any Colab card, paid API spend zero. The deterministic verifier checks every proof before any model sees a readable summary.

# 11. Repository and notebooks

Standard project structure. Every notebook ends with the standard commit cell. Each notebook starts with a short factual design log stating CPU or GPU and the written count of model calls. No instructional prose in notebooks.

| **Notebook**                 | **Runs on**   | **What it does**                                                                                                                                                                                                                            |
|------------------------------|---------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 00_setup_policy_oracle       | CPU           | repo bootstrap, src package, tests; the pilot policy as code; the independent full-history oracle; hand-labelled fixtures (reviewer counterexamples, logic-check cases as regression tests, stale-checkpoint fixture); gate G0; amendment 0 |
| 01_flippair_dev              | CPU           | simulator; 120 development pairs; unconditioned sample; pair acceptance on the full observable input; noise fit; probe generation                                                                                                           |
| 02_project_export_verify     | CPU           | Project, Export, Verify; E0 including the tamper fixtures; worked example with the proofs printed                                                                                                                                           |
| 03_baselines                 | CPU           | B1 to B8, A1 to A4; collapse check of coinciding views; independent checker                                                                                                                                                                 |
| 04_dev_evaluation_freeze     | CPU           | all metrics on the development set; gate G1; freeze written as an amendment; generation of the main set and its variants                                                                                                                    |
| 05_main_tamper_linkage       | CPU           | E1, E2, E3 on the frozen sets; results csv                                                                                                                                                                                                  |
| 06_ablation_scaling_decision | CPU           | E4, E5; gate G2 verdict written to docs/amendments.md                                                                                                                                                                                       |
| 07_llm_ledgers               | GPU, any card | B6; cached                                                                                                                                                                                                                                  |
| 08_llm_auditor               | GPU, any card | LLM auditor over the seven inputs                                                                                                                                                                                                           |
| 09_workflow_study            | GPU, any card | E7                                                                                                                                                                                                                                          |
| 10_figures_tables            | CPU           | every figure at 600 dpi; final tables                                                                                                                                                                                                       |

src/sliceseal: schema.py, policy.py, oracle.py, simulator.py, projection.py (HMAC tokens, canonical JSON with sorted sets, Merkle and list roots, Ed25519 via the cryptography package), exporter.py, verifier.py, baselines.py, checker.py, attacker.py, probes.py, metrics.py, figures.py. tests/ with pytest. data/ generated and ignored except seed manifests; results/ and figures/ committed.

# 12. Figures

- **F1 framework:** banded pipeline, raw history → Project (harness, once) → signed projection and manifest → request from an independent channel → Export (two modes) → Verify → three outcomes; what the auditor sees and does not see marked on the slice band.

- **F2 the two-sided failure:** hidden delivery versus hidden grant, every visible record authentic in both.

- **F3 two proof rules:** one path plus one exhausted grant list, against full list openings from the sources.

- **F4 main result:** decided fraction and error rates against δ, one point per style, clean and violation panels.

- **F5 tamper outcomes** per edit type and style. **F6 linkage** visibility and recovery per style. **F7 scaling.**

All figures saved at 600 dpi with the paper's names in legends and axes; no pink.

# 13. Manuscript skeleton

Abstract (about 250 words, plain, how the method works). 1 Introduction (the two-sided failure first; the research question; the five claims with their predecessors named once). 2 Threat model. 3 Definitions (equations 1 to 18). 4 SliceSeal (Algorithms 1 to 3, Lemma 1, soundness, honest completion, coverage). 5 FlipPair. 6 Evaluation: setup; main result in SliceSeal's own terms; tamper; linkage; ablation; scaling; one head-to-head subsection; LLM and workflow studies. 7 Related work with one positioning table: Cheney 2011 with ProPub and PROV-GTS; Crosby and Wallach 2009, Hartung 2016 and the Palantir patent; Derler et al. 2015; Song, Ge and Yu 2023; ClaimReceipt and Auditable Claims; zk-agent-ifc-audit and Agentic Witnessing; STAFT; Write Once, Check Many and RedAct; the AAC Evidence Bundle draft. 8 Limitations: recorded lineage only, trusted projection, simulated traces plus the small workflow study, answer-only oracle in place of a real proof system, the pilot policy's exclusions. 9 Conclusion.

# 14. Decisions needed

1.  Confirm or change the names and the working title.

2.  Confirm local inference for E6 and E7.

3.  Go on notebook 00.

# Appendix A. Triage of the technical review

| **Review point**                                                                                                                       | **Decision**                                                                    | **Where in v2**                                                    |
|----------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|--------------------------------------------------------------------|
| Open with the two-sided failure (hidden delivery, hidden grant)                                                                        | accepted                                                                        | §1, F2                                                             |
| Do not claim four unprecedented contributions; position around authorisation-aware reachability when the exporter can omit records     | accepted                                                                        | §1 claims restated                                                 |
| Raw leaf hashes cannot verify pseudonymised records                                                                                    | accepted, design error in v1                                                    | §3.3 signed projection; pseudonym function removed from the export |
| Bind the request to an expected checkpoint, scope, tokens, policy version                                                              | accepted                                                                        | §3.4, Eq. (8)                                                      |
| Index every dependency: per-version complete lists with counts, merges under every parent, grant map, empty lists                      | accepted; sorted-key gap proofs dropped                                         | §3.3, Eqs. (5), (6)                                                |
| Sort set-valued arrays before canonicalisation                                                                                         | accepted                                                                        | §3.3                                                               |
| Measure one-time projection cost against per-question cost; add the harness-signed witness competitor                                  | accepted                                                                        | M6, B7w                                                            |
| Separate proof rules for violation and clean; frontier check only for clean                                                            | accepted, design error in v1                                                    | §3.6 table, §4.2                                                   |
| Window semantics: deliveries filtered, history followed before lo; certify or include prior history                                    | accepted                                                                        | §3.5, family S6                                                    |
| A covered delivery cannot be proven absent; enumerate and cover                                                                        | accepted, wording error in v1                                                   | §3.6 clean rule                                                    |
| Hidden grant: require the full candidate list                                                                                          | accepted                                                                        | Eq. (6), violation rule                                            |
| Branching: honest violation witness may omit siblings                                                                                  | accepted                                                                        | §3.6                                                               |
| Handoffs absent from Eq. (7); decisive handoff undefined                                                                               | accepted, design error in v1                                                    | §3.1, Eq. (2), M3                                                  |
| Several paths: accept any verified offending path                                                                                      | accepted                                                                        | M3                                                                 |
| Freeze one pilot policy; grants cover one version and recipient; no expiry or revocation                                               | accepted                                                                        | §3.5                                                               |
| Limit scope to recorded dependencies                                                                                                   | accepted                                                                        | §2                                                                 |
| Soundness quantified over exporter messages; honest completion; coverage as set equality; narrow Lemma 1                               | accepted                                                                        | §3.7, Eqs. (13) to (16)                                            |
| Finite logic check as regression fixtures                                                                                              | accepted; reproduced locally                                                    | E0, notebook 00                                                    |
| Token rotation does not stop structural linkage; measure, do not assert                                                                | accepted                                                                        | §3.7, M4, E3                                                       |
| No unsalted content digests; type in keyed input; collision detection                                                                  | accepted                                                                        | §3.1, Eq. (3)                                                      |
| Disclosure: three-valued answers, same auxiliary knowledge, complete search for negatives; inference leakage separately                | accepted                                                                        | M5, M5i                                                            |
| FlipPair is diagnostic; shuffle twins; allow unknown; add an unconditioned cohort; collapse coinciding baselines; numbered placeholder | accepted                                                                        | §5.1, §5.2, B3n                                                    |
| Add complete excerpts (Hartung) and inclusion-only and comparison-facts baselines                                                      | accepted (B8, A1, B7w)                                                          | §6                                                                 |
| Remove the claim that all real proofs differ only in cost; Agentic Witnessing has a signed transcript                                  | accepted                                                                        | B7 row                                                             |
| zk-agent-ifc-audit unverifiable                                                                                                        | declined: github.com/kaikai-cao/zk-agent-ifc-audit exists as code with no paper | §13                                                                |
| Seven tamper cases; immutable snapshot; damaged and rebuilt proofs                                                                     | accepted                                                                        | §5.2, E0, E2                                                       |
| Three-outcome reporting; paired bootstrap by base pair; primary outcome fixed before the main run                                      | accepted                                                                        | §7, §9                                                             |
| Decision before notebooks 07 and 08                                                                                                    | accepted                                                                        | G2 in notebook 06                                                  |
| Early instrumented-workflow study                                                                                                      | accepted in part: after G2, before writing, since it needs model runs           | E7, notebook 09                                                    |
| Call count 3,600; exclude B7; measure prompt lengths first                                                                             | accepted                                                                        | §10                                                                |
| Backward clean proof as a second variant                                                                                               | accepted                                                                        | A4                                                                 |
| EDPB gives no numerical threshold                                                                                                      | no change: it was used as context, not as a threshold                           | §3.7                                                               |
| Replace absolute secrecy by measured reduction                                                                                         | no change needed: v1 already measured minimality                                | §3.7                                                               |
| Suggested title                                                                                                                        | adopted as default                                                              | title                                                              |

# Appendix B. References introduced by the review

| **Reference**                                                                                                                         | **Status**                                        | **Use in the paper**                                                                      |
|---------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------|-------------------------------------------------------------------------------------------|
| Hartung, Secure Audit Logs with Verifiable Excerpts, CT-RSA 2016, ePrint 2016/283, DOI 10.1007/978-3-319-29485-8_11                   | verified                                          | closest prior work on completeness of excerpts; B8                                        |
| Zhu and Chang, ClaimReceipt, arXiv 2609.01992 (NeurIPS 2026 workshop)                                                                 | verified                                          | precedent for sufficiency, coverage and an inconclusive outcome                           |
| Hur, Shin and Min, Staft, DFRWS APAC 2026                                                                                             | verified (programme page); journal DOI not opened | privacy-preserving triage with hash-linking to a sealed raw trace; localisation precedent |
| Song, Ge and Yu, Privacy-preserving reachability query over graphs with result verifiability, Computers and Security 127:103092, 2023 | verified                                          | verifiable reachability under a different trust model                                     |
| Mih and Zhang, AAC Evidence Bundle, draft-mih-zhang-agent-disclosure-bundle (SCITT, individual draft)                                 | verified at revision 00; the review cites 04      | standards activity on selective disclosure of agent evidence                              |
| Xu et al., Where the Evidence Lives, arXiv 2611.20389                                                                                 | not found                                         | do not cite until opened                                                                  |
| Anne et al., When Redaction Breaks Debugging, arXiv 2612.23685                                                                        | not found                                         | do not cite until opened                                                                  |
| Mandal et al. 2015 (label-constrained graph query verification)                                                                       | not found                                         | do not cite until opened                                                                  |
