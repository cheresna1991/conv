def validate(xml: bytes) -> list[str]:
    text = xml.decode("utf-8")
    ids = set()
    for line in text.splitlines():
        if ' id="' in line:
            ids.add(line.split(' id="')[1].split('"')[0])

    errors = []
    for line in text.splitlines():
        if "sequenceFlow" in line:
            for attr in ("sourceRef", "targetRef"):
                ref = line.split(f'{attr}="')[1].split('"')[0]
                if ref not in ids:
                    errors.append(f"{attr}: {ref} не найден")
        if "attachedToRef" in line:
            ref = line.split('attachedToRef="')[1].split('"')[0]
            if ref not in ids:
                errors.append(f"attachedToRef: {ref} не найден")
    return errors