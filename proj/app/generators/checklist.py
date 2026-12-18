from app.model import ProcessModel


def to_markdown(p: ProcessModel) -> str:
    rows = ["| № | Пункт | Ответственный | SLA | Отметка |",
            "|---|-------|---------------|-----|---------|"]
    n = 0
    for s in p.steps:
        if s.type != "task":
            continue
        n += 1
        rows.append(f"| {n} | {s.name} | {s.actor or '—'} | {s.sla or '—'} | ☐ |")
    return f"# Чек-лист: {p.name}\n\n" + "\n".join(rows)


def to_json(p: ProcessModel) -> dict:
    items = []
    n = 0
    for s in p.steps:
        if s.type != "task":
            continue
        n += 1
        items.append({"n": n, "text": s.name, "role": s.actor,
                      "sla": s.sla, "done": False})
    return {"checklist_id": p.process_id, "items": items}