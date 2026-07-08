import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.data.schema import TABLE_SCHEMAS
from biogas_hub.synthetic.scenario_generator import OUTPUT_FILES, CourseSafeGeneratorConfig, generate_course_safe_dataset


def test_generated_files_contain_required_columns() -> None:
    dataset = generate_course_safe_dataset(CourseSafeGeneratorConfig(scenario_count=12, random_seed=7))
    filename_to_key = {filename: key for key, filename in OUTPUT_FILES.items()}
    for filename, columns in TABLE_SCHEMAS.items():
        table_key = filename_to_key[filename]
        assert list(dataset[table_key][0]) == columns


def test_scenario_ids_link_across_tables_and_course_safe_flag_is_true() -> None:
    dataset = generate_course_safe_dataset(CourseSafeGeneratorConfig(scenario_count=8, random_seed=9))
    methane_ids = {row["scenario_id"] for row in dataset["methane_yield"]}
    for table_name, rows in dataset.items():
        assert rows
        assert {row["scenario_id"] for row in rows} == methane_ids
    assert {row["course_safe_flag"] for row in dataset["scenario_metadata"]} == {"true"}
