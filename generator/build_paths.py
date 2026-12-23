"""Repository-relative locations shared by the generator and build driver.

String constants retain a trailing separator for the original modules, which
concatenate filenames. Path constants are available to new code and tests.
"""

import os
from pathlib import Path

GENERATOR = Path(__file__).resolve().parent
ROOT = GENERATOR.parent
OUT_PATH = GENERATOR / "out"
SRC_PATH = GENERATOR / "src"
FONTS_PATH = ROOT / "fonts"
CANVAS_PATH = ROOT / "canvas"
PROJECT_PATH = CANVAS_PATH / "project"
ASSETS_PATH = CANVAS_PATH / "assets"
PDF_PATH = ROOT / "pdf"
PREVIEW_PATH = OUT_PATH / "prev"

GRIM = str(GENERATOR) + os.sep
OUT = str(OUT_PATH) + os.sep
SRC = str(SRC_PATH) + os.sep
FONTDIR = str(FONTS_PATH) + os.sep
SCR = str(ROOT) + os.sep


def ensure_directories():
    """Create only generated-output directories; source assets must already exist."""
    for path in (OUT_PATH, OUT_PATH / "text", OUT_PATH / "etext", PREVIEW_PATH, PDF_PATH):
        path.mkdir(parents=True, exist_ok=True)


def require_sources():
    """Fail early with actionable paths instead of obscure file-open errors."""
    required = {
        "Revision 5 source": SRC_PATH / "rev5_sections.json",
        "font directory": FONTS_PATH,
        "canvas project": PROJECT_PATH,
        "canvas assets": ASSETS_PATH,
    }
    missing = [f"{label}: {path}" for label, path in required.items() if not path.exists()]
    if missing:
        raise FileNotFoundError("missing repository inputs:\n" + "\n".join(missing))
