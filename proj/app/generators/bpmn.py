from app.model import ProcessModel

TAGS = {
    "start": "startEvent",
    "end": "endEvent",
    "task": "task",
    "gateway_xor": "exclusiveGateway",
    "gateway_and": "parallelGateway",
}

SIZES = {
    "start": (36, 36),
    "end": (36, 36),
    "gateway_xor": (50, 50),
    "gateway_and": (50, 50),
}


def _size(s) -> tuple[int, int]:
    if s.type in SIZES:
        return SIZES[s.type]
    if s.type == "timer":
        return 36, 36
    w = max(100, min(220, len(s.name) * 7))
    h = max(60, 20 + (len(s.name) // 22 + 1) * 16)
    return w, h


def _layout(p: ProcessModel) -> dict[str, tuple[int, int, int, int]]:

    out = {s.id: [] for s in p.steps}
    for f in p.flows:
        out.setdefault(f.source, []).append(f)

    depth = {"start": 0}
    branch_y = {"start": 0}
    queue = ["start"]
    order = ["start"]

    while queue:
        cur = queue.pop(0)
        for f in out.get(cur, []):
            tgt = f.target
            if tgt in depth:
                continue
            depth[tgt] = depth[cur] + 1
            if f.condition == "да":
                branch_y[tgt] = branch_y[cur] - 1
            elif f.condition == "нет":
                branch_y[tgt] = branch_y[cur] + 1
            else:
                branch_y[tgt] = branch_y[cur]
            queue.append(tgt)
            order.append(tgt)

    sizes = {s.id: _size(s) for s in p.steps}

    by_depth: dict[int, list[str]] = {}
    for s in p.steps:
        d = depth.get(s.id, 0)
        by_depth.setdefault(d, []).append(s.id)

    x_of: dict[str, int] = {}
    col_gap = 80
    x_left = 100
    for d in sorted(by_depth):
        for sid in by_depth[d]:
            x_of[sid] = x_left
        max_w = max(sizes[sid][0] for sid in by_depth[d])
        x_left += max_w + col_gap

    y_step = 130
    pos = {}
    for s in p.steps:
        w, h = sizes[s.id]
        by = branch_y.get(s.id, 0)
        x = x_of[s.id]
        y = 140 + by * y_step
        pos[s.id] = (x, y, w, h)
    return pos


def generate(p: ProcessModel) -> bytes:
    pos = _layout(p)

    shapes = []
    edges = []
    for s in p.steps:
        x, y, w, h = pos[s.id]
        shapes.append(
            f'      <bpmndi:BPMNShape id="{s.id}_di" bpmnElement="{s.id}">'
            f'<dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}"/>'
            f'</bpmndi:BPMNShape>'
        )

    for i, f in enumerate(p.flows):
        sx, sy, sw, sh = pos[f.source]
        tx, ty, tw, th = pos[f.target]
        x1, y1 = sx + sw, sy + sh // 2
        x2, y2 = tx, ty + th // 2
        edges.append(
            f'      <bpmndi:BPMNEdge id="f{i}_di" bpmnElement="f{i}">'
            f'<di:waypoint x="{x1}" y="{y1}"/>'
            f'<di:waypoint x="{x2}" y="{y2}"/>'
            f'</bpmndi:BPMNEdge>'
        )

    nodes = []
    for s in p.steps:
        if s.type == "timer":
            continue
        tag = TAGS.get(s.type, "task")
        nodes.append(f'    <bpmn:{tag} id="{s.id}" name="{s.name}"/>')

    for s in p.steps:
        if s.type == "timer" and s.attached_to:
            nodes.append(
                f'    <bpmn:boundaryEvent id="{s.id}" attachedToRef="{s.attached_to}" name="{s.name}">'
                f'<bpmn:timerEventDefinition>'
                f'<bpmn:timeDuration>{s.sla or "PT5M"}</bpmn:timeDuration>'
                f'</bpmn:timerEventDefinition>'
                f'</bpmn:boundaryEvent>'
            )

    flows_xml = []
    for i, f in enumerate(p.flows):
        cond = f' name="{f.condition}"' if f.condition else ""
        flows_xml.append(
            f'    <bpmn:sequenceFlow id="f{i}" sourceRef="{f.source}" targetRef="{f.target}"{cond}/>'
        )

    nodes_str = "\n".join(nodes)
    flows_str = "\n".join(flows_xml)
    shapes_str = "\n".join(shapes)
    edges_str = "\n".join(edges)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions
    xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
    xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
    xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
    xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
    targetNamespace="http://sokrat.ru/bpmn">

  <bpmn:process id="{p.process_id}" name="{p.name}" isExecutable="true">
{nodes_str}
{flows_str}
  </bpmn:process>

  <bpmndi:BPMNDiagram id="diagram_1">
    <bpmndi:BPMNPlane id="plane_1" bpmnElement="{p.process_id}">
{shapes_str}
{edges_str}
    </bpmndi:BPMNPlane>
  </bpmndi:BPMNDiagram>
</bpmn:definitions>'''.encode("utf-8")