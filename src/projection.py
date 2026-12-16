"""The signed incident projection made once by the harness (plan v2, Section 3.3, Eqs. 3 to 7).

Every identifier is replaced by an incident token (HMAC of its type and value under a key that exists only for the
incident), every event is reduced to its audit fields and hashed under canonical JSON, the events form one Merkle
tree, and complete per-key lists are committed under a second Merkle tree: outgoing events of every artifact,
candidate grants of every (artifact, recipient) pair, the creating event of every artifact, deliveries to every
recipient, and every event that mentions an artifact (the per-artifact categories of the complete-excerpt
baseline). One signed manifest binds both roots, the counts, the snapshot position and the versions.

The Merkle trees follow RFC 6962 / RFC 9162: leaf hash H(0x00 || data), node hash H(0x01 || left || right), audit
paths for inclusion.
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

import config
import schema

H = lambda b: hashlib.sha256(b).digest()
EMPTY_ROOT = H(b"")
LIST_KINDS = ("out", "grant", "create", "sink", "cat")


# ---------- Merkle tree (RFC 6962, Section 2.1) ----------
def leaf_hash(data: bytes) -> bytes:
    return H(b"\x00" + data)


def node_hash(left: bytes, right: bytes) -> bytes:
    return H(b"\x01" + left + right)


def _split(n: int) -> int:
    k = 1
    while k * 2 < n:
        k *= 2
    return k


class MerkleTree:
    def __init__(self, leaves_data):
        self.leaves = [leaf_hash(d) for d in leaves_data]
        self.n = len(self.leaves)
        self._cache = {}
        self.root = self._mth(0, self.n)

    def _mth(self, a: int, b: int) -> bytes:
        if (a, b) in self._cache:
            return self._cache[(a, b)]
        n = b - a
        if n == 0:
            h = EMPTY_ROOT
        elif n == 1:
            h = self.leaves[a]
        else:
            k = _split(n)
            h = node_hash(self._mth(a, a + k), self._mth(a + k, b))
        self._cache[(a, b)] = h
        return h

    def path(self, m: int) -> list:
        """PATH(m, D[0:n]) of RFC 6962, Section 2.1.1."""
        def rec(m, a, b):
            n = b - a
            if n <= 1:
                return []
            k = _split(n)
            if m < k:
                return rec(m, a, a + k) + [self._mth(a + k, b)]
            return rec(m - k, a + k, b) + [self._mth(a, a + k)]
        assert 0 <= m < self.n
        return rec(m, 0, self.n)


def verify_inclusion(leaf_data: bytes, index: int, size: int, path: list, root: bytes) -> bool:
    """RFC 9162, Section 2.1.3.2."""
    if index >= size or index < 0:
        return False
    fn, sn = index, size - 1
    r = leaf_hash(leaf_data)
    for p in path:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            r = node_hash(p, r)
            if not fn & 1:
                while fn and not fn & 1:
                    fn >>= 1
                    sn >>= 1
        else:
            r = node_hash(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == root


def list_root(entries) -> bytes:
    return MerkleTree([schema.canon(e) for e in entries]).root


# ---------- keys and tokens (Eq. 3) ----------
class Harness:
    """The trusted harness: holds the master secret, the incident keys and the signing key."""

    def __init__(self, master: bytes = b"sliceseal-master-secret", signing_seed: bytes = b"sliceseal-harness-signing-key"):
        self.master = master
        self._sk = Ed25519PrivateKey.from_private_bytes(H(signing_seed))
        self.pk = self._sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        self.key_id = hashlib.sha256(self.pk).hexdigest()[:16]

    def incident_key(self, incident: str) -> bytes:
        return hmac.new(self.master, b"incident-key|" + incident.encode(), hashlib.sha256).digest()

    def global_key(self) -> bytes:
        return hmac.new(self.master, b"global-key", hashlib.sha256).digest()

    def incident_label(self, incident: str) -> str:
        return hmac.new(self.master, b"incident-label|" + incident.encode(), hashlib.sha256).hexdigest()[:16]

    def sign(self, data: bytes) -> bytes:
        return self._sk.sign(data)


def verify_signature(pk: bytes, data: bytes, sig: bytes) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(pk).verify(sig, data)
        return True
    except Exception:
        return False


class Tokens:
    def __init__(self, key: bytes):
        self.key = key
        self.fwd, self.rev = {}, {}

    def __call__(self, kind: str, value):
        if value is None:
            return None
        k = (kind, value)
        if k in self.fwd:
            return self.fwd[k]
        t = hmac.new(self.key, f"{kind}|{value}".encode(), hashlib.sha256).hexdigest()[:config.TOKEN_BITS // 4]
        if t in self.rev and self.rev[t] != k:
            raise ValueError(f"token collision between {self.rev[t]} and {k}")
        self.fwd[k] = t
        self.rev[t] = k
        return t


def project_event(e: schema.Event, tok: Tokens) -> dict:
    return {"id": tok("event", e.id), "pos": e.pos, "type": e.type, "actor": tok("agent", e.actor),
            "inputs": sorted(tok("artifact", u) for u in e.inputs), "output": tok("artifact", e.output),
            "sender": tok("agent", e.sender), "receiver": tok("agent", e.receiver),
            "transferred": tok("artifact", e.transferred), "version": tok("artifact", e.version),
            "recipient": tok("recipient", e.recipient), "issuer": tok("agent", e.issuer)}


def event_digest(pe: dict) -> str:
    return hashlib.sha256(schema.canon(pe)).hexdigest()


def roles_of(pe: dict):
    """(list key, role) pairs for one projected event: which committed lists it belongs to."""
    out = []
    t = pe["type"]
    if t in (schema.READ, schema.DERIVE):
        for u in pe["inputs"]:
            out += [(("out", u), "input"), (("cat", u), "input")]
        out += [(("create", pe["output"]), "create"), (("cat", pe["output"]), "create")]
    elif t == schema.HANDOFF:
        out += [(("out", pe["transferred"]), "transfer"), (("cat", pe["transferred"]), "transfer"),
                (("create", pe["output"]), "create"), (("cat", pe["output"]), "create")]
    elif t == schema.DELIVER:
        out += [(("out", pe["version"]), "deliver"), (("cat", pe["version"]), "deliver"),
                (("sink", pe["recipient"]), "deliver")]
    elif t == schema.GRANT:
        out += [(("grant", pe["version"], pe["recipient"]), "grant"), (("cat", pe["version"]), "grant")]
    return out


@dataclass
class Projection:
    incident: str
    label: str
    tok: Tokens
    events: list                 # projected events in position order
    real_ids: list               # the harness's own record of the real event ids (never exported)
    digests: list
    tree: MerkleTree
    lists: dict                  # key tuple -> list of entries
    commit_keys: list            # keys in committed order
    commit_tree: MerkleTree
    manifest: dict
    signature: bytes
    index_of: dict = field(default_factory=dict)       # event token -> index
    commit_index: dict = field(default_factory=dict)   # key -> position in the commitment tree

    @property
    def manifest_digest(self) -> str:
        return hashlib.sha256(schema.canon(self.manifest)).hexdigest()

    def commit_leaf(self, key) -> dict:
        entries = self.lists[key]
        return {"k": list(key), "n": len(entries), "r": list_root(entries).hex()}


def project(harness: Harness, trace: schema.Trace, snapshot: int | None = None, key: bytes | None = None) -> Projection:
    """Algorithm 1 (plan v2, Section 4.1): the signed incident projection, made once per incident."""
    snapshot = snapshot if snapshot is not None else max(e.pos for e in trace.events)
    tok = Tokens(key if key is not None else harness.incident_key(trace.incident))
    evs = [e for e in trace.events if e.pos <= snapshot]
    projected = [project_event(e, tok) for e in evs]
    digests = [event_digest(pe) for pe in projected]
    tree = MerkleTree([schema.canon(pe) for pe in projected])
    artifacts = set(trace.origins) | {e.output for e in evs if e.output}
    art_t = sorted(tok("artifact", a) for a in artifacts)
    rec_t = sorted(tok("recipient", r) for r in trace.recipients)
    lists = {}
    for a in art_t:
        lists[("out", a)] = []
        lists[("create", a)] = []
        lists[("cat", a)] = []
        for r in rec_t:
            lists[("grant", a, r)] = []
    for r in rec_t:
        lists[("sink", r)] = []
    for pe, d in zip(projected, digests):
        for key_, role in roles_of(pe):
            entry = {"e": pe["id"], "role": role, "pos": pe["pos"], "d": d}
            lst = lists.setdefault(key_, [])
            if not lst or lst[-1]["e"] != pe["id"] or lst[-1]["role"] != role:
                lst.append(entry)
    commit_keys = sorted(lists, key=lambda k: schema.canon(list(k)))
    leaves = []
    for k in commit_keys:
        entries = lists[k]
        leaves.append(schema.canon({"k": list(k), "n": len(entries), "r": list_root(entries).hex()}))
    commit_tree = MerkleTree(leaves)
    label = harness.incident_label(trace.incident)
    manifest = {"incident": label, "snapshot": snapshot, "epochs": [[evs[0].pos if evs else 0, snapshot]],
                "n_events": len(projected), "rho_e": tree.root.hex(), "n_commit": len(commit_keys),
                "rho_c": commit_tree.root.hex(), "key_id": harness.key_id, "schema_version": config.SCHEMA_VERSION,
                "policy_version": config.POLICY_VERSION}
    sig = harness.sign(schema.canon(manifest))
    proj = Projection(trace.incident, label, tok, projected, [e.id for e in evs], digests, tree, lists, commit_keys,
                      commit_tree, manifest, sig)
    proj.index_of = {pe["id"]: i for i, pe in enumerate(projected)}
    proj.commit_index = {k: i for i, k in enumerate(commit_keys)}
    return proj


def token_request(proj: Projection, req, harness_tokens: Tokens | None = None) -> dict:
    """Eq. 8: the request as the auditor receives it from a channel the exporter does not control."""
    tok = harness_tokens or proj.tok
    return {"manifest_digest": proj.manifest_digest,
            "src": sorted(tok("artifact", s) for s in req.src),
            "snk": sorted(tok("recipient", r) for r in req.snk),
            "authorised": sorted(tok("agent", a) for a in req.authorised),
            "lo": req.lo, "hi": req.hi, "policy_version": req.policy_version}


def decoded_trace(proj: Projection, events=None) -> schema.Trace:
    """The projection read back as a trace over tokens (used by exporters and baselines, never by the verifier)."""
    evs = []
    for pe in (events if events is not None else proj.events):
        evs.append(schema.Event(pe["id"], pe["pos"], pe["type"], pe["actor"], inputs=tuple(pe["inputs"]),
                                output=pe["output"], sender=pe["sender"], receiver=pe["receiver"],
                                transferred=pe["transferred"], version=pe["version"], recipient=pe["recipient"],
                                issuer=pe["issuer"]))
    return schema.Trace(evs, {}, {}, proj.label)
