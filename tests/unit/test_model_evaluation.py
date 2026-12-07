from infoblox_dns_intelligence.ml.model import evaluate_supervised


def test_evaluate_supervised_reports_confusion_matrix():
    report = evaluate_supervised(
        y_true=[1, 1, -1, -1],
        y_pred=[1, -1, -1, 1],
    )
    assert report["confusion_matrix"] == [[1, 1], [1, 1]]
    assert report["classification_report"]["normal"]["support"] == 2
    assert report["classification_report"]["anomaly"]["support"] == 2
