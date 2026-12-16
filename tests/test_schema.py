import pytest

import schema
from schema import read, derive, handoff, deliver, grant

ORIGINS = {"docA": "restricted", "docP": "public"}
RECIPIENTS = {"ext1": "external", "int1": "internal"}


def _trace(events):
    t = schema.Trace(list(events), dict(ORIGINS), dict(RECIPIENTS))
    schema.validate(t)
    return t


def test_edges_follow_inputs_outputs_and_transfers():
    t = _trace([read("e1", 1, "r", "docA", "v1"), handoff("h1", 2, "r", "w", "v1", "v2"),
                derive("e2", 3, "w", ["v2", "docP"], "v3"), deliver("e3", 4, "x", "v3", "ext1")])
    assert schema.edges(t) == [("docA", "v1", "e1"), ("v1", "v2", "h1"), ("docP", "v3", "e2"), ("v2", "v3", "e2")]
    assert t.sources() == frozenset({"docA"}) and t.sinks() == frozenset({"ext1"})


def test_reused_version_identifier_is_rejected():
    with pytest.raises(ValueError):
        _trace([read("e1", 1, "r", "docA", "v1"), read("e2", 2, "r", "docP", "v1")])


def test_time_rule_and_unknown_inputs():
    with pytest.raises(ValueError):
        _trace([read("e1", 2, "r", "docA", "v1"), derive("e2", 1, "w", ["v1"], "v2")])
    with pytest.raises(ValueError):
        _trace([derive("e2", 1, "w", ["v9"], "v2")])
    with pytest.raises(ValueError):
        _trace([read("e1", 1, "r", "docA", "v1"), deliver("e3", 2, "x", "v1", "nobody")])


def test_canonical_json_sorts_sets_and_drops_text():
    a = derive("e2", 3, "w", ["v2", "v1"], "v3", text="one")
    b = derive("e2", 3, "w", ["v1", "v2"], "v3", text="two")
    assert schema.canon(schema.audit_view(a)) == schema.canon(schema.audit_view(b))
    assert schema.digest(a) == schema.digest(b)
    assert b"text" not in schema.canon(schema.audit_view(a))
    assert schema.canon({"b": {1, 3, 2}, "a": [3, 1]}) == b'{"a":[3,1],"b":[1,2,3]}'


def test_grant_needs_issuer_and_known_recipient():
    with pytest.raises(ValueError):
        _trace([read("e1", 1, "r", "docA", "v1"), schema.Event("g", 2, "grant", "ap", version="v1", recipient="ext1")])
    _trace([read("e1", 1, "r", "docA", "v1"), grant("g", 2, "ap", "v1", "ext1")])
