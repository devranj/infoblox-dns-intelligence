from pathlib import Path
import subprocess
import sys

from infoblox_dns_intelligence.pipelines.local_pipeline import run_pipeline


def test_end_to_end_local_pipeline_writes_artifacts(tmp_path):
    repository_root = Path(__file__).resolve().parents[2]
    source = tmp_path / "sample_dns.log"
    output = tmp_path / "artifacts"

    subprocess.run(
        [
            sys.executable,
            str(repository_root / "scripts" / "generate_sample_data.py"),
            "--output",
            str(source),
            "--events",
            "1200",
            "--seed",
            "101",
        ],
        cwd=repository_root,
        check=True,
        capture_output=True,
        text=True,
    )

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
