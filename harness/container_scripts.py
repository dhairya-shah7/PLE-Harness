"""Self-contained Python scripts executed inside the offline task container."""

from __future__ import annotations

import base64
import shlex


def wrap_python_cmd(script: str, *args: str) -> str:
  """Encodes a Python script in base64 for safe execution via bash."""
  b64 = base64.b64encode(script.encode("utf-8")).decode("ascii")
  quoted_args = " ".join(shlex.quote(str(a)) for a in args)
  return (
      f"python3 -c \"import base64,sys; exec(base64.b64decode('{b64}').decode())\" "
      f"{quoted_args}"
  ).strip()


PROFILE_SCRIPT = r'''
import csv, os, re, sys, zipfile
import xml.etree.ElementTree as ET

root = sys.argv[1] if len(sys.argv) > 1 else "."
rev_re = re.compile(r"(?:rev(?:ision)?[\s._-]*([A-Z0-9]+)|_r(\d+))", re.I)
sup_re = re.compile(r"superseded|(?:^|[\\/])(?:\d+_)?archive(?:[\\/]|$)", re.I)

files = []
for dirpath, dirnames, filenames in os.walk(root):
  dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
  for fn in sorted(filenames):
    if fn.startswith("."):
      continue
    p = os.path.join(dirpath, fn)
    rel = os.path.relpath(p, root)
    try:
      sz = os.path.getsize(p)
    except OSError:
      sz = 0
    files.append((rel, sz, p))

print(f"# Workspace Manifest ({len(files)} files)")

superseded = [rel for rel, _, _ in files if sup_re.search(rel)]
if superseded:
  print("\n## Superseded / Archive Files [DO NOT USE]")
  for rel in superseded[:30]:
    print(f"- {rel} [SUPERSEDED - DO NOT USE]")

revs = []
for rel, sz, _ in files:
  if sup_re.search(rel):
    continue
  m = rev_re.search(rel)
  if m:
    revs.append((rel, m.group(1) or m.group(2)))
if revs:
  print("\n## Active Revision-Tagged Files (verify latest before using)")
  for rel, rv in revs[:30]:
    print(f"- {rel} [REV={rv}]")

print("\n## File Inventory")
for rel, sz, p in files[:120]:
  ext = os.path.splitext(rel)[1].lower()
  extra = " [SUPERSEDED - DO NOT USE]" if sup_re.search(rel) else ""
  if ext == ".csv":
    try:
      with open(p, "r", encoding="utf-8", errors="replace") as f:
        hdr = next(csv.reader(f), [])
      extra += f" | cols={hdr[:8]}"
    except Exception:
      pass
  elif ext == ".xlsx":
    try:
      with zipfile.ZipFile(p) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        sheets = [e.attrib.get("name", "") for e in wb.iter() if e.tag.endswith("sheet")]
      extra += f" | sheets={sheets[:10]}"
    except Exception:
      pass
  elif ext == ".docx":
    try:
      with zipfile.ZipFile(p) as z:
        doc = ET.fromstring(z.read("word/document.xml"))
        paras = []
        for pel in doc.iter():
          if pel.tag.endswith("}p"):
            txt = "".join(t.text or "" for t in pel.iter() if t.tag.endswith("}t")).strip()
            if txt:
              paras.append(txt[:80])
            if len(paras) >= 4:
              break
      if paras:
        extra += f" | headings={paras}"
    except Exception:
      pass
  elif ext == ".pdf":
    try:
      with open(p, "rb") as f:
        data = f.read(2_000_000)
      pages = len(re.findall(rb"/Type\s*/Page\b", data))
      if pages:
        extra += f" | ~pages={pages}"
    except Exception:
      pass
  print(f"- {rel} ({sz} B){extra}")
if len(files) > 120:
  print(f"... ({len(files) - 120} more files)")
'''


