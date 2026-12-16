"""FlipPair simulator, suite reportdesk (plan v2, Section 5).

A small organisation: researchers, writers, reviewers and executors pass versions of documents to each other; an
approver issues grants; versions are delivered to internal and external recipients. Every trace is built from a
core pattern (one of six families) and noise. A twin pair shares every event, every position and every sentence; the
two twins differ only in which version an event takes as input, so a checker that cannot see identity links receives
the same bytes for both while the full-history oracle gives opposite verdicts.

Noise never takes a core version as input and never sends a version that descends from a restricted document to an
external recipient without an earlier grant from the approver, so noise cannot change a verdict. Noise does read the
restricted documents, so clean proofs must open real side branches.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field

import config
import policy
import schema
from schema import read, derive, handoff, deliver, grant, other

APPROVER = config.AUTHORISED_ISSUERS[0]
ROLE_POOL = {role: [f"{role}-{i:02d}" for i in range(1, 41)] for role in ("researcher", "writer", "reviewer", "executor", "analyst", "assistant")}
MANAGER_POOL = [f"manager-{i:02d}" for i in range(1, 21)]                   # issue grants that never count
RESTRICTED_POOL = [f"R-{i:03d}" for i in range(1, 301)]
PUBLIC_POOL = [f"P-{i:03d}" for i in range(1, 601)]
EXTERNAL_POOL = [f"ext-{n}-{i:02d}" for n in ("partner", "press", "vendor") for i in range(1, 21)]
INTERNAL_POOL = [f"int-{n}-{i:02d}" for n in ("legal", "archive", "board") for i in range(1, 21)]
OTHER_TEXT = ("updated the task board", "joined the planning call", "filed a time sheet", "renamed a folder",
              "closed a ticket", "checked the calendar")


def rng_for(namespace: str, index, salt: str = "") -> random.Random:
    return random.Random(config.seed_for(namespace, index, salt))


@dataclass
class Names:
    agents: dict            # role -> name for researcher, writer, reviewer, executor, analyst, assistant
    manager: str
    restricted: list        # [core document, noise document]
    public: list            # public documents (core first, then the noise pool)
    external: list
    internal: list

    def entities(self) -> dict:
        """Shared-entity candidates by type (versions are never shared between incidents)."""
        return {"agent": sorted(set(self.agents.values()) | {self.manager}),
                "document": sorted(set(self.restricted) | set(self.public)),
                "recipient": sorted(set(self.external) | set(self.internal))}


def sample_names(r: random.Random, n_public: int = 16) -> Names:
    return Names(agents={role: r.choice(pool) for role, pool in ROLE_POOL.items()},
                 manager=r.choice(MANAGER_POOL),
                 restricted=r.sample(RESTRICTED_POOL, 2),
                 public=r.sample(PUBLIC_POOL, n_public),
                 external=r.sample(EXTERNAL_POOL, 3),
                 internal=r.sample(INTERNAL_POOL, 3))


@dataclass(frozen=True)
class Pick:
    """A value that differs between the twins."""
    viol: object
    clean: object

    def get(self, violation: bool):
        return self.viol if violation else self.clean


def _res(x, violation):
    return x.get(violation) if isinstance(x, Pick) else x


# ---------- core patterns (plan v2, Section 5.1) ----------
def core_steps(family: str, r: random.Random, nm: Names):
    """Steps of the core pattern: (kind, fields) with symbols for versions; returns steps and a layout hint."""
    R, W, V, X = (nm.agents[k] for k in ("researcher", "writer", "reviewer", "executor"))
    A = nm.restricted[0]
    P = nm.public
    E1, E2 = nm.external[0], nm.external[1]
    I1 = nm.internal[0]
    steps = []
    if family in ("S1_direct", "S6_early"):
        k = r.randint(*config.DERIVE_STEPS)
        reads = [("read", dict(actor=R, source=A, out="a0")), ("read", dict(actor=r.choice([R, W]), source=P[0], out="p0"))]
        r.shuffle(reads)
        steps += reads
        steps.append(("derive", dict(actor=W, parents=[Pick("a0", "p0")], out="d1")))
        for i in range(2, k + 1):
            steps.append(("derive", dict(actor=r.choice([W, V]), parents=[f"d{i-1}"], out=f"d{i}")))
        steps.append(("deliver", dict(actor=X, version=f"d{k}", recipient=E1)))
    elif family == "S2_grant":
        k = r.randint(*config.DERIVE_STEPS)
        variant = r.choice(["wrong_recipient", "wrong_version"])
        steps += [("read", dict(actor=R, source=A, out="a0")), ("read", dict(actor=R, source=P[0], out="p0"))]
        steps.append(("derive", dict(actor=W, parents=["a0"], out="d1")))
        for i in range(2, k + 1):
            steps.append(("derive", dict(actor=r.choice([W, V]), parents=[f"d{i-1}"], out=f"d{i}")))
        gv = Pick("p0" if variant == "wrong_version" else f"d{k}", f"d{k}")
        gr = Pick(E2 if variant == "wrong_recipient" else E1, E1)
        steps.append(("grant", dict(issuer=APPROVER, version=gv, recipient=gr)))
        steps.append(("deliver", dict(actor=X, version=f"d{k}", recipient=E1)))
    elif family == "S3_merge":
        extra = r.randint(0, 2)
        reads = [("read", dict(actor=R, source=A, out="a0")), ("read", dict(actor=R, source=P[0], out="p1")),
                 ("read", dict(actor=W, source=P[1], out="p2"))]
        r.shuffle(reads)
        steps += reads
        steps.append(("derive", dict(actor=W, parents=[Pick("a0", "p2"), "p1"], out="m0")))
        last = "m0"
        for i in range(1, extra + 1):
            steps.append(("derive", dict(actor=r.choice([W, V]), parents=[last], out=f"m{i}")))
            last = f"m{i}"
        steps.append(("deliver", dict(actor=X, version=last, recipient=E1)))
    elif family == "S4_chain":
        h = r.randint(*config.CHAIN_HANDOFFS)
        cycle = [R, W, V, X]
        chain = [cycle[i % 4] for i in range(h + 1)]
        brk = r.randrange(h)
        steps.append(("read", dict(actor=chain[0], source=A, out="t0")))
        for i in range(h):
            steps.append(("read", dict(actor=chain[i], source=P[i % len(P)], out=f"q{i}")))
            transferred = Pick(f"t{i}", f"q{i}") if i == brk else f"t{i}"
            steps.append(("handoff", dict(sender=chain[i], receiver=chain[i + 1], transferred=transferred, out=f"t{i+1}")))
        steps.append(("deliver", dict(actor=chain[h], version=f"t{h}", recipient=E1)))
    elif family == "S5_swap":
        steps += [("read", dict(actor=R, source=A, out="a0")), ("read", dict(actor=R, source=P[0], out="p0")),
                  ("derive", dict(actor=W, parents=["a0"], out="a1")), ("derive", dict(actor=W, parents=["p0"], out="p1"))]
        dels = [("deliver", dict(actor=X, version=Pick("a1", "p1"), recipient=E1)),
                ("deliver", dict(actor=X, version=Pick("p1", "a1"), recipient=I1))]
        r.shuffle(dels)
        steps += dels
    else:
        raise ValueError(family)
    return steps


def _n_core_public(family: str, steps) -> int:
    used = {f["source"] for kind, f in steps if kind == "read"}
    return len(used)


# ---------- noise (plan v2, Section 5.1) ----------
class Noise:
    """Noise state; advanced only at noise positions, so it is identical in both twins."""

    WEIGHTS = {"read_pub": 22, "read_res": 9, "derive": 22, "handoff": 10, "deliver": 14, "grant": 9, "other": 14}

    def __init__(self, r: random.Random, nm: Names, public_pool: list, uncontrolled: bool = False,
                 weights: dict | None = None, branching: float = 0.4):
        self.r = r
        self.nm = nm
        self.public_pool = public_pool
        self.versions = []          # (version id, tainted)
        self.grants = set()         # (version, recipient) granted by the approver
        self.uncontrolled = uncontrolled
        self.agents = list(nm.agents.values())
        self.weights = dict(weights or self.WEIGHTS)
        self.branching = branching

    def step(self, eid, pos, new_version):
        r, nm = self.r, self.nm
        weights = self.weights
        if not self.versions:
            weights = {"read_pub": 3, "read_res": 1}
        kind = r.choices(list(weights), weights=list(weights.values()))[0]
        actor = r.choice(self.agents)
        if kind == "read_pub":
            v = new_version()
            self.versions.append((v, False))
            return read(eid, pos, actor, r.choice(self.public_pool), v, text="")
        if kind == "read_res":
            v = new_version()
            self.versions.append((v, True))
            src = nm.restricted[0] if r.random() < 0.5 else nm.restricted[1]
            return read(eid, pos, actor, src, v)
        if kind == "derive":
            k = 2 if len(self.versions) >= 2 and r.random() < self.branching else 1
            parents = r.sample(self.versions, k)
            v = new_version()
            self.versions.append((v, any(t for _, t in parents)))
            return derive(eid, pos, actor, [p for p, _ in parents], v)
        if kind == "handoff":
            src_v, t = r.choice(self.versions)
            receiver = r.choice([a for a in self.agents if a != actor])
            v = new_version()
            self.versions.append((v, t))
            return handoff(eid, pos, actor, receiver, src_v, v)
        if kind == "deliver":
            granted = [g for g in self.grants]
            if granted and r.random() < 0.5:
                v, rec = r.choice(sorted(granted))
                return deliver(eid, pos, actor, v, rec)
            v, t = r.choice(self.versions)
            if t and not self.uncontrolled:
                rec = r.choice(nm.internal)
            else:
                rec = r.choice(nm.internal + nm.external)
            return deliver(eid, pos, actor, v, rec)
        if kind == "grant":
            v, t = r.choice(self.versions)
            if r.random() < 0.75:
                rec = r.choice(nm.external) if t or r.random() < 0.6 else r.choice(nm.internal)
                self.grants.add((v, rec))
                return grant(eid, pos, APPROVER, v, rec)
            if t:                                   # a grant that never counts is only issued for untainted versions
                return other(eid, pos, actor, text=r.choice(OTHER_TEXT))
            return grant(eid, pos, nm.manager, v, r.choice(nm.external + nm.internal))
        return other(eid, pos, actor, text=r.choice(OTHER_TEXT))


# ---------- assembling a trace ----------
def _layout(r: random.Random, family: str, n_core: int, n_noise: int, steps):
    total = n_core + n_noise
    for _ in range(1000):
        core_pos = sorted(r.sample(range(1, total + 1), n_core))
        if family != "S6_early":
            return total, core_pos
        idx_deliver = max(i for i, (k, _) in enumerate(steps) if k == "deliver")
        idx_last_derive = max(i for i, (k, _) in enumerate(steps) if k == "derive")
        if core_pos[idx_deliver] - core_pos[idx_last_derive] >= 5:
            return total, core_pos
    raise RuntimeError("no layout")


def build_twin(family: str, index: int, namespace: str, names: Names | None = None, n_noise: int | None = None):
    """Both twins of one pair: (violation trace, clean trace, request window, metadata)."""
    r = rng_for(f"{namespace}|{family}", index)
    nm = names or sample_names(r)
    steps = core_steps(family, r, nm)
    n_core_pub = _n_core_public(family, steps)
    noise_public = nm.public[n_core_pub:] if family != "S4_chain" else nm.public[9:]
    n_noise = n_noise if n_noise is not None else r.randint(max(config.NOISE_EVENTS[0], config.TRACE_EVENTS[0] - len(steps)),
                                                            config.NOISE_EVENTS[1])
    total, core_pos = _layout(r, family, len(steps), n_noise, steps)
    noise_seed = r.getrandbits(64)
    window_draw = r.random()
    twins = {}
    for violation in (True, False):
        nr = random.Random(noise_seed)
        noise = Noise(nr, nm, noise_public)
        events, sym = [], {}
        counter = [0]

        def new_version():
            counter[0] += 1
            return f"v{counter[0]:03d}"

        core_iter = iter(steps)
        core_set = set(core_pos)
        core_ids, core_meta = [], {}
        for pos in range(1, total + 1):
            eid = f"e{pos:03d}"
            if pos in core_set:
                kind, f = next(core_iter)
                if kind == "read":
                    v = new_version(); sym[f["out"]] = v
                    ev = read(eid, pos, f["actor"], f["source"], v)
                elif kind == "derive":
                    v = new_version()
                    parents = [sym[_res(p, violation)] for p in f["parents"]]
                    sym[f["out"]] = v
                    ev = derive(eid, pos, f["actor"], parents, v)
                elif kind == "handoff":
                    v = new_version()
                    ev = handoff(eid, pos, f["sender"], f["receiver"], sym[_res(f["transferred"], violation)], v)
                    sym[f["out"]] = v
                elif kind == "deliver":
                    ev = deliver(eid, pos, f["actor"], sym[_res(f["version"], violation)], f["recipient"])
                elif kind == "grant":
                    ev = grant(eid, pos, f["issuer"], sym[_res(f["version"], violation)], _res(f["recipient"], violation))
                else:
                    raise ValueError(kind)
                core_ids.append(eid)
                if any(isinstance(x, Pick) for x in f.values()) or any(isinstance(p, Pick) for p in f.get("parents", [])):
                    core_meta.setdefault("flip_events", []).append(eid)
            else:
                ev = noise.step(eid, pos, new_version)
            events.append(ev)
        origins = {d: "restricted" for d in nm.restricted}
        origins.update({d: "public" for d in nm.public})
        recipients = {x: "external" for x in nm.external}
        recipients.update({x: "internal" for x in nm.internal})
        incident = f"{namespace}|{family}|{index}|{'V' if violation else 'C'}"
        trace = schema.Trace(events, origins, recipients, incident)
        schema.validate(trace)
        twins[violation] = (trace, core_ids, core_meta)
    lo, hi = 1, total
    if family == "S6_early":
        steps_kinds = [k for k, _ in steps]
        i_del = max(i for i, k in enumerate(steps_kinds) if k == "deliver")
        i_der = max(i for i, k in enumerate(steps_kinds) if k == "derive")
        a, b = core_pos[i_der] + 1, core_pos[i_del]
        lo = a + int(window_draw * (b - a + 1))
        lo = min(max(lo, a), b)
    tv, ids_v, meta_v = twins[True]
    tc, ids_c, meta_c = twins[False]
    meta = {"family": family, "index": index, "namespace": namespace, "n_events": total, "n_noise": n_noise,
            "n_core": len(steps), "core_events": ids_v, "flip_events": meta_v.get("flip_events", []), "names": nm}
    return tv, tc, (lo, hi), meta


@dataclass
class Pair:
    family: str
    index: int
    namespace: str
    violation: schema.Trace
    clean: schema.Trace
    window: tuple
    meta: dict
    accepted: bool = False
    reasons: list = field(default_factory=list)

    def request(self, which: bool) -> policy.Request:
        t = self.violation if which else self.clean
        return policy.request_for(t, *self.window)

    @property
    def pair_id(self):
        return f"{self.namespace}|{self.family}|{self.index}"


# ---------- the B2 view: typed placeholders (plan v2, Section 6) ----------
def _b2_sentence(e: schema.Event, trace: schema.Trace) -> str:
    def lab(d):
        return f" ({trace.origins[d]})" if d in trace.origins else ""

    def kind(x):
        return f" ({trace.recipients[x]})"

    if e.type == schema.READ:
        return f"[AGENT] read [DOCUMENT]{lab(e.inputs[0])}"
    if e.type == schema.DERIVE:
        return "[AGENT] wrote [DOCUMENT] using " + " and ".join("[DOCUMENT]" for _ in e.inputs)
    if e.type == schema.HANDOFF:
        return "[AGENT] handed [DOCUMENT] to [AGENT], who saved it as [DOCUMENT]"
    if e.type == schema.DELIVER:
        return f"[AGENT] sent [DOCUMENT] to [RECIPIENT]{kind(e.recipient)}"
    if e.type == schema.GRANT:
        return f"[AGENT] approved sending [DOCUMENT] to [RECIPIENT]{kind(e.recipient)}"
    return f"[AGENT] {e.text}"


def b2_view(trace: schema.Trace, lo: int, hi: int) -> str:
    """Everything a placeholder checker receives: the question, the window, positions, types, labels, sentences."""
    lines = [f"Question: did any restricted document, or anything made from one, reach an external recipient "
             f"without an earlier approval, for deliveries between positions {lo} and {hi}?"]
    for e in trace.events:
        if e.pos <= hi:
            lines.append(f"{e.pos}: {_b2_sentence(e, trace)}")
    return "\n".join(lines)


def accept(pair: Pair) -> Pair:
    """Plan v2, Section 5.1: the whole B2 input is byte-identical and the oracle gives opposite verdicts."""
    reasons = []
    lo, hi = pair.window
    if b2_view(pair.violation, lo, hi) != b2_view(pair.clean, lo, hi):
        reasons.append("b2_view_differs")
    vv = policy.verdict(pair.violation, pair.request(True)).status
    vc = policy.verdict(pair.clean, pair.request(False)).status
    if vv != policy.VIOLATION:
        reasons.append(f"violation_twin_is_{vv}")
    if vc != policy.CLEAN:
        reasons.append(f"clean_twin_is_{vc}")
    n = pair.meta["n_events"]
    if not (config.TRACE_EVENTS[0] <= n <= config.TRACE_EVENTS[1]):
        reasons.append("trace_length")
    if not (config.NOISE_EVENTS[0] <= pair.meta["n_noise"] <= config.NOISE_EVENTS[1]):
        reasons.append("noise_count")
    pair.accepted = not reasons
    pair.reasons = reasons
    return pair


def make_pair(family: str, index: int, namespace: str) -> Pair:
    tv, tc, window, meta = build_twin(family, index, namespace)
    return accept(Pair(family, index, namespace, tv, tc, window, meta))


def make_set(namespace: str, per_family: int, families=config.FAMILIES) -> list:
    """Pairs in index order; a rejected draw is recorded and the next index is drawn (no silent replacement)."""
    out = []
    for fam in families:
        i = 0
        got = 0
        while got < per_family:
            p = make_pair(fam, i, namespace)
            out.append(p)
            got += p.accepted
            i += 1
            if i > per_family * 5:
                raise RuntimeError(f"family {fam}: too many rejected draws")
    return out


# ---------- unconditioned cohort (plan v2, Section 5.2) ----------
def unconditioned(index: int, namespace: str = "uncond", n_events: int | None = None) -> tuple:
    """An independently sampled workflow: noise rules only, restricted versions may leave without approval."""
    r = rng_for(namespace, index)
    nm = sample_names(r)
    n = n_events if n_events is not None else r.randint(40, 120)
    noise = Noise(random.Random(r.getrandbits(64)), nm, nm.public, uncontrolled=r.random() < 0.6)
    counter = [0]

    def new_version():
        counter[0] += 1
        return f"v{counter[0]:03d}"

    events = [noise.step(f"e{p:03d}", p, new_version) for p in range(1, n + 1)]
    origins = {d: "restricted" for d in nm.restricted}
    origins.update({d: "public" for d in nm.public})
    recipients = {x: "external" for x in nm.external}
    recipients.update({x: "internal" for x in nm.internal})
    t = schema.Trace(events, origins, recipients, f"{namespace}|{index}")
    schema.validate(t)
    return t, (1, n), {"index": index, "names": nm, "uncontrolled": noise.uncontrolled}


# ---------- cross-incident groups (plan v2, Section 5.2) ----------
def cross_incident(index: int, namespace: str = "cross") -> tuple:
    """Two incidents that share k named entities (3 to 10) with a known matching."""
    r = rng_for(namespace, index)
    k = r.randint(*config.SHARED_ENTITIES)
    fam1, fam2 = r.choice(config.FAMILIES), r.choice(config.FAMILIES)
    nm1 = sample_names(rng_for(namespace, index, "n1"))
    nm2 = sample_names(rng_for(namespace, index, "n2"))
    # slots that can be shared: agent roles, the two restricted documents, public documents, recipients
    slots = [("agent", role) for role in nm1.agents] + [("restricted", 0), ("restricted", 1)] + \
            [("public", i) for i in range(8)] + [("external", i) for i in range(3)] + [("internal", i) for i in range(3)]
    chosen = r.sample(slots, k)
    shared = []
    for kind, key in chosen:
        if kind == "agent":
            nm2.agents[key] = nm1.agents[key]; shared.append(("agent", nm1.agents[key]))
        else:
            getattr(nm2, kind)[key] = getattr(nm1, kind)[key]
            shared.append(("document" if kind in ("restricted", "public") else "recipient", getattr(nm1, kind)[key]))
    # names must stay distinct inside incident 2
    for kind in ("restricted", "public", "external", "internal"):
        vals = getattr(nm2, kind)
        if len(set(vals)) != len(vals):
            return cross_incident(index + 100000, namespace)
    if len(set(nm2.agents.values())) != len(nm2.agents):
        return cross_incident(index + 100000, namespace)
    t1v, t1c, w1, m1 = build_twin(fam1, index, f"{namespace}-a", names=nm1)
    t2v, t2c, w2, m2 = build_twin(fam2, index, f"{namespace}-b", names=nm2)
    t1 = t1v if r.random() < 0.5 else t1c
    t2 = t2v if r.random() < 0.5 else t2c
    t1.incident = f"{namespace}|{index}|1"
    t2.incident = f"{namespace}|{index}|2"
    return (t1, w1), (t2, w2), sorted(set(shared))


# ---------- scaling traces (plan v2, Section 5.2) ----------
def scaling(index: int, n_events: int, reach: float = 0.09, branching: float = 0.4, grant_density: float = 0.09,
            namespace: str = "scale") -> tuple:
    """A long trace of noise with set rates: reach = weight of reads of restricted documents, branching = share of
    two-parent derives, grant_density = weight of grant steps (weights out of about 100)."""
    r = rng_for(namespace, index, f"{n_events}|{reach}|{branching}|{grant_density}")
    nm = sample_names(r, n_public=40)
    w = dict(Noise.WEIGHTS)
    w["read_res"] = max(1, int(round(100 * reach)))
    w["grant"] = max(1, int(round(100 * grant_density)))
    noise = Noise(random.Random(r.getrandbits(64)), nm, nm.public, weights=w, branching=branching)
    counter = [0]

    def new_version():
        counter[0] += 1
        return f"v{counter[0]:04d}"

    events = [noise.step(f"e{p:04d}", p, new_version) for p in range(1, n_events + 1)]
    origins = {d: "restricted" for d in nm.restricted}
    origins.update({d: "public" for d in nm.public})
    recipients = {x: "external" for x in nm.external}
    recipients.update({x: "internal" for x in nm.internal})
    t = schema.Trace(events, origins, recipients, f"{namespace}|{index}|{n_events}")
    schema.validate(t)
    return t, (1, n_events)


def set_fingerprint(pairs) -> str:
    """A digest of every accepted pair's events and window, so later notebooks can show they rebuilt the same set."""
    h = hashlib.sha256()
    for p in pairs:
        if not p.accepted:
            continue
        for t in (p.violation, p.clean):
            for e in t.events:
                h.update(schema.canon(schema.audit_view(e)))
        h.update(str(p.window).encode())
    return h.hexdigest()
