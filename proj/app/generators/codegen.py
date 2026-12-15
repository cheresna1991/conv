from app.model import ProcessModel


def to_python(p: ProcessModel) -> str:
    sla = [s for s in p.steps if s.sla]
    lines = [
        "from datetime import timedelta",
        "from isodate import parse_duration",
        "",
        f"# Сгенерировано: {p.name}",
        "SLA = {",
    ]
    for s in sla:
        lines.append(f'    "{s.id}": "{s.sla}",  # {s.name}')
    lines += [
        "}",
        "",
        "def check_sla(step_id: str, elapsed: timedelta) -> bool:",
        "    return elapsed <= parse_duration(SLA[step_id])",
    ]
    return "\n".join(lines)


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