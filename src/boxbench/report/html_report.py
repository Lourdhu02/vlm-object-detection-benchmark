import base64
import re
from html import escape
from pathlib import Path

from boxbench.report.overlay import draw_overlay
from boxbench.report.results_json import metric_value
from boxbench.runner.evaluate import ModelResult
from boxbench.runner.run import RunResult

REPORT_FILE = "report.html"
OVERLAY_DIR = "overlays"
SCOPE_LINE = (
    "Scores apply to these images, this prompt and these model versions on this date. "
    "They are not a general ranking of models."
)
STYLE = """
body { font-family: system-ui, sans-serif; margin: 2rem; color: #1b1b1b; max-width: 1200px; }
table { border-collapse: collapse; margin: 0.5rem 0 1.5rem; }
th, td { border: 1px solid #ccc; padding: 0.3rem 0.6rem; text-align: left; vertical-align: top; }
th { background: #f0f0f0; }
td.number { text-align: right; font-variant-numeric: tabular-nums; }
.warning { color: #8a3b00; }
figure { display: inline-block; margin: 0 1rem 1rem 0; }
figcaption { font-size: 0.9rem; }
pre { white-space: pre-wrap; max-width: 40rem; margin: 0; }
"""

OverlayMap = dict[tuple[str, str], str]


def _number(value: float | None, digits: int = 3) -> str:
    return "n/a" if value is None else f"{value:.{digits}f}"


def _cell(value: str, numeric: bool = False) -> str:
    css = ' class="number"' if numeric else ""
    return f"<td{css}>{escape(value)}</td>"


