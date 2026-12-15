from app.parser import parse
from app.generators.bpmn import generate
from app.validators.bpmn import validate
from app.generators import checklist, codegen
from tests.test_parser import TEXT

def test_bpmn():
    p = parse(TEXT)
    xml = generate(p)
    assert validate(xml) == []

def test_checklist():
    p = parse(TEXT)
    md = checklist.to_markdown(p)
    assert "Чек-лист" in md and "☐" in md

def test_codegen():
    p = parse(TEXT)
    code = codegen.to_python(p)
    assert "SLA" in code and "PT2M" in code