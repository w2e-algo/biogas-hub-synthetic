from pathlib import Path
import subprocess
import sys
import tempfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.cli import main
from biogas_hub.data.validation import validation_summary
from biogas_hub.synthetic.confidentiality import (
    exact_confidential_value_matches,
    high_precision_public_issues,
    run_confidentiality_checks,
)


def test_release_tracks_no_confidential_public_artifacts() -> None:
    assert run_confidentiality_checks(ROOT) == []


def test_public_synthetic_files_do_not_expose_high_precision_literals() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        output_dir = Path(temp_dir) / "synthetic"
        assert main(["generate", "--config", str(ROOT / "configs" / "course_safe.yml"), "--out", str(output_dir)]) == 0
        assert high_precision_public_issues([output_dir]) == []


def test_course_safe_generator_runs_without_tea_workbook() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        output_dir = Path(temp_dir) / "synthetic"
        assert main(["generate", "--config", str(ROOT / "configs" / "course_safe.yml"), "--out", str(output_dir)]) == 0
        summary = validation_summary(output_dir)
        assert summary["valid"] is True


def test_public_configs_contain_no_real_raw_paths() -> None:
    config = yaml.safe_load((ROOT / "configs" / "course_safe.yml").read_text(encoding="utf-8"))
    assert config["inputs"]["tea_workbook"] is None
    assert config["inputs"]["methane_yield_source"] is None
    assert "/mnt/user-data/uploads" not in (ROOT / "configs" / "course_safe.yml").read_text(encoding="utf-8")


def test_exact_confidential_value_matching_uses_high_precision_literals(tmp_path: Path) -> None:
    public_file = tmp_path / "public.csv"
    confidential_file = tmp_path / "confidential.csv"

    public_file.write_text("value\n12.346\n", encoding="utf-8")
    confidential_file.write_text("value\n12.3456789\n", encoding="utf-8")
    assert exact_confidential_value_matches([public_file], [confidential_file]) == set()

    public_file.write_text("value\n12.3456789\n", encoding="utf-8")
    assert exact_confidential_value_matches([public_file], [confidential_file]) == {"12.3456789"}


def test_validation_summary_includes_tracked_release_confidentiality_checks(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init"], cwd=repo_root, check=True, capture_output=True, text=True)

    output_dir = repo_root / "synthetic"
    assert main(["generate", "--config", str(ROOT / "configs" / "course_safe.yml"), "--out", str(output_dir)]) == 0

    raw_file = repo_root / "data" / "raw" / "dataset.xlsx"
    raw_file.parent.mkdir(parents=True, exist_ok=True)
    raw_file.write_text("placeholder", encoding="utf-8")
    subprocess.run(["git", "add", str(raw_file.relative_to(repo_root))], cwd=repo_root, check=True, capture_output=True, text=True)

    summary = validation_summary(output_dir, repo_root=repo_root)
    assert summary["valid"] is False
    assert any("raw workbook should not be tracked" in issue for issue in summary["issues"])
