from __future__ import annotations

import argparse

from boxbench.cli.console import Console
from boxbench.cli.inputs import add_dataset_options, load_dataset_checked


def add_validate_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    validate = commands.add_parser(
        "validate", help="load and check a dataset without calling models"
    )
    add_dataset_options(validate)


def validate_command(args: argparse.Namespace, console: Console) -> int:
    dataset = load_dataset_checked(args)
    crowd = dataset.box_count - dataset.scored_box_count
    lines = [
        f"format: {dataset.label_format}",
        f"images: {len(dataset.images)}",
        f"classes: {len(dataset.class_names)} ({', '.join(dataset.class_names)})",
        f"boxes: {dataset.scored_box_count}" + (f" plus {crowd} crowd" if crowd else ""),
        f"fingerprint: {dataset.fingerprint}",
    ]
    for line in lines:
        console.stdout.write(line + "\n")
    for warning in dataset.issues.warnings():
        console.stdout.write(f"problem: {warning}\n")
    return 0
