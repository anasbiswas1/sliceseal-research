import logic_check


def test_finite_model_matches_the_reference_counts():
    table = logic_check.run()
    assert logic_check.matches_reference(table), table
    g = table[("violation", "ideal coverage")]
    assert g["clean"] == 0 and table[("clean", "ideal coverage")]["violation"] == 0


def test_two_sided_failure_is_in_the_model():
    truth = {("a", "b"), ("send", "b")}
    assert logic_check.full_verdict(truth) == "violation"
    naive, guarded = logic_check.evaluate({("a", "b")}, truth)        # delivery hidden
    assert naive == "clean" and guarded == "incomplete"
    truth = {("a", "b"), ("send", "b"), ("grant", "b")}
    naive, guarded = logic_check.evaluate({("a", "b"), ("send", "b")}, truth)   # grant hidden
    assert naive == "violation" and guarded == "incomplete"
