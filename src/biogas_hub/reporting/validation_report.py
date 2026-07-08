"""Write machine-readable and Markdown validation reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping


def write_summary_json(path: str | Path, summary: Mapping[str, object]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_markdown_report(path: str | Path, summary: Mapping[str, object]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    row_counts = summary.get("row_counts", {})
    issues = list(summary.get("issues", []))
    lines = [
        "# Validation Summary",
        "",
        f"- Input directory: {summary.get('input_dir', '')}",
        f"- Validation passed: {'yes' if summary.get('valid') else 'no'}",
        "",
        "## Row Counts",
        "",
    ]
    for name, value in row_counts.items():
        lines.append(f"- {name}: {value}")
    lines.extend(["", "## Issues", ""])
    if issues:
        for issue in issues:
            lines.append(f"- {issue}")
    else:
        lines.append("- No validation issues detected.")
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


__all__ = ["write_markdown_report", "write_summary_json"]