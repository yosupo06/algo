#!/usr/bin/env python3
# /// script
# dependencies = ["rich"]
# ///

from enum import Enum
import subprocess
import argparse
from pathlib import Path
from rich.console import Console
from rich.text import Text
from rich.table import Table
import time
from dataclasses import dataclass
import difflib


class Status(Enum):
    PASS = 0
    FAIL = 1
    SKIP = 2


def get_color(result: Status) -> str:
    return {
        Status.PASS: "green",
        Status.FAIL: "red",
        Status.SKIP: "cyan"
    }.get(result, "white")


@dataclass
class Result:
    name: str
    status: Status
    time: float
    diff: str = ""
    stdout: str = ""


def run(target: Path, test: Path) -> Result:
    name = test.name
    actual_file = test.with_suffix('.actual')

    with test.open('r') as f_stdin, actual_file.open('w') as f_stdout_actual:
        start = time.perf_counter()
        process = subprocess.Popen(
            [target], stdin=f_stdin, stdout=f_stdout_actual, text=True
        )
        process.wait()
        end = time.perf_counter()
    consumed = end - start

    # Read stdout from file
    with actual_file.open('r') as f:
        actual = f.read()
    
    answer_file = test.with_suffix('.out')
    if not answer_file.exists():
        return Result(name, Status.SKIP, consumed, stdout=actual)

    with answer_file.open('r') as f:
        expect = f.read()

    actual_lines = [line.rstrip() for line in actual.rstrip().splitlines()]
    expect_lines = [line.rstrip() for line in expect.rstrip().splitlines()]
    if "\n".join(actual_lines) != "\n".join(expect_lines):
        diff = "\n".join(difflib.unified_diff(
            expect_lines, actual_lines,
            fromfile='expected', tofile='actual', lineterm=''))
        return Result(name, Status.FAIL, consumed, diff, actual)
    return Result(name, Status.PASS, consumed, stdout=actual)


def main():
    parser = argparse.ArgumentParser(description='Run tests.')
    parser.add_argument('target', help='The executable to test.')
    args = parser.parse_args()
    target = Path(args.target)

    tests_dir = target.parent / 'tests'

    console = Console()
    results: list[Result] = []

    for test in sorted(tests_dir.glob('*.in')):
        console.print(f"[TEST] {test.name}", style="bold blue")

        result = run(target, test)
        results.append(result)

        console.print(f"[{result.status.name}] {test.name} {result.time:.3f} secs",
                      style=f"bold {get_color(result.status)}")

        if result.stdout:
            lines = result.stdout.splitlines()
            if len(lines) <= 20:
                console.print("--- stdout ---", style="dim")
                for line in lines:
                    console.print(line, style="dim")
            else:
                console.print(f"--- stdout (first 10 and last 10 lines of {len(lines)}) ---", style="dim")
                for line in lines[:10]:
                    console.print(line, style="dim")
                console.print(f"... ({len(lines) - 20} lines omitted) ...", style="dim")
                for line in lines[-10:]:
                    console.print(line, style="dim")
            console.print("--- end stdout ---", style="dim")

        if result.status == Status.FAIL and result.diff:
            console.print(
                f"--- {test.name}: diff ---", style="bold yellow")
            console.print(result.diff)
            console.print(f"--- {test.name}: end diff ---", style="bold yellow")

    table = Table(title="Test Results")
    table.add_column("Name", justify="left", style="blue", no_wrap=True)
    table.add_column("Status", justify="center",)
    table.add_column("Time(s)", justify="right", style="cyan")

    for result in results:
        status_text = Text(result.status.name, style=get_color(result.status))
        table.add_row(result.name, status_text, f"{result.time:.3f}")

    console.print(table)


if __name__ == "__main__":
    main()
