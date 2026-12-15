from app.parser import parse

TEXT = """1. При поступлении сигнала оператор обязан в течение 2 минут подтвердить приём.
2. Если объект снят с охраны — сигнал ложный.
3. Если объект под охраной — оператор связывается с ответственным лицом."""

def test_parse():
    p = parse(TEXT)
    assert any(s.sla == "PT2M" for s in p.steps)
    assert any(s.type == "gateway_xor" for s in p.steps)
    assert "Оператор" in p.roles