import re
from app.model import ProcessModel, Step

STEP_RE = re.compile(r"^\s*(?:\d+[.)]|[-•*])\s+(.*)$")
SLA_RE = re.compile(r"(?:в течение|не позднее)\s+(\d+)\s*(мин|час)", re.I)
COND_RE = re.compile(r"^\s*если\s+(.*?)\s*[—–-]\s*(.*)$", re.I)

ROLES = ["оператор", "гбр", "руководитель", "монтажник", "инженер"]


def _sla(text):
    m = SLA_RE.search(text)
    if not m:
        return None
    return f"PT{m.group(1)}M" if m.group(2).lower().startswith("мин") else f"PT{m.group(1)}H"


def _role(text):
    low = text.lower()
    for r in ROLES:
        if r in low:
            return r.upper() if r == "гбр" else r.capitalize()
    return None


def parse(text, process_id="process", name="Регламент"):
    steps = [Step(id="start", type="start", name="Начало")]
    flows = []
    roles = []
    prev = "start"
    n = 0

    def add(step):
        nonlocal n, prev
        n += 1
        step.id = f"s{n}"
        steps.append(step)
        flows.append([prev, step.id])
        prev = step.id
        if step.actor and step.actor not in roles:
            roles.append(step.actor)

    for line in text.splitlines():
        m = STEP_RE.match(line)
        if not m:
            continue
        body = m.group(1).strip()

        cm = COND_RE.match(body)
        if cm:
            add(Step(type="gateway_xor", name=cm.group(1).strip()))
            body = cm.group(2).strip()

        if body:
            add(Step(type="task", name=body,
                     actor=_role(body), sla=_sla(body)))

    steps.append(Step(id="end", type="end", name="Конец"))
    flows.append([prev, "end"])
    return ProcessModel(process_id=process_id, name=name,
                        roles=roles, steps=steps, flows=flows)