import collections

import config
import policy
import schema
import simulator


def test_dev_pairs_are_twins_with_opposite_verdicts():
    pairs = simulator.make_set("test", 3)
    acc = [p for p in pairs if p.accepted]
    assert collections.Counter(p.family for p in acc) == {f: 3 for f in config.FAMILIES}
    for p in acc:
        lo, hi = p.window
        assert simulator.b2_view(p.violation, lo, hi) == simulator.b2_view(p.clean, lo, hi)
        assert policy.verdict(p.violation, p.request(True)).status == policy.VIOLATION
        assert policy.verdict(p.clean, p.request(False)).status == policy.CLEAN
        assert [e.pos for e in p.violation.events] == [e.pos for e in p.clean.events]
        assert [e.type for e in p.violation.events] == [e.type for e in p.clean.events]


def test_generation_is_deterministic():
    a = simulator.make_set("det", 2)
    b = simulator.make_set("det", 2)
    assert simulator.set_fingerprint(a) == simulator.set_fingerprint(b)
    assert simulator.set_fingerprint(a) != simulator.set_fingerprint(simulator.make_set("det2", 2))


def test_noise_never_flips_and_twins_differ_only_in_links():
    for fam in config.FAMILIES:
        p = simulator.make_pair(fam, 0, "links")
        diff = [(a.id) for a, b in zip(p.violation.events, p.clean.events) if a != b]
        assert diff and set(diff) <= set(p.meta["flip_events"])


def test_early_window_starts_after_the_derivation():
    p = simulator.make_pair("S6_early", 1, "early")
    lo, hi = p.window
    core = [e for e in p.violation.events if e.id in p.meta["core_events"]]
    last_derive = max(e.pos for e in core if e.type == schema.DERIVE)
    assert lo > last_derive


def test_other_generators():
    t, w, m = simulator.unconditioned(3)
    schema.validate(t)
    (a, wa), (b, wb), shared = simulator.cross_incident(2)
    assert config.SHARED_ENTITIES[0] <= len(shared) <= config.SHARED_ENTITIES[1]
    names_a = {x for e in a.events for x in (e.actor, e.recipient, *e.inputs) if x}
    names_b = {x for e in b.events for x in (e.actor, e.recipient, *e.inputs) if x}
    assert {n for _, n in shared} <= set(a.origins) | set(a.recipients) | names_a | set(b.origins) | names_b
    t, w = simulator.scaling(0, 1000)
    assert len(t.events) == 1000
