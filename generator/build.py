#!/usr/bin/env python3
"""Build the Grimoire from any checkout without editing workspace paths.

Default: rebuild e-reader text and the PDF from the checked-in canvas assets.
Use ``all`` to also regenerate the legacy plates and canvas text leaves.
"""

import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys

from build_paths import GENERATOR, ROOT, ensure_directories, require_sources

PLATE_COMMANDS = (
    ("page1.py",),
    ("page2.py",),
    ("page3.py",),
    ("build_v2.py", "viii"),
    ("build_v2.py", "iii"),
    ("build_v2.py", "xiii"),
    ("build_v2.py", "ii"),
    ("build_v2.py", "iv"),
    ("build_v2.py", "vi"),
    ("build_v2.py", "xi"),
    ("build_v2.py", "slips"),
)
STAGE_COMMANDS = {
    "plates": PLATE_COMMANDS + (("build_text.py",),),
    "etext": (("build_etext.py",),),
    "pdf": (("build_etext.py",), ("make_pdf.py",)),
}
STAGE_COMMANDS["all"] = STAGE_COMMANDS["plates"] + STAGE_COMMANDS["pdf"]
PYTHON_DEPENDENCIES = {
    "plates": ("PIL", "cairosvg", "shapely", "fontTools"),
    "etext": ("PIL", "cairosvg", "shapely", "fontTools"),
    "pdf": ("PIL", "cairosvg", "shapely", "fontTools", "pypdf", "playwright"),
}
PYTHON_DEPENDENCIES["all"] = PYTHON_DEPENDENCIES["pdf"]


def commands_for(stage):
    return STAGE_COMMANDS[stage]


def check_dependencies(stage):
    missing = [name for name in PYTHON_DEPENDENCIES[stage] if importlib.util.find_spec(name) is None]
    if stage in {"pdf", "all"} and shutil.which("qpdf") is None:
        missing.append("qpdf (system executable)")
    if missing:
        raise RuntimeError("missing build dependencies: " + ", ".join(missing))


def run_commands(stage, dry_run=False, runner=subprocess.run):
    """Run each stage in a fresh process with deterministic hash ordering."""
    commands = commands_for(stage)
    if dry_run:
        for command in commands:
            print("python3", str(Path("generator") / command[0]), *command[1:])
        return []
    ensure_directories()
    require_sources()
    check_dependencies(stage)
    environment = os.environ.copy()
    environment["PYTHONHASHSEED"] = "0"
    environment["PYTHONPATH"] = str(GENERATOR) + (
        os.pathsep + environment["PYTHONPATH"] if environment.get("PYTHONPATH") else ""
    )
    results = []
    for command in commands:
        argv = [sys.executable, str(GENERATOR / command[0]), *command[1:]]
        print("+", " ".join(str(part) for part in argv), flush=True)
        results.append(runner(argv, cwd=ROOT, env=environment, check=True))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=tuple(STAGE_COMMANDS), nargs="?", default="pdf")
    parser.add_argument("--dry-run", action="store_true", help="print commands without checking inputs or running them")
    args = parser.parse_args(argv)
    try:
        run_commands(args.stage, args.dry_run)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"build failed: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
