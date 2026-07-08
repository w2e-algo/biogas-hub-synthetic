import csv
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.cli import main


def test_generate_command_succeeds_with_course_safe_config(tmp_path: Path) -> None:
    output_dir = tmp_path / "synthetic"
    assert (
        main(
            [
                "generate",
                "--config",
                str(ROOT / "configs" / "course_safe.yml"),
                "--out",
                str(output_dir),
                "--rows",
                "24",
                "--seed",
                "7",
            ]
        )
        == 0
    )
    assert (output_dir / "scenarios.csv").exists()
    with (output_dir / "methane_yield.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 24


def test_validate_command_succeeds_on_generated_outputs(tmp_path: Path) -> None:
    output_dir = tmp_path / "synthetic"
    report_path = tmp_path / "validation_summary.md"
    assert main(["generate", "--config", str(ROOT / "configs" / "course_safe.yml"), "--out", str(output_dir)]) == 0
    assert main(["validate", "--input", str(output_dir), "--report", str(report_path)]) == 0
    assert report_path.exists()


def test_validate_updates_scenario_metadata_validation_status(tmp_path: Path) -> None:
    output_dir = tmp_path / "synthetic"
    report_path = tmp_path / "validation_summary.md"
    assert main(["generate", "--config", str(ROOT / "configs" / "course_safe.yml"), "--out", str(output_dir)]) == 0
    assert main(["validate", "--input", str(output_dir), "--report", str(report_path)]) == 0

    with (output_dir / "scenario_metadata.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows
    assert {row["validation_status"] for row in rows} == {"validated"}


def test_validate_fails_when_forbidden_raw_workbook_is_tracked(tmp_path: Path, monkeypatch) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init"], cwd=repo_root, check=True, capture_output=True, text=True)

    output_dir = repo_root / "synthetic"
    report_path = repo_root / "validation_summary.md"
    assert main(["generate", "--config", str(ROOT / "configs" / "course_safe.yml"), "--out", str(output_dir)]) == 0

    raw_file = repo_root / "data" / "raw" / "TEA_Spreadsheet.xlsm"
    raw_file.parent.mkdir(parents=True, exist_ok=True)
    raw_file.write_text("placeholder", encoding="utf-8")
    subprocess.run(["git", "add", str(raw_file.relative_to(repo_root))], cwd=repo_root, check=True, capture_output=True, text=True)

    monkeypatch.chdir(repo_root)
    assert main(["validate", "--input", str(output_dir), "--report", str(report_path)]) == 1
    report_text = report_path.read_text(encoding="utf-8")
    assert "raw workbook should not be tracked" in report_text
