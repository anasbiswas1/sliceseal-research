import fixtures
import policy
import schema
from schema import read, derive, deliver, grant


def test_every_fixture_matches_its_label():
    rows = fixtures.check_oracle()
    bad = [r for r in rows if not r["ok"]]
    assert not bad, bad
    assert len(rows) == 15


def test_grant_timing_and_recipient_binding():
    t = schema.Trace([read("e1", 1, "r", "docA", "v1"), grant("g1", 2, "approver", "v1", "int1"),
                      deliver("e3", 3, "x", "v1", "ext1"), grant("g2", 4, "approver", "v1", "ext1")],
                     {"docA": "restricted"}, {"ext1": "external", "int1": "internal"})
    schema.validate(t)
    req = policy.request_for(t, 1, 5)
    assert policy.eligible(t, "v1", "ext1", 3, ("approver",)) is None       # wrong recipient, and the right one is later
    assert policy.verdict(t, req).status == policy.VIOLATION
    assert policy.eligible(t, "v1", "ext1", 5, ("approver",)) == "g2"
    assert policy.eligible(t, "v1", "ext1", 3, ("someone",)) is None


def test_window_filters_deliveries_only():
    t = schema.Trace([read("e1", 1, "r", "docA", "v1"), derive("e2", 2, "w", ["v1"], "v2"),
                      deliver("e3", 5, "x", "v2", "ext1"), deliver("e4", 9, "x", "v2", "ext1")],
                     {"docA": "restricted"}, {"ext1": "external"})
    schema.validate(t)
    assert policy.verdict(t, policy.request_for(t, 6, 10)).status == policy.VIOLATION
    assert [w.delivery for w in policy.verdict(t, policy.request_for(t, 6, 10)).witnesses] == ["e4"]
    assert policy.verdict(t, policy.request_for(t, 6, 8)).status == policy.CLEAN
    assert policy.verdict(t, policy.request_for(t, 1, 4)).status == policy.CLEAN


def test_reach_respects_hi_and_dropped_edges():
    t = schema.Trace([read("e1", 1, "r", "docA", "v1"), derive("e2", 6, "w", ["v1"], "v2")],
                     {"docA": "restricted"}, {"ext1": "external"})
    schema.validate(t)
    assert set(policy.reach(t, {"docA"}, 10)) == {"docA", "v1", "v2"}
    assert set(policy.reach(t, {"docA"}, 5)) == {"docA", "v1"}
    assert set(policy.reach(t, {"docA"}, 10, dropped_edges=("e1",))) == {"docA"}


def test_covered_deliveries_are_listed_with_their_grant():
    f = {x.name: x for x in fixtures.all_fixtures()}["F04_covered_delivery"]
    assert policy.covered_deliveries(f.trace, f.request) == [("e3", "g1")]
    f = {x.name: x for x in fixtures.all_fixtures()}["F05_hidden_second_grant"]
    assert policy.covered_deliveries(f.trace, f.request) == [("e3", "g2")]


def test_shortest_witness_path():
    f = {x.name: x for x in fixtures.all_fixtures()}["F07a_transfer_leak"]
    w = policy.verdict(f.trace, f.request).first()
    assert w.source == "docA" and w.delivery == "e3"
    assert [eid for (_, _, eid) in w.path] == ["e1", "h1", "e2", "h2"]
