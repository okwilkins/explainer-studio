"""Check generated Python files together without modifying them."""

import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor

_CHECKS = (("ruff", "check"), ("ruff", "format", "--check"), ("ty", "check"))


def _run(command: tuple[str, ...]) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )


def main() -> int:
    """Run all checks, show diagnostics in order and fail if any check fails."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", help="Python files to check")
    files = parser.parse_args().files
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
