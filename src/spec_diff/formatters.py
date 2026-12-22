"""Terminal table, Markdown, and JSON formatters for spec-diff."""

from __future__ import annotations

import json

from .core import DiffReport


def _fmt(val: float | None) -> str:
    if val is None:
        return "-"
    return f"{val:.6g}"


def format_table(report: DiffReport) -> str:
    status = "DRIFT DETECTED" if report.drifted else "MATCH"
    lines = [
        f"spec-diff [{status}] (rows: {report.baseline_rows} -> {report.candidate_rows})",
    ]
    if report.added_columns:
        lines.append(f"  added columns   : {', '.join(report.added_columns)}")
    if report.removed_columns:
        lines.append(f"  removed columns : {', '.join(report.removed_columns)}")
    lines.append("")
    header = f"{'Column':<22} {'Type':<6} {'Diffs':>6} {'MaxAbs':>12} {'RMSE':>12} {'Status'}"
    lines.append(header)
    lines.append("-" * len(header))
    for col in report.columns:
        ctype = "num" if col.numeric else "str"
        flag = "DRIFT" if col.drifted else "OK"
        lines.append(
            f"{col.name:<22} {ctype:<6} {col.mismatched_rows:>6} "
            f"{_fmt(col.max_abs_diff):>12} {_fmt(col.rmse):>12} {flag}"
        )
    return "\n".join(lines)


def format_markdown(report: DiffReport) -> str:
    badge = "DRIFT DETECTED" if report.drifted else "MATCH"
    lines = [
        f"### spec-diff: {badge}",
        "",
        f"- **Rows:** {report.baseline_rows} → {report.candidate_rows}",
    ]
    if report.added_columns:
        lines.append(f"- **Added columns:** {', '.join(f'`{c}`' for c in report.added_columns)}")
    if report.removed_columns:
        lines.append(f"- **Removed columns:** {', '.join(f'`{c}`' for c in report.removed_columns)}")
    lines.extend(
        [
            "",
            "| Column | Type | Mismatched | Max Abs Diff | RMSE | Status |",
            "| :--- | :---: | ---: | ---: | ---: | :---: |",
        ]
    )
    for col in report.columns:
        ctype = "numeric" if col.numeric else "string"
        flag = "DRIFT" if col.drifted else "OK"
        lines.append(
            f"| `{col.name}` | {ctype} | {col.mismatched_rows} | "
            f"{_fmt(col.max_abs_diff)} | {_fmt(col.rmse)} | {flag} |"
        )
    return "\n".join(lines)


def format_json(report: DiffReport) -> str:
    return json.dumps(report.to_dict(), indent=2, sort_keys=True)
