import itertools
import random

import config
import exporter as ex
import fixtures
import logic_check as lc
import policy
import projection as pj
import simulator
import tamper as tp
import verifier as vf

H = pj.Harness()
METHODS = ("sliceseal", "sliceseal_min", "b8", "a4", "b5s")


def test_honest_exports_decide_every_fixture():
    for f in fixtures.all_fixtures():
        proj = pj.project(H, f.trace, snapshot=f.request.hi)
        q = pj.token_request(proj, f.request)
        for m in METHODS:
            assert vf.verify(ex.export(proj, q, m), q, H.pk)["outcome"] == f.expected, (f.name, m)


def test_stale_checkpoint_is_refused():
    f = {x.name: x for x in fixtures.all_fixtures()}["F12_stale_checkpoint"]
    early, late = f.snapshots
    p_late = pj.project(H, f.trace, snapshot=late)
    p_early = pj.project(H, f.trace, snapshot=early)
    q = pj.token_request(p_late, f.request)
    q_early = dict(q); q_early["manifest_digest"] = p_early.manifest_digest; q_early["hi"] = early
    assert vf.verify(ex.export(p_early, q_early), q, H.pk)["outcome"] == vf.INCOMPLETE


def test_graph_checker_agrees_with_the_oracle():
    for p in simulator.make_set("gv", 2):
        for which in (True, False):
            t = p.violation if which else p.clean
            proj = pj.project(H, t)
            q = pj.token_request(proj, p.request(which))
            assert vf.graph_verdict(proj.events, q)["outcome"] == policy.verdict(t, p.request(which)).status


def test_tampering_never_gives_a_wrong_decisive_verdict():
    p = simulator.make_pair("S3_merge", 0, "tamper-test")
    rng = random.Random(0)
    for which in (True, False):
        t, req, other = (p.violation, p.request(True), p.clean) if which else (p.clean, p.request(False), p.violation)
        for edit in config.TAMPER_EDITS:
            tt, rr = t, req
            if edit == "show_later_grant":
                x = tp.with_later_grant(t, req)
                if x is None:
                    continue
                tt, rr = x
            if edit == "show_wrong_recipient_grant":
                x = tp.with_wrong_grant(t, req)
                if x is None:
                    continue
                tt, rr = x
            plan = tp.plan_edit(edit, tt, rr, other_trace=other)
            if plan is None:
                continue
            for m in METHODS:
                exp, outs = tp.signed_attempts(H, tt, rr, edit, plan, m, other_trace=other, rng=rng)
                assert tp.classify(exp, outs) in ("incomplete", "correct"), (edit, m, outs)


def test_fuzzing_finds_no_wrong_verdict():
    rng = random.Random(3)
    for f in fixtures.all_fixtures()[:6]:
        assert tp.fuzz(H, f.trace, f.request, rng, n=40) == []


def test_finite_model_through_the_real_verifier_sample():
    rng = random.Random(5)
    combos = list(itertools.product(range(3), repeat=len(lc.FACTS)))
    for states in rng.sample(combos, 400):
        truth = {f for f, s in zip(lc.FACTS, states) if s}
        view = {f for f, s in zip(lc.FACTS, states) if s == 2}
        tr, req = tp.logic_trace(truth)
        proj = pj.project(H, tr, snapshot=req.hi)
        q = pj.token_request(proj, req)
        exp = lc.full_verdict(truth)
        evs = tp.hidden_material(proj, truth, view)
        for style in ("rebuilt", "damaged"):
            out = vf.verify(ex.export(tp.Material(proj, evs, style), q), q, H.pk)["outcome"]
            assert out in (exp, vf.INCOMPLETE)
