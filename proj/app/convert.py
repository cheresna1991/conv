import subprocess
from pathlib import Path

SOFFICE = [
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
]

FILTERS = {
    "pdf": "pdf:writer_pdf_Export",
    "docx": "docx:MS Word 2007 XML",
    "odt": "odt:writer8",
    "rtf": "rtf:Rich Text Format",
    "txt": "txt:Text (encoded):UTF8",
    "html": "html:HTML (StarWriter)",
    "xlsx": "xlsx:Calc MS Excel 2007 XML",
    "csv": "csv:Text - txt - csv (StarCalc):44,34,76",
    "pptx": "pptx:Impress MS PowerPoint 2007 XML",
    "odp": "odp:impress8",
}

MATRIX = {}

text_src = {"docx", "doc", "odt", "rtf", "txt"}
text_tgt = {"pdf", "docx", "odt", "rtf", "txt", "html"}
sheet_src = {"xlsx", "xls", "csv", "ods"}
sheet_tgt = {"pdf", "xlsx", "csv", "html", "txt"}
slide_src = {"pptx", "ppt", "odp"}
slide_tgt = {"pdf", "pptx", "odp", "html", "txt"}

for s in text_src:
    MATRIX[s] = sorted(text_tgt - {s})
for s in sheet_src:
    MATRIX[s] = sorted(sheet_tgt - {s})
for s in slide_src:
    MATRIX[s] = sorted(slide_tgt - {s})

MATRIX["pdf"] = ["docx", "txt"]
MATRIX["txt"] = ["pdf", "docx", "html"]


def get_targets(filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return MATRIX.get(ext, [])


def find_soffice():
    for p in SOFFICE:
        if Path(p).exists():
            return p
    raise RuntimeError("LibreOffice не найден")


def lo_convert(src, ext):
    src = src.resolve()
    outdir = src.parent
    out = outdir / (src.stem + "." + ext)

    r = subprocess.run(
        [find_soffice(), "--headless", "--convert-to", FILTERS.get(ext, ext),
         "--outdir", str(outdir), str(src)],
        timeout=120,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace"))
    if not out.exists() or out.stat().st_size == 0:
        raise RuntimeError("пустой файл на выходе")
    return out


def convert(src, name, target):
    ext = name.rsplit(".", 1)[-1].lower()
    target = target.lower()

    if target not in get_targets(name):
        raise ValueError("так нельзя")

    if ext == "pdf" and target == "docx":
        from pdf2docx import Converter
        out = src.with_suffix(".docx")
        cv = Converter(str(src))
        try:
            cv.convert(str(out))
        finally:
            cv.close()
        return out

    if ext == "pdf" and target == "txt":
        from pypdf import PdfReader
        out = src.with_suffix(".txt")
        r = PdfReader(str(src))
        out.write_text("\n".join(p.extract_text() or "" for p in r.pages), encoding="utf-8")
        return out

    return lo_convert(src, target)