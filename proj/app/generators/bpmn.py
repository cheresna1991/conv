from app.model import ProcessModel

TAGS = {
    "start": "startEvent",
    "end": "endEvent",
    "task": "task",
    "gateway_xor": "exclusiveGateway",
    "gateway_and": "parallelGateway",
}

SIZES = {
    "startEvent": (36, 36),
    "endEvent": (36, 36),
    "task": (100, 60),
    "exclusiveGateway": (50, 50),
    "parallelGateway": (50, 50),
}


def generate(p: ProcessModel) -> bytes:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"'
        ' xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"'
        ' xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"'
        ' xmlns:di="http://www.omg.org/spec/DD/20100524/DI"'
        ' targetNamespace="http://cool.ru/bpmn">',
        f'  <bpmn:process id="{p.process_id}" name="{p.name}" isExecutable="true">',
    ]

    for s in p.steps:
        tag = TAGS.get(s.type, "task")
        lines.append(f'    <bpmn:{tag} id="{s.id}" name="{s.name}"/>')

    for i, (src, dst) in enumerate(p.flows):
        lines.append(
            f'    <bpmn:sequenceFlow id="f{i}" sourceRef="{src}" targetRef="{dst}"/>'
        )

    lines.append("  </bpmn:process>")

    lines.append('  <bpmndi:BPMNDiagram id="diagram_1">')
    lines.append(f'    <bpmndi:BPMNPlane id="plane_1" bpmnElement="{p.process_id}">')

    pos = {}
    x = 100
    y = 100
    for s in p.steps:
        tag = TAGS.get(s.type, "task")
        w, h = SIZES[tag]
        pos[s.id] = (x, y, w, h)
        lines.append(
            f'      <bpmndi:BPMNShape id="{s.id}_di" bpmnElement="{s.id}">'
            f'<dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}"/>'
            f'</bpmndi:BPMNShape>'
        )
        x += w + 80

    for i, (src, dst) in enumerate(p.flows):
        sx, sy, sw, sh = pos[src]
        tx, ty, tw, th = pos[dst]
        x1, y1 = sx + sw, sy + sh // 2
        x2, y2 = tx, ty + th // 2
        lines.append(
            f'      <bpmndi:BPMNEdge id="f{i}_di" bpmnElement="f{i}">'
            f'<di:waypoint x="{x1}" y="{y1}"/>'
            f'<di:waypoint x="{x2}" y="{y2}"/>'
            f'</bpmndi:BPMNEdge>'
        )

    lines.append("    </bpmndi:BPMNPlane>")
    lines.append("  </bpmndi:BPMNDiagram>")
    lines.append("</bpmn:definitions>")

    return "\n".join(lines).encode("utf-8")