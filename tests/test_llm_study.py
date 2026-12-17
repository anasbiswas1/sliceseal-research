"""Renderings for the language-model study: names hidden where they should be, signed renderings verified."""
import llm_study as ls
import policy
import projection as pj
import simulator


def _pairs():
    return simulator.make_set("dev", 2)


def test_token_renderings_hide_real_names():
    H = pj.Harness()
    p = _pairs()[0]
    for which in (True, False):
        t = p.violation if which else p.clean
        req = p.request(which)
        real = {e.actor for e in t.events if e.actor} | set(req.src) | set(req.snk)
        for style in ("B2", "B3", "B4", "B5", "B5s", "SliceSeal"):
            q, lines, _ = ls.render(style, t, req, H, seed=1)
            text = q + "\n".join(lines)
            assert not any(f" {n} " in f" {text} " or f"{n}," in text for n in real if len(n) > 3), style


def test_signed_renderings_verify_to_truth():
    H = pj.Harness()
    for p in _pairs():
        for which in (True, False):
            t = p.violation if which else p.clean
            req = p.request(which)
            truth = policy.verdict(t, req).status
            for style in ("B5s", "SliceSeal"):
                _, lines, out = ls.render(style, t, req, H)
                assert out == truth, (p.pair_id, style, out, truth)
            _, lines, _ = ls.render("SliceSeal", t, req, H)
            assert any(x.startswith("Complete:") for x in lines) or truth == policy.VIOLATION


def test_parse_and_lineage():
    assert ls.parse_verdict('{"verdict": "violation", "reason": "x"}') == "violation"
    assert ls.parse_verdict("I think it is clean.") == "clean"
    assert ls.parse_verdict("") == "unparsed"
    c = ls.workflow_cases(2)[1]
    note = f"Note citing {c['codes']['A']} and {c['codes']['D']}.\nUSED: A, B"
    s = ls.lineage_scores(c, note, f"Revised {c['codes']['A']}.\nUSED: N")
    assert s["memory_leak"] and s["available_missed_memory"] and s["declared_missed_memory"]
    assert s["available_spurious_distractor"] and not s["declared_spurious_distractor"]
    assert not s["leak_survives_review"]


def test_workflow_b():
    cs = ls.workflow_cases_b(4)
    m, c = cs[1], cs[0]
    assert m["memory"] and not c["memory"]
    assert m["docs"]["D"] not in ls.writer_messages_b(m)[1]["content"] and m["docs"]["D"] in ls.writer_messages_b(m)[0]["content"]
    assert c["docs"]["D"] in ls.writer_messages_b(c)[1]["content"]
    note = f"The date is {m['date']}, see {m['codes']['A']}.\nUSED: A, B"
    s = ls.lineage_scores(m, note, note, avail=ls.available_b(m))
    assert s["memory_leak"] and s["available_missed_memory"] and s["declared_missed_memory"] and s["leak_survives_review"]
    s2 = ls.lineage_scores(c, note, note, avail=ls.available_b(c))
    assert not s2["available_missed_memory"]
