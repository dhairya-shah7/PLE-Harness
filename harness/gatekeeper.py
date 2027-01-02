"""Stage 0 profiler, state anchor, and Stages 3-4 adversarial gatekeeper."""

from __future__ import annotations

from typing import Any

from harness.container_scripts import (
    DETERMINISTIC_GATE_SCRIPT,
    PROFILE_SCRIPT,
    wrap_python_cmd,
)

STATE_ANCHOR_SCRIPT = r'''
import os, subprocess, sys
root = sys.argv[1] if len(sys.argv) > 1 else "."
task_root = root
if not os.path.exists(os.path.join(root, "task.md")) and not os.path.isdir(os.path.join(root, "templates")):
  for d in sorted(os.listdir(root)):
    dp = os.path.join(root, d)
    if os.path.isdir(dp) and (os.path.exists(os.path.join(dp, "task.md")) or os.path.isdir(os.path.join(dp, "templates"))):
      task_root = dp
      break
print("## Pinned Task State Anchor")
print(f"Workdir: {root} | Task Root: {task_root}")
for base in (task_root, root):
  cpath = os.path.join(base, "constraints.json")
  if os.path.exists(cpath):
    try:
      txt = open(cpath, "r", encoding="utf-8", errors="replace").read()
      print(f"### {cpath} ({len(txt)} B)\n{txt[:12000]}")
      break
    except Exception:
      pass
if os.path.exists("/tmp/.ple_start"):
  try:
    out = subprocess.check_output(
        ["find", root, "-maxdepth", "4", "-type", "f", "-newer", "/tmp/.ple_start"],
        text=True, stderr=subprocess.DEVNULL
    ).strip()
    if out:
      print(f"### Files Created/Modified So Far\n{out[:3000]}")
  except Exception:
    pass
'''


async def run_profiler(session: Any) -> str:
  """Runs the zero-token workspace profiler inside the task container."""
  try:
    cmd = wrap_python_cmd(PROFILE_SCRIPT, session.workdir)
    res = await session.exec(cmd, 30)
    out = (res.get("output") or "").strip()
    return out if out else "(workspace profiler returned empty output)"
  except Exception as exc:
    return f"(workspace profiler skipped: {exc})"


async def get_state_anchor(session: Any) -> str:
  """Reads pinned constraints.json and modified files to prevent Compaction Cliff."""
  try:
    cmd = wrap_python_cmd(STATE_ANCHOR_SCRIPT, session.workdir)
    res = await session.exec(cmd, 15)
    return (res.get("output") or "").strip()
  except Exception:
    return ""


async def run_deterministic_gate(session: Any) -> str:
  """Runs deterministic deliverable, zip, xlsx, register, and placeholder checks."""
  try:
    cmd = wrap_python_cmd(DETERMINISTIC_GATE_SCRIPT, session.workdir)
    res = await session.exec(cmd, 30)
    return (res.get("output") or "").strip() or "(no output)"
  except Exception as exc:
    return f"(deterministic gate error: {exc})"


VERIFIER_SYSTEM = """You are an independent, strict Licensed Professional Engineer reviewing a colleague's engineering package before client submission.

Check the deliverables in {workdir} using bash, read_file, inspect_geometry, search_pdf, query_sheet, and unit_audit:
1. HARD-GATE SAFETY & CODE COMPLIANCE: Verify every numerical limit, safety factor, deflection/thermal/pressure/voltage threshold, and governing code clause. Never allow superseded/archive files.
2. CLAIM-TO-EVIDENCE GROUNDING & CALIBRATION: Every cited number, clause, and file path in the final summary/memo must match an actual file or Python output on disk. For any result within 15% of a hard limit (or marked `assumed` in constraints.json), require a sensitivity check and margin. Confirm any published worked example was reproduced to <1% error.
3. UNIT, PHYSICS & DOMAIN CONSISTENCY: Verify SI vs. Imperial units are never mixed silently. For MEP routing, require 0 spatial clashes (`inspect_geometry(..., mode="clashes")`). For structural, require equilibrium (sum of reactions = applied load) and finite catalog costs. For electrical/hydraulics, require all coupled limits (ampacity/voltage drop/fault/HGL/velocity) evaluated. For Excel outputs, reject UNCOMPUTED_FORMULAS or ZERO_COST_DELIVERABLE.
4. CROSS-ARTIFACT, TEMPLATE, REGISTER & ZIP COMPLETENESS: Verify key numbers, geometry (as-built IFC/scan precedence), equilibrium/cost sums, and BOM/schedules match across scripts, spreadsheets, DXF/PDFs, and .zip packages. If WRONG_OUTPUT_DIRECTORY, TEMPLATE_SCHEMA_MISMATCH, REGISTER_RULE_VIOLATIONS, PDF_CONTENT_ISSUES, or SPARSE_CONSTRAINT_REGISTERS is flagged, require fixing every schema/layer/PDF issue and exhausting all applicable governing constraints (40+ verified rows, <=3 clauses and <=8 numbers per row, zero superseded citations).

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
              "deliverables) and verify all hard constraints, claim-to-file "
              "grounding, near-limit margins, calibration, units, register "
              "completeness, and deliverable paths. Reply `PASS` or list exact issues."
          ),
      },
  ]
