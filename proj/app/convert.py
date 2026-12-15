import subprocess
from pathlib import Path

SOFFICE = [
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
]

LO_FILTER = {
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

TEXT_SRC = {"docx", "doc", "odt", "rtf", "txt"}
TEXT_TGT = {"pdf", "docx", "odt", "rtf", "txt", "html"}
SHEET_SRC = {"xlsx", "xls", "csv", "ods"}
SHEET_TGT = {"pdf", "xlsx", "csv", "html", "txt"}
SLIDE_SRC = {"pptx", "ppt", "odp"}
SLIDE_TGT = {"pdf", "pptx", "odp", "html", "txt"}

MATRIX: dict[str, list[str]] = {}

for s in TEXT_SRC:
    MATRIX[s] = sorted(TEXT_TGT - {s})
for s in SHEET_SRC:
    MATRIX[s] = sorted(SHEET_TGT - {s})
for s in SLIDE_SRC:
    MATRIX[s] = sorted(SLIDE_TGT - {s})

MATRIX["pdf"] = ["docx", "txt"]
MATRIX["txt"] = ["pdf", "docx", "html"]


def allowed_targets(filename: str) -> list[str]:
    ext = filename.rsplit(".", 1)[-1].lower()
    return MATRIX.get(ext, [])


def _soffice():
    for p in SOFFICE:
        if Path(p).exists():
            return p
    raise RuntimeError("LibreOffice не найден")


def _lo(src: Path, ext: str) -> Path:
    src = src.resolve()
    outdir = src.parent.resolve()
    out = outdir / (src.stem + "." + ext)
    spec = LO_FILTER.get(ext, ext)

    proc = subprocess.run(
        [_soffice(), "--headless", "--convert-to", spec,
         "--outdir", str(outdir), str(src)],
        timeout=120,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"LibreOffice exit {proc.returncode}\n"
            f"stdout: {proc.stdout.decode(errors='replace')}\n"
            f"stderr: {proc.stderr.decode(errors='replace')}"
        )
    if not out.exists() or out.stat().st_size == 0:
        raise RuntimeError(f"LibreOffice не создал файл {out.name}")
    return out


def convert(src: Path, name: str, target: str) -> Path:
    ext = name.rsplit(".", 1)[-1].lower()
    target = target.lower()

    if target not in allowed_targets(name):
        raise ValueError(f"Не поддерживается: {ext} → {target}")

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
        reader = PdfReader(str(src))
        out.write_text("\n".join(p.extract_text() or "" for p in reader.pages),
                       encoding="utf-8")
        return out

    return _lo(src, target)