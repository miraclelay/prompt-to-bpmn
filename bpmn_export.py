from collections import deque
from xml.etree import ElementTree as ET


def export_bpmn(draft, output_path):
    node_ids = {step.id: f"Node_{index}" for index, step in enumerate(draft.nodes, 1)}
    if len(node_ids) != len(draft.nodes):
        raise ValueError("Süreç adımlarının kimlikleri benzersiz olmalı.")

    successors = {step.id: [] for step in draft.nodes}
    for edge in draft.edges:
        if edge.source not in successors or edge.target not in successors:
            raise ValueError(f"Geçersiz süreç bağlantısı: {edge.source} → {edge.target}")
        successors[edge.source].append(edge.target)

    starts = [step.id for step in draft.nodes if step.kind == "startEvent"]
    if len(starts) != 1:
        raise ValueError("Süreç tam olarak bir başlangıç olayı içermeli.")

    levels = {starts[0]: 0}
    pending = deque(starts)
    rows = {}
    while pending:
        step_id = pending.popleft()
        level = levels[step_id]
        rows.setdefault(level, []).append(step_id)
        for target in successors[step_id]:
            if target not in levels:
                levels[target] = level + 1
                pending.append(target)
    if levels.keys() != node_ids.keys():
        raise ValueError("Tüm adımlar başlangıçtan erişilebilir olmalı.")

    positions = {}
    widest_row = max(map(len, rows.values()))
    for level, row in rows.items():
        left_center = 180 + (widest_row - len(row)) * 180
        for column, step_id in enumerate(row):
            positions[step_id] = (left_center + column * 360, 40 + level * 160)

    namespaces = {
        "bpmn": "http://www.omg.org/spec/BPMN/20100524/MODEL",
        "bpmndi": "http://www.omg.org/spec/BPMN/20100524/DI",
        "dc": "http://www.omg.org/spec/DD/20100524/DC",
        "di": "http://www.omg.org/spec/DD/20100524/DI",
    }
    for prefix, uri in namespaces.items():
        ET.register_namespace(prefix, uri)

    def element(parent, tag, **attributes):
        prefix, name = tag.split(":")
        qualified = f"{{{namespaces[prefix]}}}{name}"
        return ET.SubElement(parent, qualified, attributes)

    root = ET.Element(f"{{{namespaces['bpmn']}}}definitions", {
        "id": "Definitions_Workflow",
        "targetNamespace": "urn:generated-workflow",
    })
    process = element(root, "bpmn:process", id="Workflow", name=draft.title, isExecutable="false")
    diagram = element(root, "bpmndi:BPMNDiagram", id="Diagram_Workflow")
    plane = element(diagram, "bpmndi:BPMNPlane", id="Plane_Workflow", bpmnElement="Workflow")
    bounds = {}

    def node(identifier, kind, label, center, y, width, height):
        element(process, f"bpmn:{kind}", id=identifier, name=label)
        shape = element(plane, "bpmndi:BPMNShape", id=f"{identifier}_di", bpmnElement=identifier)
        x = center - width // 2
        element(shape, "dc:Bounds", x=str(x), y=str(y), width=str(width), height=str(height))
        bounds[identifier] = (center, y, width, height)

    def connect(identifier, source, target, label):
        attributes = {"name": label} if label else {}
        element(process, "bpmn:sequenceFlow", id=identifier, sourceRef=source, targetRef=target, **attributes)
        edge = element(plane, "bpmndi:BPMNEdge", id=f"{identifier}_di", bpmnElement=identifier)
        source_x, source_y, source_width, source_height = bounds[source]
        target_x, target_y, target_width, target_height = bounds[target]
        source_bottom = source_y + source_height
        if target_y > source_y:
            middle_y = (source_bottom + target_y) // 2
            points = [(source_x, source_bottom), (target_x, target_y)]
            if source_x != target_x:
                points[1:1] = [(source_x, middle_y), (target_x, middle_y)]
        else:
            source_side = source_x + source_width // 2
            target_side = target_x + target_width // 2
            source_middle = source_y + source_height // 2
            target_middle = target_y + target_height // 2
            outside = 360 * widest_row + 40
            if source == target:
                points = [(source_side, source_middle), (outside, source_middle),
                          (outside, source_y - 24), (target_x, source_y - 24), (target_x, target_y)]
            else:
                points = [(source_side, source_middle), (outside, source_middle),
                          (outside, target_middle), (target_side, target_middle)]
        for x, y in points:
            element(edge, "di:waypoint", x=str(x), y=str(y))
        if label:
            edge_label = element(edge, "bpmndi:BPMNLabel")
            element(edge_label, "dc:Bounds", x=str((points[0][0] + target_x) // 2 - 25),
                    y=str(points[0][1] - 22), width="50", height="18")

    sizes = {"startEvent": (36, 36), "endEvent": (36, 36), "exclusiveGateway": (50, 50)}
    for step in draft.nodes:
        center, y = positions[step.id]
        width, height = sizes.get(step.kind, (280, 86))
        node(node_ids[step.id], step.kind, step.label, center, y, width, height)

    for index, edge in enumerate(draft.edges, 1):
        connect(f"Flow_{index}", node_ids[edge.source], node_ids[edge.target], edge.label)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="utf-8", xml_declaration=True)
