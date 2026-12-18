from app.model import ProcessModel


def to_python(p: ProcessModel) -> str:
    rows = []
    for s in p.steps:
        if s.sla:
            rows.append(f'    "{s.id}": "{s.sla}",  # {s.name}')

    return (
        "from datetime import timedelta\n"
        "from isodate import parse_duration\n\n"
        f"# {p.name}\n"
        "SLA = {\n" + "\n".join(rows) + "\n}\n\n"
        "def check_sla(step_id, elapsed):\n"
        "    return elapsed <= parse_duration(SLA[step_id])\n"
    )


def to_yaml(p: ProcessModel) -> str:
    lines = [f"process: {p.process_id}", "steps:"]
    for s in p.steps:
        if s.type != "task":
            continue
        lines.append(f"  - id: {s.id}")
        lines.append(f'    name: "{s.name}"')
        lines.append(f"    assignee: {s.actor or 'none'}")
        if s.sla:
            lines.append(f"    sla: {s.sla}")
    return "\n".join(lines)