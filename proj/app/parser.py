import re
from app.model import ProcessModel, Step, Flow

STEP_RE = re.compile(r"^\s*(?:\d+[.)]|[-•*])\s+(.*)$")
SLA_RE = re.compile(r"(?:в течение|не позднее)\s+(\d+)\s*(мин|час)", re.I)
COND_RE = re.compile(r"^\s*если\s+(.*?)\s*[—–-]\s*(.*)$", re.I)
TIMEOUT_RE = re.compile(r"недоступ\w*\s+в течение\s+(\d+)\s*мин", re.I)

VERBS = (
    "обязан", "должен", "проверяет", "фиксирует", "связывается",
    "передаёт", "передает", "формирует", "уведомляет", "выполняет",
    "приступает", "заменяет", "устраняет", "закрывает", "подтверждает",
)
PERSON = ("лицо", "сотрудник", "специалист", "дежурный", "ответственный",
          "оператор", "инженер", "монтажник", "руководитель", "начальник",
          "диспетчер")
ABBR = {"гбр": "ГБР", "пцн": "ПЦН", "чоп": "ЧОП"}

OPPOSITES = [
    ("снят с охраны", "под охраной"),
    ("подтверждает", "недоступ"),
    ("исправен", "неисправен"),
    ("работает", "не работает"),
    ("полная", "неполная"),
]


def get_sla(text):
    m = SLA_RE.search(text)
    if not m:
        return None
    u = "M" if m.group(2).lower().startswith("мин") else "H"
    return f"PT{m.group(1)}{u}"


def clean(word):
    w = word.strip(" .,;:()").lower()
    if w in ABBR:
        return ABBR[w]
    return w.capitalize() if w else None


def get_role(text):
    words = text.replace(",", " ").split()
    if not words:
        return None

    for i in range(min(3, len(words) - 1)):
        if words[i + 1].lower().strip(".") in VERBS:
            cand = " ".join(words[:i + 1])
            if any(p in cand.lower() for p in PERSON) or i == 0:
                return clean(cand)

    for i in range(len(words) - 1):
        if words[i].lower().startswith(("ответственн", "дежурн", "сотрудник", "специалист")):
            return clean(words[i] + " " + words[i + 1])

    return None


def is_opposite(a, b):
    a = a.lower()
    b = b.lower()
    for x, y in OPPOSITES:
        if x in a and y in b:
            return True
        if y in a and x in b:
            return True
    return False


def parse(text, process_id="process", name="Регламент"):
    steps = [Step(id="start", type="start", name="Начало")]
    flows = []
    roles = []
    n = 0

    def nid():
        nonlocal n
        n += 1
        return f"s{n}"

    def add(step, src, cond=None):
        if step.actor and step.actor not in roles:
            roles.append(step.actor)
        steps.append(step)
        flows.append(Flow(source=src, target=step.id, condition=cond))
        return step.id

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

    prev = "start"
    i = 0
    while i < len(raw):
        kind, cond, action = raw[i]

        if kind == "task":
            prev = add(Step(id=nid(), type="task", name=action,
                            actor=get_role(action), sla=get_sla(action)), prev)
            i += 1
            continue

        if TIMEOUT_RE.search(cond):
            tid = add(Step(id=nid(), type="timer", name=cond,
                           sla=get_sla(cond) or get_sla(action), attached_to=prev), prev)
            prev = add(Step(id=nid(), type="task", name=action,
                            actor=get_role(action), sla=get_sla(action)), tid)
            i += 1
            continue

        gw = add(Step(id=nid(), type="gateway_xor", name=cond), prev)
        act = add(Step(id=nid(), type="task", name=action,
                       actor=get_role(action), sla=get_sla(action)), gw, "да")

        if i + 1 < len(raw) and raw[i + 1][0] == "cond" and is_opposite(cond, raw[i + 1][1]):
            _, cond2, action2 = raw[i + 1]
            gw2 = add(Step(id=nid(), type="gateway_xor", name=cond2), gw, "нет")
            prev = add(Step(id=nid(), type="task", name=action2,
                            actor=get_role(action2), sla=get_sla(action2)), gw2, "да")
            i += 2
        else:
            prev = act
            i += 1

    steps.append(Step(id="end", type="end", name="Конец"))
    flows.append(Flow(source=prev, target="end"))

    return ProcessModel(process_id=process_id, name=name,
                        roles=roles, steps=steps, flows=flows)