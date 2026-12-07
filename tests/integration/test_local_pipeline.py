from pathlib import Path

from scripts.generate_sample_data import generate
from infoblox_dns_intelligence.pipelines.local_pipeline import run_pipeline


def test_end_to_end_local_pipeline_writes_artifacts(tmp_path):
    source = tmp_path / "sample_dns.log"
    output = tmp_path / "artifacts"
    generate(source, events=1200, seed=101)

    report = run_pipeline(source, output, window_seconds=30)

    assert report["total_lines"] == 1200
    assert report["parsed_events"] > 1000
    assert report["validated_events"] == report["parsed_events"]
    assert report["feature_windows"] >= 10
    for name in [
        "features.parquet",
        "predictions.csv",
        "model.joblib",
        "quarantine.json",
        "validation_issues.json",
        "report.json",
    ]:
        assert (output / name).is_file()
