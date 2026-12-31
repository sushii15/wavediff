"""Generate JSON, Markdown, and optional HTML reports from DiffResult."""

import json
import os
from typing import Optional

from .differ import DiffResult


def _build_dict(result: DiffResult) -> dict:
    return {
        "first_divergence_ns": result.first_divergence_ns,
        "changed_signals": result.changed_signals,
        "new_failures": result.new_failures,
        "fixed_tests": result.fixed_tests,
        "has_divergence": result.first_divergence_ns is not None,
        "has_new_failures": len(result.new_failures) > 0,
    }


def write_json(result: DiffResult, output_dir: str) -> str:
    """Write report.json to output_dir. Returns the file path."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "report.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(_build_dict(result), fh, indent=2)
    return path


def write_markdown(result: DiffResult, output_dir: str) -> str:
    """Write report.md to output_dir. Returns the file path."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "report.md")

    lines = [
        "# WaveDiff Report",
        "",
        "## Signal Divergence",
        "",
    ]

    if result.first_divergence_ns is not None:
        lines.append(f"First divergence at: **{result.first_divergence_ns} ns**")
        lines.append("")
        lines.append(f"Changed signals ({len(result.changed_signals)}):")
        for sig in result.changed_signals:
            lines.append(f"  - {sig}")
    else:
        lines.append("No signal divergence detected.")

    lines += [
        "",
        "## Test Results",
        "",
    ]

    if result.new_failures:
        lines.append(f"New failures ({len(result.new_failures)}):")
        for name in result.new_failures:
            lines.append(f"  - {name}")
    else:
        lines.append("No new test failures.")

    lines.append("")

    if result.fixed_tests:
        lines.append(f"Fixed tests ({len(result.fixed_tests)}):")
        for name in result.fixed_tests:
            lines.append(f"  - {name}")
    else:
        lines.append("No newly fixed tests.")

    lines.append("")

    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def write_html(result: DiffResult, output_dir: str) -> str:
    """Write report.html to output_dir. Returns the file path."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "report.html")

    divergence_section = ""
    if result.first_divergence_ns is not None:
        sigs = "".join(f"<li>{s}</li>" for s in result.changed_signals)
        divergence_section = (
            f"<p>First divergence at: <strong>{result.first_divergence_ns} ns</strong></p>"
            f"<p>Changed signals:</p><ul>{sigs}</ul>"
        )
    else:
        divergence_section = "<p>No signal divergence detected.</p>"

    failures_section = ""
    if result.new_failures:
        items = "".join(f"<li>{n}</li>" for n in result.new_failures)
        failures_section = f"<p>New failures:</p><ul>{items}</ul>"
    else:
        failures_section = "<p>No new test failures.</p>"

    fixed_section = ""
    if result.fixed_tests:
        items = "".join(f"<li>{n}</li>" for n in result.fixed_tests)
        fixed_section = f"<p>Fixed tests:</p><ul>{items}</ul>"
    else:
        fixed_section = "<p>No newly fixed tests.</p>"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>WaveDiff Report</title>
<style>
  body {{ font-family: sans-serif; max-width: 800px; margin: 2em auto; }}
  h1 {{ color: #333; }}
  h2 {{ color: #555; border-bottom: 1px solid #ccc; }}
  ul {{ margin-top: 0.5em; }}
  strong {{ color: #c00; }}
</style>
</head>
<body>
<h1>WaveDiff Report</h1>
<h2>Signal Divergence</h2>
{divergence_section}
<h2>Test Results</h2>
{failures_section}
{fixed_section}
</body>
</html>
"""

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return path
