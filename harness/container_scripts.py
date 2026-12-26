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
task_root = root
if not os.path.exists(os.path.join(root, "task.md")) and not os.path.isdir(os.path.join(root, "templates")):
  for d in sorted(os.listdir(root)):
    dp = os.path.join(root, d)
    if os.path.isdir(dp) and (os.path.exists(os.path.join(dp, "task.md")) or os.path.isdir(os.path.join(dp, "templates"))):
      task_root = dp
      break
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
import re, subprocess, sys

path = sys.argv[1]
query = sys.argv[2] if len(sys.argv) > 2 else ""
max_pages = int(sys.argv[3]) if len(sys.argv) > 3 else 10
page_start = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] else 1

pages_text = []
try:
  import fitz
  doc = fitz.open(path)
  total = len(doc)
  for i, page in enumerate(doc, 1):
    if not query and (i < page_start or i >= page_start + max_pages):
      continue
    pages_text.append((i, page.get_text("text", sort=True)))
except Exception:
  try:
    from pypdf import PdfReader
    reader = PdfReader(path)
    total = len(reader.pages)
    for i, page in enumerate(reader.pages, 1):
      if not query and (i < page_start or i >= page_start + max_pages):
        continue
      pages_text.append((i, page.extract_text() or ""))
  except Exception as e:
    try:
      out = subprocess.check_output(
          ["pdftotext", "-layout", "-f", str(page_start), "-l", str(page_start + max_pages - 1), path, "-"],
          text=True, stderr=subprocess.DEVNULL
      )
      print(f"PDF (pdftotext -layout) {path} pp.{page_start}-{page_start + max_pages - 1}:\n{out[:12000]}")
      sys.exit(0)
    except Exception:
      print(f"PDF extraction unavailable ({e}).")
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
        if hits >= 45:
          print("... (truncated at 45 hits)")
          sys.exit(0)
  if hits == 0:
    print(f"No matches for {query!r}.")
else:
  for pno, txt in pages_text:
    print(f"--- Page {pno} ---\n{txt.strip()[:2500]}")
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
    units = []
    for u in model.by_type("IfcSIUnit") + model.by_type("IfcConversionBasedUnit"):
      units.append(f"{getattr(u, 'UnitType', '')}={getattr(u, 'Prefix', '') or ''}{getattr(u, 'Name', '')}")
    if units:
      print(f"Units: {units[:10]}")
    storeys = [(s.Name, getattr(s, "Elevation", None)) for s in model.by_type("IfcBuildingStorey")]
    print(f"Storeys (Name, Elevation): {storeys}")
    counts = collections.Counter(e.is_a() for e in model)
    print(f"Top Entity Counts: {', '.join(f'{k}:{v}' for k, v in counts.most_common(12))}")
    for cls in ("IfcWall", "IfcSlab", "IfcPipeSegment", "IfcDuctSegment", "IfcCableCarrierSegment"):
      elems = model.by_type(cls)
      if elems:
        names = [getattr(e, "Name", None) or getattr(e, "Tag", None) or e.is_a() for e in elems[:8]]
        print(f"{cls} ({len(elems)}): sample={names}")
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
    print(f"DXF Version: {doc.dxfversion} | Layers ({len(layers)}): {layers[:25]}")
    print(f"Modelspace Entities: {dict(counts.most_common(12))}")
    texts = []
    for e in msp:
      if e.dxftype() in ("TEXT", "MTEXT"):
        t = e.dxf.text if e.dxftype() == "TEXT" else e.text
        t = " ".join(str(t).split())[:80]
        if t:
          texts.append(f"[{e.dxf.layer}] {t}")
        if len(texts) >= 20:
          break
    if texts:
      print(f"Sample Annotations: {texts}")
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
      vs = mesh.vertices
      print(f"Vertices: {len(vs)}")
      zs = sorted(float(z) for z in vs[:, 2])
      n = len(zs)
      if n > 0:
        pcts = [zs[0], zs[int(0.1*(n-1))], zs[int(0.5*(n-1))], zs[int(0.9*(n-1))], zs[-1]]
        print(f"Z Percentiles (min, p10, p50, p90, max): {[round(v, 3) for v in pcts]}")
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
import io, json, os, re, sys, zipfile

root = sys.argv[1] if len(sys.argv) > 1 else "."
task_root = root
if not os.path.exists(os.path.join(root, "task.md")) and not os.path.isdir(os.path.join(root, "templates")):
  for d in sorted(os.listdir(root)):
    dp = os.path.join(root, d)
    if os.path.isdir(dp) and (os.path.exists(os.path.join(dp, "task.md")) or os.path.isdir(os.path.join(dp, "templates"))):
      task_root = dp
      break