INSPECT_PDF_SCRIPT = r'''
import re, sys

path = sys.argv[1]
query = sys.argv[2] if len(sys.argv) > 2 else ""
max_pages = int(sys.argv[3]) if len(sys.argv) > 3 else 10

pages_text = []
try:
  import fitz
  doc = fitz.open(path)
  total = len(doc)
  for i, page in enumerate(doc, 1):
    pages_text.append((i, page.get_text("text")))
except Exception:
  try:
    from pypdf import PdfReader
    reader = PdfReader(path)
    total = len(reader.pages)
    for i, page in enumerate(reader.pages, 1):
      pages_text.append((i, page.extract_text() or ""))
  except Exception as e:
    print(f"PDF extraction unavailable ({e}); try pdftotext via bash.")
    sys.exit(0)

print(f"PDF: {path} | Total pages: {total}")
if query:
  pat = re.compile(re.escape(query), re.I)
  hits = 0
  for pno, txt in pages_text:
    for line in txt.splitlines():
      if pat.search(line):
        print(f"[p.{pno}] {line.strip()[:220]}")
        hits += 1
        if hits >= 40:
          print("... (truncated at 40 hits)")
          sys.exit(0)
  if hits == 0:
    print(f"No matches for {query!r}.")
else:
  for pno, txt in pages_text[:max_pages]:
    snippet = " ".join(txt.split())[:300]
    print(f"[p.{pno}] {snippet}")
'''


QUERY_SHEET_SCRIPT = r'''
import csv, sys

path = sys.argv[1]
sheet_name = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None
max_rows = int(sys.argv[3]) if len(sys.argv) > 3 else 40

if path.lower().endswith(".csv"):
  with open(path, "r", encoding="utf-8", errors="replace") as f:
    reader = csv.reader(f)
    for i, row in enumerate(reader, 1):
      if i > max_rows:
        print(f"... (truncated at {max_rows} rows)")
        break
      print(f"R{i}: {row[:15]}")
  sys.exit(0)

try:
  import openpyxl
  wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
  print(f"Sheets: {wb.sheetnames}")
  target = sheet_name if sheet_name in wb.sheetnames else wb.sheetnames[0]
  ws = wb[target]
  print(f"--- Sheet: {target} ---")
  for i, row in enumerate(ws.iter_rows(values_only=True), 1):
    if i > max_rows:
      print(f"... (truncated at {max_rows} rows)")
      break
    if any(v is not None for v in row):
      print(f"R{i}: {[v for v in row[:15]]}")
except Exception as e:
  print(f"Sheet inspection error: {e}")
'''


INSPECT_GEOMETRY_SCRIPT = r'''
import collections, os, sys

path = sys.argv[1]
ext = os.path.splitext(path)[1].lower()
print(f"Geometry File: {path} (type={ext})")

if ext == ".ifc":
  try:
    import ifcopenshell
    model = ifcopenshell.open(path)
    print(f"IFC Schema: {model.schema}")
    storeys = [s.Name for s in model.by_type("IfcBuildingStorey")]
    print(f"Storeys: {storeys}")
    counts = collections.Counter(e.is_a() for e in model)
    top = ", ".join(f"{k}:{v}" for k, v in counts.most_common(12))
    print(f"Top Entity Counts: {top}")
    pts = []
    for p in model.by_type("IfcCartesianPoint"):
      c = getattr(p, "Coordinates", None)
      if c and len(c) >= 2:
        pts.append((float(c[0]), float(c[1]), float(c[2]) if len(c) > 2 else 0.0))
    if pts:
      xs, ys, zs = zip(*pts)
      print(f"Point Extents: X=[{min(xs):.3f}, {max(xs):.3f}], Y=[{min(ys):.3f}, {max(ys):.3f}], Z=[{min(zs):.3f}, {max(zs):.3f}] (n={len(pts)})")
  except Exception as e:
    print(f"IFC inspection error: {e}")
elif ext == ".dxf":
  try:
    import ezdxf
    from ezdxf import bbox
    doc = ezdxf.readfile(path)
    msp = doc.modelspace()
    layers = [layer.dxf.name for layer in doc.layers]
    counts = collections.Counter(e.dxftype() for e in msp)
    print(f"DXF Version: {doc.dxfversion} | Layers ({len(layers)}): {layers[:20]}")
    print(f"Modelspace Entities: {dict(counts.most_common(12))}")
    ext_box = bbox.extents(msp)
    if ext_box.has_data:
      print(f"Extents: min={tuple(round(v, 3) for v in ext_box.extmin)}, max={tuple(round(v, 3) for v in ext_box.extmax)}")
  except Exception as e:
    print(f"DXF inspection error: {e}")
elif ext == ".ply":
  try:
    import trimesh
    mesh = trimesh.load(path, process=False)
    print(f"PLY Bounds: {mesh.bounds.tolist() if hasattr(mesh, 'bounds') else 'N/A'}")
    if hasattr(mesh, "vertices"):
      print(f"Vertices: {len(mesh.vertices)}")
  except Exception as e:
    print(f"PLY inspection error: {e}")
else:
  print("Unsupported geometry extension; use .ifc, .dxf, or .ply.")
'''


