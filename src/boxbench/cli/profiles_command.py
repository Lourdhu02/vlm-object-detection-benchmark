from __future__ import annotations

import argparse

from boxbench.boxes.profile import list_profiles, load_profile
from boxbench.cli.console import Console, format_table


def add_profiles_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    profiles = commands.add_parser("profiles", help="list or show built-in box profiles")
    actions = profiles.add_subparsers(dest="profiles_action", required=True)
    actions.add_parser("list", help="list built-in box profiles")
    show = actions.add_parser("show", help="show one profile")
    show.add_argument("name", help="profile name and version, for example gemini@1")


def profiles_command(args: argparse.Namespace, console: Console) -> int:
    if args.profiles_action == "list":
        rows = [
            [
                profile.reference,
                profile.convention.label,
                profile.resize.identifier if profile.resize else "none",
                profile.parser,
                profile.verification,
                profile.evidence,
            ]
            for profile in list_profiles()
        ]
        headers = ["profile", "convention", "resize", "parser", "status", "evidence"]
        console.stdout.write(format_table(headers, rows) + "\n")
        return 0
    profile = load_profile(args.name)
    fields = [
        ("name", profile.name),
        ("version", str(profile.version)),
        ("order", profile.convention.order.value),
        ("scale", profile.convention.scale.value),
        ("frame", profile.convention.frame.value),
        ("resize", profile.resize.identifier if profile.resize else "none"),
        (
            "resize params",
            ", ".join(
                f"{k}={v}" for k, v in (profile.resize.params if profile.resize else {}).items()
            ),
        ),
        ("parser", profile.parser),
        ("json output", "yes" if profile.json_output else "no"),
        ("source", profile.source),
        ("evidence", profile.evidence),
        ("status", profile.verification),
        ("prompt", profile.prompt),
    ]
    for key, value in fields:
        console.stdout.write(f"{key}: {value}\n")
    return 0