def _table(headers: list[str], rows: list[list[str]], numeric_from: int = 1) -> str:
    head = "".join(f"<th>{escape(header)}</th>" for header in headers)
    body = "".join(
        "<tr>"
        + "".join(_cell(value, index >= numeric_from) for index, value in enumerate(row))
        + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", text).strip("-") or "item"


def _cost_text(model: ModelResult) -> str:
    cost = model.cost
    if cost.per_image is None:
        return cost.status.replace("_", " ")
    currency = f" {cost.currency}" if cost.currency else ""
    return f"{cost.per_image:.6f}{currency} ({cost.status})"


def _profile_text(model: ModelResult) -> str:
    profile = model.plan.profile
    status = "verified" if profile.verified else "unverified"
    return f"{profile.reference} ({status})"


def write_overlays(result: RunResult, out_dir: Path) -> OverlayMap:
    records = {image.image_id: image for image in result.plan.sampled}
    folder = out_dir / OVERLAY_DIR
    written: OverlayMap = {}
    for model in result.models:
        for rank, worst in enumerate(model.worst, start=1):
            folder.mkdir(parents=True, exist_ok=True)
            data = draw_overlay(records[worst.image_id], worst.predictions, worst.match)
            name = f"{_slug(model.plan.name)}-{rank:02d}-{_slug(worst.image_id)}.png"
            (folder / name).write_bytes(data)
            written[(model.plan.name, worst.image_id)] = base64.b64encode(data).decode("ascii")
    return written


def _ranking(result: RunResult) -> str:
    ordered = sorted(result.models, key=lambda model: -model.accuracy[0].f1_50)
    rows = []
    for model in ordered:
        summary = model.accuracy[0]
        rows.append(
            [
                model.plan.name,
                _number(summary.f1_50),
                _number(summary.precision_50),
                _number(summary.recall_50),
                _number(summary.f1_50_95),
                _number(metric_value(summary, "ap_50")),
                _number(metric_value(summary, "map_50_95")),
                summary.rank_method.replace("_", " "),
                str(model.counts.failed),
                str(model.counts.unparseable),
                _number(model.latency.median_ms, 0),
                _number(model.latency.p90_ms, 0),
                _cost_text(model),
                _profile_text(model),
            ]
        )
    headers = [
        "Model",
        "F1 at 0.5",
        "Precision",
        "Recall",
        "F1 0.50 to 0.95",
        "AP50",
        "mAP",
        "mAP rank method",
        "Failed",
        "Unparseable",
        "Median ms",
        "P90 ms",
        "Cost per image",
        "Profile",
    ]
    note = ""
    if result.plan.options.repeat > 1:
        note = (
            f"<p>Each request was made {result.plan.options.repeat} times; this table shows the "
            "first repeat. results.json holds the mean, minimum and maximum.</p>"
        )
    return _table(headers, rows) + note


def _data_leaving(result: RunResult) -> str:
    disclosures = result.plan.hosted_disclosures()
    if not disclosures:
        return "<p>No images were sent to hosted providers.</p>"
    rows = [[item.model_name, item.provider_host, str(item.image_count)] for item in disclosures]
    return _table(["Model", "Provider host", "Images sent"], rows, numeric_from=2)


def _profile_checks(result: RunResult) -> str:
    rows = []
    for model in result.models:
        check = model.profile_check
        if check is None:
            rows.append([model.plan.name, model.plan.profile.reference, "not run", "", "", ""])
            continue
        rows.append(
            [
                model.plan.name,
                model.plan.profile.reference,
                _number(check.declared.f1_50),
                check.best.name,
                _number(check.best.f1_50),
                "yes" if check.warning else "no",
            ]
        )
    headers = ["Model", "Profile", "Declared F1", "Best fit", "Best F1", "Warning"]
    return _table(headers, rows, numeric_from=2)


def _per_class(result: RunResult) -> str:
    rows = []
    for model in result.models:
        for item in model.accuracy[0].per_class:
            rows.append(
                [
                    model.plan.name,
                    item.class_name,
                    str(item.labels),
                    str(item.predictions),
                    _number(item.precision_50),
                    _number(item.recall_50),
                    _number(item.f1_50),
                    _number(item.ap_50),
                ]
            )
    headers = ["Model", "Class", "Labels", "Predictions", "Precision", "Recall", "F1", "AP50"]
    return _table(headers, rows, numeric_from=2)


def _worst(result: RunResult, overlays: OverlayMap) -> str:
    parts = [
        "<p>Labels are green, predictions red, and matched pairs are joined by a yellow line.</p>"
    ]
    for model in result.models:
        parts.append(f"<h3>{escape(model.plan.name)}</h3>")
        if not model.worst:
            parts.append("<p>No missed or false boxes at IoU 0.5.</p>")
            continue
        for worst in model.worst:
            encoded = overlays.get((model.plan.name, worst.image_id))
            caption = (
                f"{worst.image_id}: {len(worst.match.missed)} missed, "
                f"{len(worst.match.false_positives)} false"
            )
            image = (
                f'<img src="data:image/png;base64,{encoded}" alt="{escape(caption)}">'
                if encoded
                else ""
            )
            parts.append(f"<figure>{image}<figcaption>{escape(caption)}</figcaption></figure>")
    return "".join(parts)


def _failures(result: RunResult) -> str:
    rows = [
        [
            model.plan.name,
            item.image_id,
            str(item.repeat_index),
            item.status,
            item.message,
            item.raw_text,
        ]
        for model in result.models
        for item in model.failures
    ]
    if not rows:
        return "<p>Every response was received and parsed.</p>"
    head = "".join(
        f"<th>{name}</th>" for name in ("Model", "Image", "Repeat", "Status", "Message", "Raw text")
    )
    body = "".join(
        "<tr>"
        + "".join(f"<td>{escape(value)}</td>" for value in row[:5])
        + f"<td><pre>{escape(row[5])}</pre></td></tr>"
        for row in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _reproducibility(result: RunResult) -> str:
    plan = result.plan
    general = [
        ["Tool version", result.tool_version],
        ["Run ID", result.run_id],
        ["Started", result.started_at],
        ["Finished", result.finished_at],
        ["Dataset fingerprint", plan.dataset.fingerprint],
        ["Label format", plan.dataset.label_format],
        ["Seed", str(plan.options.seed)],
        ["Sampled image IDs", ", ".join(image.image_id for image in plan.sampled)],
        ["Calibration image IDs", ", ".join(image.image_id for image in plan.calibration)],
        ["Concurrency", str(plan.options.concurrency)],
    ]
    models = []
    for model in result.models:
        cost = model.cost
        models.append(
            [
                model.plan.name,
                model.plan.entry.model,
                model.model_version_returned or "not returned",
                model.plan.entry.adapter,
                model.plan.profile.reference,
                model.prompt_example or model.plan.prompt_template,
                ", ".join(f"{key}={value}" for key, value in model.plan.settings.as_dict().items()),
                model.plan.entry.notes or "",
                f"{cost.price_checked_on} {cost.price_source}" if cost.price_checked_on else "",
            ]
        )
    headers = [
        "Model",
        "Model ID",
        "Version returned",
        "Adapter",
        "Profile",
        "Prompt",
        "Settings",
        "Notes",
        "Price checked",
    ]
    return _table(["Item", "Value"], general, numeric_from=99) + _table(
        headers, models, numeric_from=99
    )


def render_report(result: RunResult, overlays: OverlayMap) -> str:
    plan = result.plan
    warnings = "".join(f'<li class="warning">{escape(item)}</li>' for item in result.warnings)
    summary = [
        ["Labels", str(plan.dataset.label_path.name)],
        ["Images in dataset", str(len(plan.dataset.images))],
        ["Images sampled", str(len(plan.sampled))],
        ["Seed", str(plan.options.seed)],
        ["Date", result.started_at],
        ["Tool version", result.tool_version],
    ]
    sections = [
        (
            "Run summary",
            _table(["Item", "Value"], summary, numeric_from=99) + f"<p>{escape(SCOPE_LINE)}</p>",
        ),
        ("Ranking", _ranking(result)),
        ("Data leaving this machine", _data_leaving(result)),
        ("Profile check", _profile_checks(result)),
        ("Per class", _per_class(result)),
        ("Worst failures", _worst(result, overlays)),
        ("Failed and unparseable responses", _failures(result)),
        ("Reproducibility", _reproducibility(result)),
        ("Warnings", f"<ul>{warnings}</ul>" if warnings else "<p>None.</p>"),
    ]
    body = "".join(f"<h2>{escape(title)}</h2>{content}" for title, content in sections)
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        f"<title>boxbench report {escape(result.run_id)}</title><style>{STYLE}</style></head>"
        f"<body><h1>boxbench report</h1>{body}</body></html>\n"
    )


def write_report(result: RunResult, out_dir: Path) -> Path:
    overlays = write_overlays(result, out_dir)
    path = out_dir / REPORT_FILE
    path.write_text(render_report(result, overlays), encoding="utf-8")
    return path
