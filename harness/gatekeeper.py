"""Stage 0 profiler and Stages 3-4 adversarial gatekeeper for PLE tasks."""

from __future__ import annotations

from typing import Any

from harness.container_scripts import (
    DETERMINISTIC_GATE_SCRIPT,
    PROFILE_SCRIPT,
    wrap_python_cmd,
)


async def run_profiler(session: Any) -> str:
  """Runs the zero-token workspace profiler inside the task container."""
  try:
    cmd = wrap_python_cmd(PROFILE_SCRIPT, session.workdir)
    res = await session.exec(cmd, 30)
    out = (res.get("output") or "").strip()
    return out if out else "(workspace profiler returned empty output)"
  except Exception as exc:
    return f"(workspace profiler skipped: {exc})"


async def run_deterministic_gate(session: Any) -> str:
  """Runs deterministic deliverable, zip, ledger, and placeholder checks."""
  try:
    cmd = wrap_python_cmd(DETERMINISTIC_GATE_SCRIPT, session.workdir)
    res = await session.exec(cmd, 30)
    return (res.get("output") or "").strip() or "(no output)"
  except Exception as exc:
    return f"(deterministic gate error: {exc})"


VERIFIER_SYSTEM = """You are an independent, strict Licensed Professional Engineer reviewing a colleague's engineering package before client submission.

Check the deliverables in {workdir} using bash, read_file, inspect_geometry, search_pdf, query_sheet, and unit_audit:
1. HARD-GATE SAFETY & CODE COMPLIANCE: Verify every numerical limit, safety factor, deflection/thermal/pressure/voltage threshold, and governing code clause. Never allow superseded/archive files.
2. NEAR-LIMIT SENSITIVITY & CALIBRATION: For any design parameter within 15% of a hard limit (or marked `assumed` in constraints.json), require a quick Python sensitivity check and explicit safety margin. If the criteria published a worked/verification example, confirm the solver was calibrated against it.
3. UNIT & DIMENSIONAL CONSISTENCY: Verify SI vs. Imperial units are never mixed silently and all equations/tables match units.
4. CROSS-ARTIFACT & ZIP COMPLETENESS: Verify key numbers, geometry (as-built IFC/scan precedence), and BOM/cost schedules match across Python scripts, spreadsheets, .zip packages, and the final memo, with no stale constraints, 0-byte files, or NaNs.

Reply with EXACTLY one of:
- `PASS` (only if all 4 checks pass with zero critical issues), OR
- A concise numbered list of specific, actionable failures (file path, exact discrepancy, and what must be fixed)."""


def build_verifier_messages(
    workdir: str,
    instruction: str,
    manifest: str,
    draft_summary: str,
    det_report: str,
) -> list[dict[str, Any]]:
  """Builds a fresh, isolated verifier conversation."""
  return [
      {"role": "system", "content": VERIFIER_SYSTEM.format(workdir=workdir)},
      {
          "role": "user",
          "content": (
              f"## Task Instruction\n{instruction}\n\n"
              f"## Initial Workspace Manifest\n{manifest[:4000]}\n\n"
              f"## Deterministic Pre-Check\n{det_report}\n\n"
              f"## Worker Draft Summary\n{draft_summary[:6000]}\n\n"
              "Inspect the actual generated files (including inside any .zip "
              "deliverables) and verify all hard constraints, near-limit "
              "margins, calibration, units, cross-file consistency, and "
              "deliverable paths. Reply `PASS` or list the exact issues."
          ),
      },
  ]
