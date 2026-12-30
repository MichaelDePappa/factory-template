"""Small, dependency-free examples of each check adapter for this CLI only."""

import ast
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def typecheck():
    """Check the public signature and actual return types at runtime."""
    from temperature import fahrenheit

    signature = inspect.signature(fahrenheit)
    if (list(signature.parameters) != ["celsius"]
            or signature.parameters["celsius"].annotation is not int
            or signature.return_annotation is not float):
        raise TypeError("Expected fahrenheit(celsius: int) -> float")
    cases = (-273, 0, 26, 100)
    for celsius in cases:
        if type(fahrenheit(celsius)) is not float:
            raise TypeError(f"fahrenheit({celsius}) must return a float")
    return len(cases)


def lint():
    sources = sorted(HERE.glob("*.py"))
    for path in sources:
        source = path.read_text(encoding="utf-8")
        for number, line in enumerate(source.splitlines(), start=1):
            if line.rstrip() != line or "\t" in line or len(line) > 100:
                raise ValueError(f"{path}:{number}: trailing whitespace, tab or long line")
        for node in ast.walk(ast.parse(source, filename=str(path))):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                raise ValueError(f"{path}:{node.lineno}: bare except")
    return len(sources)


def test():
    suite = unittest.defaultTestLoader.discover(str(HERE))
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful() or result.skipped or result.expectedFailures:
        raise ValueError("All tests must pass without skips or expected failures")
    return result.testsRun


def live():
    runs = [("25", "77.0 F\n"), ("-5", "23.0 F\n")]
    for arg, expected in runs:
        run = subprocess.run(
            [sys.executable, "-I", "-B", str(HERE / "temperature.py"), arg],
            capture_output=True, text=True, check=True, timeout=10,
        )
        if run.stdout != expected or run.stderr:
            raise ValueError(f"Unexpected CLI output for {arg}: {run.stdout!r} {run.stderr!r}")
    return len(runs)


if __name__ == "__main__":
    check = os.environ["FACTORY_CHECK"]
    if sys.argv[1:] != [check]:
        raise ValueError("Wrong check adapter")
    count = {"typecheck": typecheck, "lint": lint, "test": test, "live": live}[check]()
    if count <= 0:
        raise ValueError("No work ran")
    report = {
        "check": check, "run_id": os.environ["FACTORY_RUN_ID"], "sha": os.environ["FACTORY_SHA"],
        "passed": count, "failed": 0, "skipped": 0,
    }
    with Path(os.environ["FACTORY_REPORT"]).open("x", encoding="utf-8") as stream:
        json.dump(report, stream)
