from app.model import ProcessModel


def to_markdown(p: ProcessModel) -> str:
    rows = ["| № | Пункт | Ответственный | SLA | Отметка |",
            "|---|-------|---------------|-----|---------|"]
    n = 0
    for s in p.steps:
        if s.type == "task":
            n += 1
            rows.append(f"| {n} | {s.name} | {s.actor or '—'} | {s.sla or '—'} | ☐ |")
    return f"# Чек-лист: {p.name}\n\n" + "\n".join(rows)


def to_json(p: ProcessModel) -> dict:
    items = [
        {"n": i + 1, "text": s.name, "role": s.actor, "sla": s.sla, "done": False}
        for i, s in enumerate(x for x in p.steps if x.type == "task")
    ]
    return {"checklist_id": p.process_id, "items": items}