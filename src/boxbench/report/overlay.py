import io
from collections.abc import Sequence

from PIL import Image, ImageDraw, ImageFont

from boxbench.datasets.model import ImageRecord
from boxbench.metrics.matching import ImageMatch, Prediction

LABEL_COLOUR = (0, 170, 60)
PREDICTION_COLOUR = (220, 30, 30)
LINK_COLOUR = (255, 200, 0)
MAX_SIDE = 800


def draw_overlay(
    record: ImageRecord,
    predictions: Sequence[Prediction],
    match: ImageMatch,
    max_side: int = MAX_SIDE,
) -> bytes:
    with Image.open(record.path) as source:
        image = source.convert("RGB")
    width = max(2, round(max(image.size) / 300))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    for label in record.labels:
        draw.rectangle(label.box.as_list(), outline=LABEL_COLOUR, width=width)
        draw.text(
            (label.box.x_min + width, label.box.y_min + width),
            label.class_name,
            fill=LABEL_COLOUR,
            font=font,
        )
    for prediction in predictions:
        draw.rectangle(prediction.box.as_list(), outline=PREDICTION_COLOUR, width=width)
        text = prediction.label or "?"
        draw.text(
            (prediction.box.x_min + width, prediction.box.y_max - 12 - width),
            text,
            fill=PREDICTION_COLOUR,
            font=font,
        )
    for prediction_index, label_index in match.pairs:
        start = predictions[prediction_index].box.centre
        end = record.labels[label_index].box.centre
        draw.line([start, end], fill=LINK_COLOUR, width=width)
    image.thumbnail((max_side, max_side))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