UNIT_AUDIT_SCRIPT = r'''
import ast, re, sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8", errors="replace") as f:
  src = f.read()

issues = []
try:
  tree = ast.parse(src, filename=path)
except SyntaxError as e:
  print(f"FAIL: SyntaxError at line {e.lineno}: {e.msg}")
  sys.exit(1)

si_tokens = re.findall(r"(?:^|[\s_(\[.])(mm|cm|m|km|kg|kN|MPa|GPa|Pa|kW|MW|celsius|kelvin)(?:$|[^a-zA-Z0-9])", src)
imp_tokens = re.findall(r"(?:^|[\s_(\[.])(inch|inches|ft|feet|kip|kips|ksi|psi|psf|lbf|lbm|btu|fahrenheit)(?:$|[^a-zA-Z0-9])", src, re.I)
if si_tokens and imp_tokens:
  issues.append(
      f"MIXED_UNITS: Both SI ({sorted(set(si_tokens))[:5]}) and Imperial ({sorted(set(imp_tokens))[:5]}) terms appear; verify explicit conversion factors."
  )

uses_pint = "pint" in src or "UnitRegistry" in src
magic_consts = []
for node in ast.walk(tree):
  if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Div)):
    for side in (node.left, node.right):
      if isinstance(side, ast.Constant) and isinstance(side.value, (int, float)):
        if side.value not in (0, 1, 2, 0.5, 100, 1000, -1):
          magic_consts.append((getattr(node, "lineno", 0), side.value))

if magic_consts and not uses_pint:
  sample = ", ".join(f"L{ln}:{val}" for ln, val in magic_consts[:8])
  issues.append(
      f"UNANNOTATED_CONSTANTS: {len(magic_consts)} non-trivial numeric factors in * or / without pint ({sample}). Add inline unit comments or pint."
  )

if issues:
  print("UNIT_AUDIT_WARNINGS:")
  for it in issues:
    print(f"- {it}")
else:
  print(f"UNIT_AUDIT_OK: {path} (pint={uses_pint})")
'''


