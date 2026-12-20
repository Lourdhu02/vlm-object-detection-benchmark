from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO


@dataclass
class Console:
    stdout: TextIO
    stderr: TextIO
    quiet: bool = False
    verbose: bool = False
    log_file: TextIO | None = field(default=None, repr=False)

    def _log(self, message: str) -> None:
        if self.log_file is not None:
            self.log_file.write(message + "\n")
            self.log_file.flush()

    def progress(self, message: str) -> None:
        self._log(message)
        if not self.quiet:
            self.stderr.write(message + "\n")

    def detail(self, message: str) -> None:
        self._log(message)
        if self.verbose:
            self.stderr.write(message + "\n")

    def warning(self, message: str) -> None:
        self._log(f"warning: {message}")
        if not self.quiet:
            self.stderr.write(f"warning: {message}\n")

    def error(self, message: str) -> None:
        self._log(f"error: {message}")
        self.stderr.write(f"error: {message}\n")

    def result(self, message: str) -> None:
        if not self.quiet:
            self.stdout.write(message + "\n")

    def path(self, label: str, path: Path) -> None:
        self.stdout.write(f"{label}: {path}\n")

    def open_log(self, path: Path) -> None:
        self.close_log()
        self.log_file = path.open("w", encoding="utf-8")

    def close_log(self) -> None:
        if self.log_file is not None:
            self.log_file.close()
            self.log_file = None


def format_table(headers: list[str], rows: list[list[str]]) -> str:
    widths = [len(header) for header in headers]
    for row in rows:
        widths = [max(width, len(cell)) for width, cell in zip(widths, row, strict=True)]
    lines = ["  ".join(header.ljust(width) for header, width in zip(headers, widths, strict=True))]
    lines.append("  ".join("-" * width for width in widths))
    lines.extend(
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True))
        for row in rows
    )
    return "\n".join(line.rstrip() for line in lines)
