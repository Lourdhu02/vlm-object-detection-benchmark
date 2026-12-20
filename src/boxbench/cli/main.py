import argparse
import sys
from collections.abc import Sequence

from boxbench import __version__
from boxbench.cli.cache_command import add_cache_parser, cache_command
from boxbench.cli.console import Console
from boxbench.cli.environment import Environment
from boxbench.cli.profiles_command import add_profiles_parser, profiles_command
from boxbench.cli.report_command import add_report_parser, report_command
from boxbench.cli.run_command import add_run_parser, check_profile_command, run_command
from boxbench.cli.validate_command import add_validate_parser, validate_command
from boxbench.errors import BoxbenchError

EXIT_INTERRUPTED = 130


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="boxbench",
        description=(
            "Compare vision-language models on object detection using your own labelled images."
        ),
    )
    parser.add_argument("--version", action="version", version=f"boxbench {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    add_validate_parser(commands)
    add_run_parser(commands)
    add_report_parser(commands)
    add_profiles_parser(commands)
    add_cache_parser(commands)
    return parser


def _dispatch(args: argparse.Namespace, env: Environment, console: Console) -> int:
    if args.command == "run":
        return run_command(args, env, console)
    if args.command == "check-profile":
        return check_profile_command(args, env, console)
    if args.command == "report":
        return report_command(args, console)
    if args.command == "validate":
        return validate_command(args, console)
    if args.command == "profiles":
        return profiles_command(args, console)
    return cache_command(args, console)


def main(argv: Sequence[str] | None = None, env: Environment | None = None) -> int:
    environment = env or Environment()
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exit_request:
        return exit_request.code if isinstance(exit_request.code, int) else 2
    console = Console(
        environment.stdout,
        environment.stderr,
        quiet=getattr(args, "quiet", False),
        verbose=getattr(args, "verbose", False),
    )
    try:
        return _dispatch(args, environment, console)
    except BoxbenchError as error:
        console.error(str(error))
        return error.exit_code
    except KeyboardInterrupt:
        console.error("interrupted; finished responses are kept in the cache")
        return EXIT_INTERRUPTED
    finally:
        console.close_log()


def entry_point() -> None:
    sys.exit(main())
