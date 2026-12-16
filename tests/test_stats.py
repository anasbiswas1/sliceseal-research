import stats


def test_clopper_pearson_and_zero_failure_bound():
    for x, n in [(0, 50), (3, 50), (25, 50), (50, 50)]:
        lo, hi = stats.cp_interval(x, n)
        assert 0 <= lo <= x / n <= hi <= 1
    assert abs(stats.zero_failure_upper_bound(1000) - 0.002991) < 1e-5
    assert stats.zero_failure_upper_bound(0) == 1.0


def test_auc():
    assert stats.auc([2, 3], [0, 1]) == 1.0
    assert stats.auc([0, 1], [2, 3]) == 0.0
    assert stats.auc([1, 1], [1, 1]) == 0.5


def test_paired_bootstrap():
    d, lo, hi = stats.paired_bootstrap_diff([1, 1, 1, 0], [0, 0, 1, 0], reps=500)
    assert abs(d - 0.5) < 1e-12 and lo <= d <= hi
    d, lo, hi = stats.paired_bootstrap_diff([1, 0, 1, 0], [0, 0, 1, 1], reps=500, strata=[0, 0, 1, 1])
    assert lo <= d <= hi


def test_wilson():
    lo, hi = stats.wilson(5, 10)
    assert lo < 0.5 < hi
