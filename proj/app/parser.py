import re
from app.model import ProcessModel, Step, Flow

STEP_RE = re.compile(r"^\s*(?:\d+[.)]|[-•*])\s+(.*)$")
SLA_RE = re.compile(r"(?:в течение|не позднее)\s+(\d+)\s*(мин|час)", re.I)
COND_RE = re.compile(r"^\s*если\s+(.*?)\s*[—–-]\s*(.*)$", re.I)
TIMEOUT_RE = re.compile(r"недоступ\w*\s+в течение\s+(\d+)\s*мин", re.I)

ROLES = ["оператор", "гбр", "руководитель", "монтажник", "инженер"]

OPPOSITES = [
    ("снят с охраны", "под охраной"),
    ("подтверждает", "недоступ"),
]


def _sla(text: str):
    m = SLA_RE.search(text)
    if not m:
        return None
    return f"PT{m.group(1)}M" if m.group(2).lower().startswith("мин") else f"PT{m.group(1)}H"


def _role(text: str):
    low = text.lower()
    for r in ROLES:
        if r in low:
            return "ГБР" if r == "гбр" else r.capitalize()
    return None


def _opposite(a: str, b: str) -> bool:
    a, b = a.lower(), b.lower()
    for x, y in OPPOSITES:
        if (x in a and y in b) or (y in a and x in b):
            return True
    return False


def parse(text: str, process_id: str = "process", name: str = "Регламент") -> ProcessModel:
    steps = [Step(id="start", type="start", name="Начало")]
    flows = []
    roles = []
    n = 0
    raw = []
    for line in text.splitlines():
        m = STEP_RE.match(line)
        if not m:
            continue
        body = m.group(1).strip()
        cm = COND_RE.match(body)
        if cm:
            raw.append(("cond", cm.group(1).strip(), cm.group(2).strip()))
        else:
            raw.append(("task", body, body))

    def new_id():
        nonlocal n
        n += 1
        return f"s{n}"

    prev = "start"
    i = 0
    while i < len(raw):
        kind, name, body = raw[i]

        if kind == "task":
            sid = new_id()
            actor = _role(body)
            if actor and actor not in roles:
                roles.append(actor)
            steps.append(Step(id=sid, type="task", name=body,
                              actor=actor, sla=_sla(body)))
            flows.append(Flow(source=prev, target=sid))
            prev = sid
            i += 1
            continue
        if TIMEOUT_RE.search(name):
            sla = _sla(name) or _sla(body)
            tid = new_id()
            steps.append(Step(id=tid, type="timer", name=name,
                              sla=sla, attached_to=prev))
           
            aid = new_id()
            actor = _role(body)
            if actor and actor not in roles:
                roles.append(actor)
            steps.append(Step(id=aid, type="task", name=body,
                              actor=actor, sla=_sla(body)))
            flows.append(Flow(source=tid, target=aid))
            prev = aid
            i += 1
            continue

        gw_id = new_id()
        steps.append(Step(id=gw_id, type="gateway_xor", name=name))
        flows.append(Flow(source=prev, target=gw_id))
        act_id = new_id()
        actor = _role(body)
        if actor and actor not in roles:
            roles.append(actor)
        steps.append(Step(id=act_id, type="task", name=body,
                          actor=actor, sla=_sla(body)))
        flows.append(Flow(source=gw_id, target=act_id, condition="да"))

        if i + 1 < len(raw) and raw[i + 1][0] == "cond" and _opposite(name, raw[i + 1][1]):
            next_gw = new_id()
            steps.append(Step(id=next_gw, type="gateway_xor", name=raw[i + 1][1]))
            flows.append(Flow(source=gw_id, target=next_gw, condition="нет"))

            body2 = raw[i + 1][2]
            act2 = new_id()
            actor2 = _role(body2)
            if actor2 and actor2 not in roles:
                roles.append(actor2)
            steps.append(Step(id=act2, type="task", name=body2,
                              actor=actor2, sla=_sla(body2)))
            flows.append(Flow(source=next_gw, target=act2, condition="да"))

            prev = act2
            i += 2
        else:
            prev = act_id
            i += 1

    steps.append(Step(id="end", type="end", name="Конец"))
    flows.append(Flow(source=prev, target="end"))

    return ProcessModel(process_id=process_id, name=name,
                        roles=roles, steps=steps, flows=flows)