DETERMINISTIC_GATE_SCRIPT = r'''
import ast, io, json, os, re, sys, zipfile

root = sys.argv[1] if len(sys.argv) > 1 else "."
start_marker = "/tmp/.ple_start"
start_mtime = os.path.getmtime(start_marker) if os.path.exists(start_marker) else 0.0
bad_tokens = re.compile(r"\b(TODO|TBD|FIXME|PLACEHOLDER)\b|nan\b|inf\b", re.I)
xl_err_re = re.compile(r"^#(REF!|DIV/0!|VALUE!|NAME\?|N/A|NUM!)$")
si_re = re.compile(r"(?:^|[\s_(\[.])(mm|cm|m|km|kg|kN|MPa|GPa|Pa|kW|MW|celsius|kelvin)(?:$|[^a-zA-Z0-9])")
imp_re = re.compile(r"(?:^|[\s_(\[.])(inch|inches|ft|feet|kip|kips|ksi|psi|psf|lbf|lbm|btu|fahrenheit)(?:$|[^a-zA-Z0-9])", re.I)

def scan_xlsx_bytes(label, data):
  errs = []
  try:
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    for sname in wb.sheetnames:
      ws = wb[sname]
      for r_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
        if r_idx > 500:
          break
        for c_idx, val in enumerate(row[:30], 1):
          if isinstance(val, str) and xl_err_re.match(val.strip()):
            errs.append(f"{label}[{sname}!R{r_idx}C{c_idx}]={val.strip()}")
            if len(errs) >= 10:
              return errs
  except Exception:
    pass
  return errs

deliverables = []
empty_files = []
flagged = []
zip_issues = []
zip_contents = []
xlsx_errors = []
unit_warnings = []

for dirpath, dirnames, filenames in os.walk(root):
  dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
  for fn in sorted(filenames):
    if fn.startswith("."):
      continue
    p = os.path.join(dirpath, fn)
    rel = os.path.relpath(p, root)
    try:
      st = os.stat(p)
      sz = st.st_size
    except OSError:
      continue
    if sz == 0:
      empty_files.append(rel)
    deliverables.append((rel, sz))
    ext = os.path.splitext(rel)[1].lower()
    if ext == ".zip":
      try:
        with zipfile.ZipFile(p) as z:
          infos = z.infolist()
          if not infos:
            zip_issues.append(f"{rel}: empty zip archive")
          else:
            names = [i.filename for i in infos]
            zeros = [i.filename for i in infos if i.file_size == 0 and not i.is_dir()]
            zip_contents.append((rel, names[:15]))
            if zeros:
              zip_issues.append(f"{rel}: 0-byte entries {zeros[:10]}")
            for i in infos:
              if i.filename.lower().endswith(".xlsx") and 0 < i.file_size < 10_000_000:
                xlsx_errors.extend(scan_xlsx_bytes(f"{rel}:{i.filename}", z.read(i.filename)))
      except Exception as e:
        zip_issues.append(f"{rel}: corrupt zip ({e})")
    elif ext == ".xlsx" and 0 < sz < 10_000_000 and st.st_mtime >= start_mtime:
      try:
        xlsx_errors.extend(scan_xlsx_bytes(rel, open(p, "rb").read()))
      except Exception:
        pass
    elif ext in (".md", ".txt", ".json", ".csv", ".py", ".yaml", ".yml") and sz < 512_000 and st.st_mtime >= start_mtime:
      try:
        txt = open(p, "r", encoding="utf-8", errors="replace").read()
        m = bad_tokens.search(txt)
        if m and rel != "constraints.json":
          flagged.append((rel, m.group(0)))
        if ext == ".py":
          if si_re.findall(txt) and imp_re.findall(txt):
            unit_warnings.append(f"{rel}: mixed SI & Imperial tokens")
      except Exception:
        pass

print(f"Files in workspace: {len(deliverables)}")
if empty_files:
  print(f"EMPTY_FILES: {empty_files[:10]}")
if zip_contents:
  for zrel, names in zip_contents:
    print(f"ZIP_CONTENTS [{zrel}]: {names}")
if zip_issues:
  print(f"ZIP_ISSUES: {zip_issues}")
if xlsx_errors:
  print(f"XLSX_ERRORS: {xlsx_errors[:10]}")
if flagged:
  print(f"PLACEHOLDER_OR_NAN_HITS: {flagged[:10]}")
if unit_warnings:
  print(f"UNIT_AUDIT_WARNINGS: {unit_warnings[:10]}")

cpath = os.path.join(root, "constraints.json")
if os.path.exists(cpath):
  try:
    cdata = json.loads(open(cpath, "r", encoding="utf-8").read())
    items = cdata if isinstance(cdata, list) else cdata.get("constraints", cdata.get("items", []))
    if isinstance(items, list):
      statuses = {}
      bad_items = []
      for it in items:
        if isinstance(it, dict):
          st = str(it.get("status", "unknown")).lower()
          statuses[st] = statuses.get(st, 0) + 1
          if st in ("stale", "failed", "unresolved"):
            bad_items.append(it.get("id") or it.get("name") or str(it)[:60])
      print(f"constraints.json: PRESENT (statuses={statuses})")
      if bad_items:
        print(f"STALE_OR_FAILED_CONSTRAINTS: {bad_items[:10]}")
    else:
      print("constraints.json: PRESENT")
  except Exception as e:
    print(f"constraints.json: INVALID JSON ({e})")
else:
  print("constraints.json: MISSING (recommended to track hard limits, sources & dependencies)")
'''