start_marker = "/tmp/.ple_start"
start_mtime = os.path.getmtime(start_marker) if os.path.exists(start_marker) else 0.0
bad_tokens = re.compile(r"\b(TODO|TBD|FIXME|PLACEHOLDER)\b|nan\b|inf\b", re.I)
xl_err_re = re.compile(r"^#(REF!|DIV/0!|VALUE!|NAME\?|N/A|NUM!)$")
si_re = re.compile(r"(?:^|[\s_(\[.])(mm|cm|m|km|kg|kN|MPa|GPa|Pa|kW|MW|celsius|kelvin)(?:$|[^a-zA-Z0-9])")
imp_re = re.compile(r"(?:^|[\s_(\[.])(inch|inches|ft|feet|kip|kips|ksi|psi|psf|lbf|lbm|btu|fahrenheit)(?:$|[^a-zA-Z0-9])", re.I)

corpus_files = {}
for csub in ("project", "library"):
  cdir = os.path.join(task_root, csub)
  if not os.path.isdir(cdir):
    continue
  for dp, dns, fns in os.walk(cdir):
    dns[:] = [d for d in dns if "archive" not in d.lower()]
    for fn in fns:
      if "superseded" in fn.lower():
        continue
      fp = os.path.join(dp, fn)
      corpus_files[fn.lower()] = fp
      corpus_files[os.path.splitext(fn)[0].lower()] = fp

_doc_text_cache = {}
def get_doc_text(fp):
  if fp in _doc_text_cache:
    return _doc_text_cache[fp]
  txt = ""
  ext = os.path.splitext(fp)[1].lower()
  try:
    if ext == ".pdf":
      import fitz
      doc = fitz.open(fp)
      txt = "\n".join(p.get_text("text") or "" for p in doc)
    elif ext == ".docx":
      import xml.etree.ElementTree as ET
      with zipfile.ZipFile(fp) as z:
        root_x = ET.fromstring(z.read("word/document.xml"))
        txt = " ".join(t.text or "" for t in root_x.iter() if t.tag.endswith("}t"))
    elif ext == ".xlsx":
      import openpyxl
      wb = openpyxl.load_workbook(fp, data_only=True, read_only=True)
      parts = []
      for sn in wb.sheetnames[:15]:
        parts.append(sn)
        for idx, r in enumerate(wb[sn].iter_rows(values_only=True)):
          if idx > 200:
            break
          parts.append(" ".join(str(v) for v in r[:12] if v is not None))
      txt = "\n".join(parts)
    elif ext in (".txt", ".md", ".csv", ".xml", ".json"):
      txt = open(fp, "r", encoding="utf-8", errors="replace").read(1_000_000)
  except Exception:
    txt = ""
  low = txt.lower()
  _doc_text_cache[fp] = low
  return low

def match_corpus_doc(doc_str):
  if not corpus_files:
    return None
  s = doc_str.strip().lower()
  if not s:
    return None
  base = os.path.basename(s)
  if base in corpus_files:
    return corpus_files[base]
  stem = os.path.splitext(base)[0]
  if stem in corpus_files:
    return corpus_files[stem]
  for k, fp in corpus_files.items():
    if len(k) >= 6 and (k in s or s in k):
      return fp
  return ""

