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
