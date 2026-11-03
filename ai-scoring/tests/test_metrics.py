from eval.metrics import agreement, cohen_kappa, confusion, interpret_kappa, mae, percentile


def test_mae_and_agreement():
    assert mae([75, 50, 100], [50, 50, 75]) == round(50 / 3, 3)
    assert agreement(["A", "B", "B"], ["A", "A", "B"]) == round(2 / 3, 4)
    assert mae([], []) is None


def test_cohen_kappa_known_values():
    labels = ["Y", "N"]
    predicted = ["Y"] * 20 + ["N"] * 5 + ["Y"] * 10 + ["N"] * 15
    reference = ["Y"] * 20 + ["Y"] * 5 + ["N"] * 10 + ["N"] * 15
    # Contoh klasik: po = 0.7, pe = 0.5 -> kappa = 0.4
    assert cohen_kappa(predicted, reference, labels) == 0.4


def test_quadratic_kappa_penalizes_distance_less_for_near_misses():
    labels = [0, 25, 50, 75, 100]
    reference = [0, 25, 50, 75, 100, 50, 75]
    near = [25, 25, 50, 75, 75, 50, 75]
    far = [100, 25, 50, 75, 0, 50, 75]
    assert cohen_kappa(near, reference, labels, "quadratic") > cohen_kappa(far, reference, labels, "quadratic")
    assert cohen_kappa(reference, reference, labels, "quadratic") == 1.0


def test_confusion_percentile_and_interpretation():
    table = confusion(["A", "B"], ["A", "A"], ["A", "B"])
    assert table["A"] == {"A": 1, "B": 1}
    assert percentile([1, 2, 3, 4], 0.5) == 2.5
    assert interpret_kappa(0.65) == "substansial"
    assert interpret_kappa(None) == "-"
