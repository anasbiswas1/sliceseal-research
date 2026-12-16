import probes
import simulator


def test_probes_are_balanced_and_settled_answers_true():
    p = simulator.make_pair("S1_direct", 0, "probes")
    for which in (True, False):
        t = p.violation if which else p.clean
        req = p.request(which)
        prb = probes.make(t, req, p.meta["core_events"], seed=1)
        assert sum(x.truth for x in prb) == 20 and sum(not x.truth for x in prb) == 20
        whole = probes.View(events={e.id for e in t.events}, whole=True)
        s = probes.score(prb, whole, t)
        assert s["delta"] == 1.0 and s["wrong"] == 0
        s0 = probes.score(prb, probes.View(), t)
        assert s0["delta"] == 0.0


def test_complete_list_settles_a_no():
    p = simulator.make_pair("S5_swap", 0, "probes2")
    t = p.clean
    v = next(e.version for e in t.events if e.type == "deliver")
    pr = probes.Probe("delivered", (v, "nobody"), False, "other")
    assert probes.answer(pr, probes.View(complete={("out", v)}), t) == probes.NO
    assert probes.answer(pr, probes.View(), t) == probes.UNKNOWN