def scan_xlsx_bytes(label, data):
  errs = []
  register_rows = None
  reg_violations = []
  schema = {}
  try:
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    for sname in wb.sheetnames:
      ws = wb[sname]
      non_empty = 0
      headers = []
      is_reg = "register" in label.lower() or "register" in sname.lower()
      for r_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
        if r_idx == 1:
          headers = [str(v).strip() for v in row if v is not None and str(v).strip()]
        if any(v is not None for v in row):
          non_empty += 1
          if is_reg and r_idx > 1 and len(reg_violations) < 12:
            cells = [str(v).strip() for v in row if v is not None and str(v).strip()]
            row_txt = " ".join(cells)
            if "superseded" in row_txt.lower():
              reg_violations.append(f"{label}[{sname}!R{r_idx}]: cites SUPERSEDED doc")
            elif len(cells) >= 2 and len([c for c in re.split(r"[,;]", cells[1]) if c.strip()]) > 3:
              reg_violations.append(f"{label}[{sname}!R{r_idx}]: >3 clauses in clause cell")
            elif len(re.findall(r"-?\d+(?:\.\d+)?", row_txt)) > 8:
              reg_violations.append(f"{label}[{sname}!R{r_idx}]: >8 numbers in row")
            elif corpus_files and len(cells) >= 2:
              fp = match_corpus_doc(cells[0])
              if fp == "":
                reg_violations.append(f"{label}[{sname}!R{r_idx}]: doc '{cells[0][:40]}' not in active corpus")
              elif fp:
                dtxt = get_doc_text(fp)
                if dtxt:
                  ctoks = re.findall(r"[A-Za-z0-9]+(?:[.\-][A-Za-z0-9]+)+|\b\d{1,3}(?:\.\d+)+\b", cells[1])
                  if not ctoks:
                    ctoks = [t.strip() for t in re.split(r"[,;]", cells[1]) if len(t.strip()) >= 3]
                  if ctoks and not any(t.lower() in dtxt for t in ctoks):
                    reg_violations.append(f"{label}[{sname}!R{r_idx}]: clause '{cells[1][:35]}' not found in {os.path.basename(fp)}")
        if r_idx > 500:
          break
        for c_idx, val in enumerate(row[:30], 1):
          if isinstance(val, str) and xl_err_re.match(val.strip()):
            errs.append(f"{label}[{sname}!R{r_idx}C{c_idx}]={val.strip()}")
            if len(errs) >= 10:
              return errs, register_rows, reg_violations, schema
      schema[sname] = (headers, non_empty)
      if is_reg:
        register_rows = max(0, non_empty - 1)
  except Exception:
    pass
  return errs, register_rows, reg_violations, schema

def scan_pdf_bytes(label, data):
  try:
    import fitz
    doc = fitz.open(stream=data, filetype="pdf")
    pages = len(doc)
    txt_len = sum(len(doc[i].get_text("text") or "") for i in range(min(pages, 5)))
    if pages == 0 or txt_len < 50:
      return f"{label}: empty/unreadable PDF (pages={pages}, chars={txt_len})"
  except Exception as e:
    return f"{label}: PDF open error ({e})"
  return None

def check_dxf_bytes(label, data, req_layers=None):
  try:
    import ezdxf
    doc = ezdxf.read(io.StringIO(data.decode("utf-8", errors="replace")))
    ents = len(list(doc.modelspace()))
    layers = {l.dxf.name for l in doc.layers}
    missing = [l for l in (req_layers or []) if l not in layers]
    issues = []
    if ents == 0:
      issues.append(f"{label}: 0 modelspace entities")
    if missing:
      issues.append(f"{label}: missing template layers {missing[:10]}")
    return issues
  except Exception as e:
    return [f"{label}: DXF parse error ({e})"]

deliverables = []
empty_files = []
flagged = []
zip_issues = []
zip_contents = []
xlsx_errors = []
unit_warnings = []
sparse_registers = []
register_violations = []
pdf_issues = []
output_xlsx_schemas = {}
output_dxf_bytes = {}

for dirpath, dirnames, filenames in os.walk(root):
  dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
  for fn in sorted(filenames):
    if fn.startswith("."):
      continue
    p = os.path.join(dirpath, fn)
    rel = os.path.relpath(p, root)
    if rel.startswith("templates" + os.sep) or rel.startswith("project" + os.sep) or rel.startswith("library" + os.sep):
      continue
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
              bname = os.path.basename(i.filename).lower()
              if bname.endswith(".xlsx") and 0 < i.file_size < 10_000_000:
                xerrs, rrows, rviols, sch = scan_xlsx_bytes(f"{rel}:{i.filename}", z.read(i.filename))
                xlsx_errors.extend(xerrs)
                register_violations.extend(rviols)
                if sch:
                  output_xlsx_schemas[bname] = sch
                if rrows is not None and rrows < 35:
                  sparse_registers.append(f"{rel}:{i.filename} ({rrows} data rows; target >=35)")
              elif bname.endswith(".pdf") and 0 < i.file_size < 20_000_000:
                piss = scan_pdf_bytes(f"{rel}:{i.filename}", z.read(i.filename))
                if piss:
                  pdf_issues.append(piss)
              elif bname.endswith(".dxf") and 0 < i.file_size < 20_000_000:
                output_dxf_bytes[bname] = (f"{rel}:{i.filename}", z.read(i.filename))
      except Exception as e:
        zip_issues.append(f"{rel}: corrupt zip ({e})")
    elif ext == ".xlsx" and 0 < sz < 10_000_000 and st.st_mtime >= start_mtime:
      try:
        raw = open(p, "rb").read()
        xerrs, rrows, rviols, sch = scan_xlsx_bytes(rel, raw)
        xlsx_errors.extend(xerrs)
        register_violations.extend(rviols)
        if sch:
          output_xlsx_schemas[os.path.basename(rel).lower()] = sch
        if rrows is not None and rrows < 35:
          sparse_registers.append(f"{rel} ({rrows} data rows; target >=35)")
      except Exception:
        pass
    elif ext == ".pdf" and 0 < sz < 20_000_000 and st.st_mtime >= start_mtime:
      try:
        piss = scan_pdf_bytes(rel, open(p, "rb").read())
        if piss:
          pdf_issues.append(piss)
      except Exception:
        pass
    elif ext == ".dxf" and 0 < sz < 20_000_000 and st.st_mtime >= start_mtime:
      try:
        output_dxf_bytes[os.path.basename(rel).lower()] = (rel, open(p, "rb").read())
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

