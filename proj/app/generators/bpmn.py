from app.model import ProcessModel

TAG = {
    "start": "startEvent",
    "end": "endEvent",
    "task": "task",
    "gateway_xor": "exclusiveGateway",
}


def size_of(s):
    if s.type in ("start", "end"):
        return 36, 36
    if s.type == "gateway_xor":
        return 50, 50
    if s.type == "timer":
        return 36, 36
    w = max(100, min(220, len(s.name) * 7))
    h = max(60, 20 + (len(s.name) // 22 + 1) * 16)
    return w, h


def layout(p):
    out = {s.id: [] for s in p.steps}
    for f in p.flows:
        out.setdefault(f.source, []).append(f)

    depth = {"start": 0}
    by = {"start": 0}
    queue = ["start"]
    while queue:
        cur = queue.pop(0)
        for f in out.get(cur, []):
            t = f.target
            if t in depth:
                continue
            depth[t] = depth[cur] + 1
            if f.condition == "да":
                by[t] = by[cur] - 1
            elif f.condition == "нет":
                by[t] = by[cur] + 1
            else:
                by[t] = by[cur]
            queue.append(t)

    sizes = {s.id: size_of(s) for s in p.steps}
    cols = {}
    for s in p.steps:
        cols.setdefault(depth.get(s.id, 0), []).append(s.id)

    x_of = {}
    x = 100
    for d in sorted(cols):
        for sid in cols[d]:
            x_of[sid] = x
        x += max(sizes[sid][0] for sid in cols[d]) + 80

    pos = {}
    for s in p.steps:
        w, h = sizes[s.id]
        pos[s.id] = (x_of[s.id], 140 + by.get(s.id, 0) * 130, w, h)
    return pos


def generate(p: ProcessModel) -> bytes:
    pos = layout(p)

    nodes = []
    for s in p.steps:
        if s.type == "timer":
            continue
        nodes.append(f'<bpmn:{TAG.get(s.type, "task")} id="{s.id}" name="{s.name}"/>')

    for s in p.steps:
        if s.type == "timer" and s.attached_to:
            nodes.append(
                f'<bpmn:boundaryEvent id="{s.id}" attachedToRef="{s.attached_to}" name="{s.name}">'
                f'<bpmn:timerEventDefinition><bpmn:timeDuration>{s.sla or "PT5M"}</bpmn:timeDuration>'
                f'</bpmn:timerEventDefinition></bpmn:boundaryEvent>'
            )

    flows = []
    for i, f in enumerate(p.flows):
        cond = f' name="{f.condition}"' if f.condition else ""
        flows.append(f'<bpmn:sequenceFlow id="f{i}" sourceRef="{f.source}" targetRef="{f.target}"{cond}/>')

    shapes = []
    for s in p.steps:
        x, y, w, h = pos[s.id]
        shapes.append(
            f'<bpmndi:BPMNShape id="{s.id}_di" bpmnElement="{s.id}">'
            f'<dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}"/></bpmndi:BPMNShape>'
        )

    edges = []
    for i, f in enumerate(p.flows):
        sx, sy, sw, sh = pos[f.source]
        tx, ty, tw, th = pos[f.target]
        x1, y1 = sx + sw, sy + sh // 2
        x2, y2 = tx, ty + th // 2
        mx = (x1 + x2) // 2
        edges.append(
            f'<bpmndi:BPMNEdge id="f{i}_di" bpmnElement="f{i}">'
            f'<di:waypoint x="{x1}" y="{y1}"/><di:waypoint x="{mx}" y="{y1}"/>'
            f'<di:waypoint x="{mx}" y="{y2}"/><di:waypoint x="{x2}" y="{y2}"/></bpmndi:BPMNEdge>'
        )

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
 xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
 xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
 xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
 targetNamespace="http://sokrat.ru/bpmn">
<bpmn:process id="{p.process_id}" name="{p.name}" isExecutable="true">
{chr(10).join(nodes)}
{chr(10).join(flows)}
</bpmn:process>
<bpmndi:BPMNDiagram id="diagram_1">
<bpmndi:BPMNPlane id="plane_1" bpmnElement="{p.process_id}">
{chr(10).join(shapes)}
{chr(10).join(edges)}
</bpmndi:BPMNPlane>
</bpmndi:BPMNDiagram>
</bpmn:definitions>'''.encode("utf-8")