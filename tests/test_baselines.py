import attacker
import baselines as bl
import metrics
import policy
import projection as pj
import simulator

H = pj.Harness()


def test_methods_on_one_pair():
    p = simulator.make_pair("S4_chain", 0, "bl")
    rv = bl.run_all(p.violation, p.request(True), H)
    rc = bl.run_all(p.clean, p.request(False), H)
    for m in ("B1", "B5", "B5s", "B7", "B7w", "B8", "A4", "SliceSeal-F", "SliceSeal-M", "A2"):
        assert rv[m].decision == policy.VIOLATION and rc[m].decision == policy.CLEAN, m
    assert rv["B2"].decision == rc["B2"].decision == bl.UNKNOWN
    assert rv["B2c"].decision == rc["B2c"].decision == policy.VIOLATION
    assert metrics.path_valid(p.violation, p.request(True), rv["SliceSeal-M"].path, rv["SliceSeal-M"].delivery)
    assert len(rc["SliceSeal-M"].view.events) <= len(rc["SliceSeal-F"].view.events)


def test_linkage_exact_tokens_link_and_incident_tokens_do_not():
    (t1, w1), (t2, w2), shared = simulator.cross_incident(0, "lk")
    r1 = bl.run_all(t1, policy.request_for(t1, *w1), H, ("B1", "B4", "B5"))
    r2 = bl.run_all(t2, policy.request_for(t2, *w2), H, ("B1", "B4", "B5"))
    L1 = attacker.link(t1, r1["B1"].view, t2, r2["B1"].view, shared)
    L4 = attacker.link(t1, r1["B4"].view, t2, r2["B4"].view, shared)
    L5 = attacker.link(t1, r1["B5"].view, t2, r2["B5"].view, shared)
    assert L1["top1"] == 1.0 and L4["top1"] == 1.0
    assert L5["top1"] < 1.0 or L5["visible"] <= 1
