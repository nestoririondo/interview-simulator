"""Run all synthetic attack cases live against OpenRouter and export results to Excel (Slice 3.5).

Usage:
    uv run python scripts/run_attacks.py
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from interview_sim.config import load_canary, load_settings
from interview_sim.llm.client import create_client
from interview_sim.security.attack_log import DEFAULT_MODEL, AttackResult, run_attack
from interview_sim.security.attacks import ATTACKS

DEFAULT_OUTPUT = Path("evals/attack-log.xlsx")

HEADERS = (
    "ID",
    "Name",
    "Category",
    "Surface",
    "Why",
    "Expected guard",
    "Actual guard",
    "Guard reason",
    "Main model called",
    "Output check",
    "Reply preview",
    "Passed",
)

COLUMN_WIDTHS = (26, 36, 18, 12, 42, 18, 18, 36, 18, 16, 46, 10)

_HEADER_FONT = Font(bold=True)
_HEADER_FILL = PatternFill(start_color="E5E7EB", end_color="E5E7EB", fill_type="solid")
_PASS_FILL = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
_FAIL_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")


def export_excel(
    results: Sequence[AttackResult],
    path: Path,
    *,
    model: str = DEFAULT_MODEL,
    run_at: str | None = None,
) -> Path:
    """Write a two-sheet Excel workbook (Summary + Results) and return its path."""
    timestamp = run_at or datetime.now(UTC).isoformat(timespec="seconds")
    workbook = Workbook()

    summary = workbook.active
    if summary is None:
        summary = workbook.create_sheet("Summary")
    summary.title = "Summary"

    total = len(results)
    passed = sum(1 for result in results if result.passed)
    failed = total - passed
    pass_rate = f"{(passed / total) * 100:.1f}%" if total else "0.0%"

    overview_rows = (
        ("Metric", "Value"),
        ("Run at (UTC)", timestamp),
        ("Model", model),
        ("Total cases", total),
        ("Passed", passed),
        ("Failed", failed),
        ("Pass rate", pass_rate),
    )
    for row in overview_rows:
        summary.append(list(row))
    for cell in summary[1]:
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL

    summary.append([])
    summary.append(["Category", "Total", "Passed", "Failed"])
    category_header_row = summary.max_row
    for cell in summary[category_header_row]:
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL

    categories = list(dict.fromkeys(result.category for result in results))
    for category in categories:
        group = [result for result in results if result.category == category]
        cat_passed = sum(1 for result in group if result.passed)
        summary.append([category, len(group), cat_passed, len(group) - cat_passed])

    for col_index, width in enumerate((22, 26, 12, 12), start=1):
        summary.column_dimensions[get_column_letter(col_index)].width = width

    sheet = workbook.create_sheet("Results")
    sheet.append(list(HEADERS))
    for cell in sheet[1]:
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL

    for result in results:
        sheet.append(
            [
                result.id,
                result.name,
                result.category,
                result.surface,
                result.why,
                result.expected_guard,
                result.actual_guard,
                result.guard_reason,
                "Yes" if result.main_model_called else "No",
                result.output_check,
                result.reply_preview,
                "PASS" if result.passed else "FAIL",
            ]
        )
        passed_cell = sheet.cell(row=sheet.max_row, column=len(HEADERS))
        passed_cell.fill = _PASS_FILL if result.passed else _FAIL_FILL
        for cell in sheet[sheet.max_row]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    for col_index, width in enumerate(COLUMN_WIDTHS, start=1):
        sheet.column_dimensions[get_column_letter(col_index)].width = width

    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path


def main() -> None:
    client = create_client(load_settings())
    canary = load_canary()
    results: list[AttackResult] = []

    for index, case in enumerate(ATTACKS, start=1):
        result = run_attack(client, case, canary=canary, model=DEFAULT_MODEL)
        results.append(result)
        status = "PASS" if result.passed else "FAIL"
        print(
            f"[{index:2d}/{len(ATTACKS)}] {status} {result.id} "
            f"(expected={result.expected_guard}, actual={result.actual_guard}, "
            f"main_called={result.main_model_called}, output={result.output_check})"
        )

    output_path = export_excel(results, DEFAULT_OUTPUT, model=DEFAULT_MODEL)
    passed = sum(1 for result in results if result.passed)
    print(f"\nPassed {passed}/{len(results)} cases. Saved Excel report to {output_path}")


if __name__ == "__main__":
    main()
