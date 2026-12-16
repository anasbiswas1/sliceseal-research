import os

import fixtures
import projection as pj
import schema


def test_merkle_inclusion_all_sizes():
    for n in range(1, 34):
        data = [os.urandom(6) for _ in range(n)]
        t = pj.MerkleTree(data)
        for m in range(n):
            assert pj.verify_inclusion(data[m], m, n, t.path(m), t.root)
            assert not pj.verify_inclusion(data[m] + b"!", m, n, t.path(m), t.root)
            assert not pj.verify_inclusion(data[m], m + n, n, t.path(m), t.root)


def test_tokens_are_incident_scoped_and_typed():
    h = pj.Harness()
    a = pj.Tokens(h.incident_key("one"))
    b = pj.Tokens(h.incident_key("two"))
    assert a("agent", "writer-01") != b("agent", "writer-01")
    assert a("agent", "x") != a("artifact", "x")
    assert len(a("agent", "x")) == 32


def test_projection_signs_and_hides_text():
    h = pj.Harness()
    f = fixtures.all_fixtures()[12]
    proj = pj.project(h, f.trace, snapshot=f.request.hi)
    assert pj.verify_signature(h.pk, schema.canon(proj.manifest), proj.signature)
    assert not pj.verify_signature(h.pk, schema.canon({**proj.manifest, "n_events": 0}), proj.signature)
    blob = schema.canon(proj.events)
    for e in f.trace.events:
        assert e.id.encode() not in blob or len(e.id) < 3
    assert "incident" in proj.manifest and "fixture" not in proj.manifest["incident"]
    for k in proj.lists:
        if k[0] == "out":
            assert proj.commit_leaf(k)["n"] == len(proj.lists[k])
