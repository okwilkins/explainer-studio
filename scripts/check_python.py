"""Check generated Python files together, optionally preparing them first."""

import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_CHECKS = (("ruff", "check"), ("ruff", "format", "--check"), ("ty", "check"))


def _run(command: tuple[str, ...]) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )


def main() -> int:
    """Run all checks, show diagnostics in order and fail if any check fails."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Sort imports and format the named Python files before checking.",
    )
    parser.add_argument("files", nargs="+", help="Python files to check")
    args = parser.parse_args()
    files = args.files

    if args.fix:
        for name in files:
            path = Path(name)
            if path.suffix != ".py" or path.is_symlink() or not path.is_file():
                parser.error(f"--fix requires regular .py files: {name}")

        # Finish both writes before the parallel readers start.
        for step in (("check", "--select", "I001", "--fix"), ("format",)):
            result = subprocess.run(["ruff", *step, "--", *files])
            if result.returncode:
                return result.returncode

    commands = [(*check, "--", *files) for check in _CHECKS]

    failed = False
    with ThreadPoolExecutor(max_workers=len(commands)) as pool:
        for check, result in zip(
            _CHECKS, pool.map(_run, commands), strict=True
        ):
            if result.returncode:
                failed = True
                print(" ".join(check))
                print(result.stdout.decode(errors="replace").rstrip())

    if not failed:
        print("Lint, formatting and types passed.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
