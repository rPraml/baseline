#!/usr/bin/env python3
"""Check or format tracked Java/XML files using the selected IntelliJ image."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FORMAT = ROOT / "spikes/java25/qodana/format"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "write"))
    parser.add_argument("--repo", type=Path, default=ROOT, help="checkout to format; style remains Baseline's")
    args = parser.parse_args()
    root = args.repo.resolve()
    try:
        listing = subprocess.run(["git", "ls-files", "-z", "--cached", "--", "*.java", "*.xml"],
                                 cwd=root, check=True, stdout=subprocess.PIPE).stdout
        paths = sorted({Path(os.fsdecode(p)) for p in listing.split(b"\0") if p})
        # Build outputs are never formatter inputs, even if accidentally tracked.
        paths = [p for p in paths if not any(part in {"target", ".git"} for part in p.parts)]
        if not paths:
            raise ValueError("no tracked Java or XML files in scope")
        originals = {}
        with tempfile.TemporaryDirectory(prefix="baseline-format-") as temporary:
            stage = Path(temporary)
            for path in paths:
                source = root / path
                # Reject symlinks in every component, including the file itself.
                if any((root / Path(*path.parts[:i])).is_symlink() for i in range(1, len(path.parts) + 1)):
                    raise ValueError(f"symlink in formatter scope: {path}")
                if not source.is_file():
                    raise ValueError(f"tracked file missing or not regular: {path}")
                originals[path] = source.read_bytes()
                dest = stage / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(originals[path])
            result = subprocess.run([str(FORMAT), args.mode, str(stage)], check=False)
            if result.returncode:
                return result.returncode
            if args.mode == "write":
                # Refuse to overwrite concurrent edits or redirected paths.
                for path in paths:
                    source = root / path
                    if (any((root / Path(*path.parts[:i])).is_symlink() for i in range(1, len(path.parts) + 1))
                            or not source.is_file() or source.read_bytes() != originals[path]):
                        raise ValueError(f"source changed during formatting: {path}")
                for path in paths:
                    data = (stage / path).read_bytes()
                    if data != originals[path]:
                        (root / path).write_bytes(data)
        return 0
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"formatter error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
