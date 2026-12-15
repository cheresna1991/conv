import tempfile
import shutil
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import Response, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.model import ProcessModel
from app.extract import extract_text
from app.parser import parse
from app.convert import convert, allowed_targets
from app.generators import bpmn, checklist, codegen
from app.validators.bpmn import validate

app = FastAPI(title="reg2bpmn")
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
def index():
    return Path("static/index.html").read_text(encoding="utf-8")


@app.post("/formats")
async def formats(file: UploadFile = File(...)):
    return {"targets": allowed_targets(file.filename)}


@app.post("/convert")
async def convert_doc(file: UploadFile = File(...), target: str = Form(...)):
    targets = allowed_targets(file.filename)
    if target.lower() not in targets:
        raise HTTPException(
            400,
            f"Для {file.filename} доступны: {', '.join(targets) or '—'}"
        )

    tmpdir = Path(tempfile.mkdtemp())
    try:
        src = tmpdir / file.filename
        src.write_bytes(await file.read())

        out = convert(src, file.filename, target.lower())
        data = out.read_bytes()

        media = {
            "pdf": "application/pdf",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "odt": "application/vnd.oasis.opendocument.text",
            "rtf": "application/rtf",
            "txt": "text/plain; charset=utf-8",
            "html": "text/html; charset=utf-8",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "csv": "text/csv; charset=utf-8",
            "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "odp": "application/vnd.oasis.opendocument.presentation",
        }.get(target.lower(), "application/octet-stream")

        filename = out.name
        ascii_name = filename.encode("ascii", "ignore").decode() or f"converted.{target.lower()}"
        disposition = (
            f'attachment; filename="{ascii_name}"; '
            f"filename*=UTF-8''{quote(filename)}"
        )

        return Response(
            content=data,
            media_type=media,
            headers={"Content-Disposition": disposition},
        )

    except (ValueError, RuntimeError) as e:
        raise HTTPException(400, str(e))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


@app.post("/parse")
async def parse_doc(file: UploadFile = File(...)):
    try:
        text = extract_text(await file.read(), file.filename)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return parse(text, process_id="reg", name=file.filename).model_dump()


@app.post("/generate/bpmn")
async def gen_bpmn(p: ProcessModel):
    xml = bpmn.generate(p)
    errs = validate(xml)
    if errs:
        raise HTTPException(422, "; ".join(errs))
    return Response(
        xml,
        media_type="application/xml",
        headers={"Content-Disposition": "attachment; filename=process.bpmn"},
    )


@app.post("/generate/checklist")
async def gen_checklist(p: ProcessModel):
    return {"markdown": checklist.to_markdown(p), "json": checklist.to_json(p)}


@app.post("/generate/code")
async def gen_code(p: ProcessModel):
    return {"python": codegen.to_python(p), "yaml": codegen.to_yaml(p)}