"""Build the private Python runtime the setup program ships for the helper tools.

Run from the repository root, with the same interpreter as every other build:

    python build_runtime.py
    python build_runtime.py --embed-zip C:\\path\\to\\python-X.Y.Z-embed-amd64.zip

What it does, in order:

1. Finds the Windows embeddable Python matching THIS interpreter's version and
   architecture: the zip named by --embed-zip, else a copy already cached in
   build/runtime-cache, else one downloaded from python.org into that cache.
   Matching the build interpreter is what lets step 4 use its own pip.
2. Unpacks it into build/runtime, replacing any earlier one.
3. Rewrites its ._pth file so Lib/site-packages is on the path. That file
   decides sys.path outright and leaves a script's own folder off it, which
   is why VoronTemps/app.py adds its own folder itself.
4. Installs requirements-tools.txt into Lib/site-packages with this
   interpreter's pip. The versions match, so pip picks matching wheels.
5. Proves the result: the runtime's own python.exe imports every library.
"""

from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

from app_spec import RUNTIME_PYTHON_NAME

REPO_ROOT = Path(__file__).resolve().parent
RUNTIME_DIR = REPO_ROOT / "build" / "runtime"
CACHE_DIR = REPO_ROOT / "build" / "runtime-cache"
REQUIREMENTS = REPO_ROOT / "requirements-tools.txt"
SITE_PACKAGES = Path("Lib", "site-packages")
EMBED_URL = "https://www.python.org/ftp/python/{version}/{name}"
PTH_SUFFIX = "._pth"
SITE_LINE = "import site"
COMMENT = "#"
PIN = "=="
DOWNLOAD_TIMEOUT_S = 120


def embed_name() -> str:
    """The embeddable package matching the interpreter running this build."""
    return f"python-{platform.python_version()}-embed-{platform.machine().lower()}.zip"


def embed_url() -> str:
    """Where python.org publishes that package."""
    return EMBED_URL.format(version=platform.python_version(), name=embed_name())


def find_embed_zip(given: Path | None) -> Path:
    """The embeddable zip to unpack: the one named, the cached one or a download."""
    if given is not None:
        if not given.is_file():
            raise SystemExit(f"no such file: {given}")
        return given
    cached = CACHE_DIR / embed_name()
    if cached.is_file():
        return cached
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {embed_url()}")
    partial = cached.with_suffix(".part")
    # A fixed https URL on python.org, built from this interpreter's version.
    with (
        urllib.request.urlopen(  # noqa: S310
            embed_url(), timeout=DOWNLOAD_TIMEOUT_S
        ) as response,
        open(partial, "wb") as out,
    ):
        shutil.copyfileobj(response, out)
    partial.replace(cached)
    return cached


def pth_lines(existing: list[str]) -> list[str]:
    """The ._pth file's entries with the libraries folder and site added.

    The standard-library zip and the runtime folder are kept as python.org
    wrote them; comments and any earlier site line are dropped.
    """
    kept = [
        line.strip()
        for line in existing
        if line.strip() and not line.strip().startswith(COMMENT)
        if line.strip() != SITE_LINE
    ]
    return [*kept, str(SITE_PACKAGES), SITE_LINE]


def rewrite_pth(runtime: Path) -> Path:
    """Put Lib/site-packages on the runtime's path; the ._pth file rewritten."""
    found = sorted(runtime.glob(f"*{PTH_SUFFIX}"))
    if len(found) != 1:
        raise SystemExit(f"expected one {PTH_SUFFIX} file in {runtime}, saw {found}")
    pth = found[0]
    lines = pth_lines(pth.read_text(encoding="utf-8").splitlines())
    pth.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return pth


def import_names(requirements: Path) -> list[str]:
    """The module each requirement is imported as: its name, in lower case."""
    names = []
    for line in requirements.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith(COMMENT):
            names.append(line.split(PIN, 1)[0].strip().lower())
    return names


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--embed-zip", type=Path, default=None)
    arguments = parser.parse_args(argv)

    archive = find_embed_zip(arguments.embed_zip)
    print(f"Unpacking {archive.name} into {RUNTIME_DIR}")
    shutil.rmtree(RUNTIME_DIR, ignore_errors=True)
    RUNTIME_DIR.mkdir(parents=True)
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(RUNTIME_DIR)
    print(f"Rewrote {rewrite_pth(RUNTIME_DIR).name}")

    target = RUNTIME_DIR / SITE_PACKAGES
    install = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "--no-warn-script-location",
        "--target",
        str(target),
        "-r",
        str(REQUIREMENTS),
    ]
    print("Running:", " ".join(install))
    # Built from constants in this file and this interpreter's own path.
    subprocess.check_call(install, cwd=REPO_ROOT)  # noqa: S603

    names = import_names(REQUIREMENTS)
    probe = [str(RUNTIME_DIR / RUNTIME_PYTHON_NAME), "-c", f"import {', '.join(names)}"]
    result = subprocess.run(probe, check=False)  # noqa: S603
    if result.returncode != 0:
        print(f"the runtime could not import {names}", file=sys.stderr)
        return 1
    print(f"Runtime ready at {RUNTIME_DIR}; imports {', '.join(names)}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