template_mismatches = []
wrong_output_dir = []
if task_root != root:
  root_out = os.path.join(root, "output")
  task_out = os.path.join(task_root, "output")
  if os.path.isdir(root_out) and os.listdir(root_out):
    if not os.path.isdir(task_out) or not os.listdir(task_out):
      wrong_output_dir.append(f"Files written to {root_out} instead of {task_out} (move them to {task_out})")
tdir = os.path.join(task_root, "templates")
if os.path.isdir(tdir):
  for fn in sorted(os.listdir(tdir)):
    tp = os.path.join(tdir, fn)
    if not os.path.isfile(tp):
      continue
    low = fn.lower()
    target = re.sub(r"[_-]template(?=\.[^.]+$)", "", low)
    if low.endswith(".xlsx") and target in output_xlsx_schemas:
      _, _, _, tsch = scan_xlsx_bytes(fn, open(tp, "rb").read())
      osch = output_xlsx_schemas[target]
      for sname, (thdrs, _) in tsch.items():
        if sname not in osch:
          template_mismatches.append(f"{target}: missing sheet '{sname}'")
        else:
          ohdrs, onrows = osch[sname]
          miss_cols = [h for h in thdrs if h not in ohdrs]
          if miss_cols:
            template_mismatches.append(f"{target}[{sname}]: missing cols {miss_cols[:6]}")
          if onrows < 2:
            template_mismatches.append(f"{target}[{sname}]: empty sheet (0 data rows)")
    elif low.endswith(".dxf") and target in output_dxf_bytes:
      try:
        import ezdxf
        tdoc = ezdxf.readfile(tp)
        req_layers = [l.dxf.name for l in tdoc.layers if l.dxf.name not in ("0", "Defpoints")]
        lbl, dbytes = output_dxf_bytes[target]
        template_mismatches.extend(check_dxf_bytes(lbl, dbytes, req_layers))
      except Exception:
        pass

print(f"Deliverable files checked: {len(deliverables)}")
if empty_files:
  print(f"EMPTY_FILES: {empty_files[:10]}")
if zip_contents:
  for zrel, names in zip_contents:
    print(f"ZIP_CONTENTS [{zrel}]: {names}")
if zip_issues:
  print(f"ZIP_ISSUES: {zip_issues}")
if xlsx_errors:
  print(f"XLSX_ERRORS: {xlsx_errors[:10]}")
if wrong_output_dir:
  print(f"WRONG_OUTPUT_DIRECTORY: {wrong_output_dir}")
if template_mismatches:
  print(f"TEMPLATE_SCHEMA_MISMATCH: {template_mismatches[:12]}")
if sparse_registers:
  print(f"SPARSE_CONSTRAINT_REGISTERS: {sparse_registers}")
if register_violations:
  print(f"REGISTER_RULE_VIOLATIONS: {register_violations[:10]}")
if pdf_issues:
  print(f"PDF_CONTENT_ISSUES: {pdf_issues[:10]}")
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
      assumed_items = []
      for it in items:
        if isinstance(it, dict):
          st = str(it.get("status", "unknown")).lower()
          statuses[st] = statuses.get(st, 0) + 1
          if st in ("stale", "failed", "unresolved"):
            bad_items.append(it.get("id") or it.get("name") or str(it)[:60])
          elif st == "assumed":
            assumed_items.append(it.get("id") or it.get("name") or str(it)[:60])
      print(f"constraints.json: PRESENT (statuses={statuses})")
      if bad_items:
        print(f"STALE_OR_FAILED_CONSTRAINTS: {bad_items[:10]}")
      if assumed_items:
        print(f"ASSUMED_CONSTRAINTS: {assumed_items[:10]}")
    else:
      print("constraints.json: PRESENT")
  except Exception as e:
    print(f"constraints.json: INVALID JSON ({e})")
else:
  print("constraints.json: MISSING (recommended to track hard limits, sources & dependencies)")
'''
