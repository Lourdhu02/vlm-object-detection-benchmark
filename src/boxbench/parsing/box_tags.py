import re

from boxbench.parsing.detections import ParseOutcome, RawDetection, unparseable

TAGGED = re.compile(r"(?:<ref>(.*?)</ref>\s*)?<box>(.*?)</box>", re.DOTALL)
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def parse_box_tags(text: str) -> ParseOutcome:
    if not text.strip():
        return unparseable("empty response")
    matches = list(TAGGED.finditer(text))
    if not matches:
        if text.strip().lower() in ("none", "[]", "no objects"):
            return ParseOutcome()
        return unparseable("no <box> tags found")
    detections: list[RawDetection] = []
    skipped = 0
    for match in matches:
        label = (match.group(1) or "").strip()
        numbers = [float(number) for number in NUMBER.findall(match.group(2))]
        if not numbers or len(numbers) % 4:
            skipped += 1
            continue
        for start in range(0, len(numbers), 4):
            first, second, third, fourth = numbers[start : start + 4]
            detections.append(RawDetection(label, (first, second, third, fourth)))
    if not detections:
        return ParseOutcome(skipped_items=skipped, error="no <box> tag held four coordinates")
    return ParseOutcome(detections, skipped)
