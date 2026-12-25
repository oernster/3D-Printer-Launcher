"""Stage what the setup program installs, as one zip plus a manifest.

The payload is the launcher exe, the private runtime, the three tool folders,
the shared modules the tools import from the launcher root and the few files
the launcher reads beside itself. A tool folder's own user files (the saved
webcam password, the logs) are never shipped: they are the same files an
update keeps, so one rule, actions.kept, decides both.

buildinstaller.py runs this after building the runtime; on its own, from the
repository root, it needs buildexe.py and buildinstaller.py to have run:

    python -m installer.build_payload
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import zipfile
from collections.abc import Iterator

from app_spec import RUNTIME_DIR_NAME, RUNTIME_PYTHON_NAME, TOOL_DIR_NAMES
from config import EXAMPLE_CONFIG_FILENAME
from installer.actions import kept
from installer.paths import GPL_ASSET, LICENCE_ASSET, PAYLOAD_ZIP, STAGE_DIR
from version import APP_NAME, EXE_NAME, VERSION_FILENAME, read_version

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXE = ROOT / "dist" / EXE_NAME
RUNTIME = ROOT / "build" / RUNTIME_DIR_NAME
STAGE = ROOT / STAGE_DIR
ARCHIVE = STAGE / PAYLOAD_ZIP
MANIFEST = STAGE / "manifest.json"

# The launcher-root modules the tools import (tests/test_payload.py reads the
# tools and fails when one imports a root module missing from here).
SHARED_MODULES = ("moonraker.py", "moonraker_client.py", "webcam_credentials.py")
# Files the launcher reads beside itself: its version, the licence its About
# box opens, the GPL that licence builds on and the template a first run copies
# the configuration from.
ROOT_FILES = (
    VERSION_FILENAME,
    str(LICENCE_ASSET),
    str(GPL_ASSET),
    EXAMPLE_CONFIG_FILENAME,
)
# Never shipped from a tool folder: bytecode and the folder's own git rules.
SKIPPED_PARTS = ("__pycache__",)
SKIPPED_PREFIX = "."
DIGEST_CHUNK = 1024 * 1024
BYTES_PER_MIB = 1024 * 1024


def tool_files(root: pathlib.Path) -> Iterator[pathlib.PurePosixPath]:
    """Every file a tool folder ships, by its path from the launcher root."""
    for name in TOOL_DIR_NAMES:
        for item in sorted((root / name).rglob("*")):
            if not item.is_file():
                continue
            relative = pathlib.PurePosixPath(item.relative_to(root).as_posix())
            if any(part in SKIPPED_PARTS for part in relative.parts):
                continue
            if relative.name.startswith(SKIPPED_PREFIX) or kept(relative):
                continue
            yield relative


def entries(root: pathlib.Path) -> Iterator[tuple[pathlib.Path, str]]:
    """Every file in the payload: where it comes from and its name inside."""
    yield EXE, EXE_NAME
    for name in (*SHARED_MODULES, *ROOT_FILES):
        yield root / name, name
    for relative in tool_files(root):
        yield root / relative, str(relative)
    for item in sorted(RUNTIME.rglob("*")):
        if item.is_file():
            inside = (
                pathlib.PurePosixPath(RUNTIME_DIR_NAME)
                / item.relative_to(RUNTIME).as_posix()
            )
            yield item, str(inside)


def digest(path: pathlib.Path) -> str:
    """A checksum of the archive, so the manifest describes what it ships."""
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(DIGEST_CHUNK), b""):
            hasher.update(block)
    return hasher.hexdigest()


def exe_need() -> str | None:
    """The launcher exe and the command that builds it; None once it is built."""
    return None if EXE.is_file() else f"{EXE} (run python buildexe.py)"


def missing() -> list[str]:
    """What has to be built first, said as the command that builds it."""
    needs = [need for need in (exe_need(),) if need is not None]
    if not (RUNTIME / RUNTIME_PYTHON_NAME).is_file():
        needs.append(f"{RUNTIME} (built by python buildinstaller.py)")
    return needs


def main() -> int:
    """Zip the payload and write a manifest beside it."""
    needs = missing()
    if needs:
        for need in needs:
            print(f"missing {need}", file=sys.stderr)
        return 1
    STAGE.mkdir(parents=True, exist_ok=True)
    ARCHIVE.unlink(missing_ok=True)
    files = 0
    with zipfile.ZipFile(ARCHIVE, "w", zipfile.ZIP_DEFLATED) as bundle:
        for source, inside in entries(ROOT):
            bundle.write(source, inside)
            files += 1
    MANIFEST.write_text(
        json.dumps(
            {
                "app": APP_NAME,
                "version": read_version(),
                "files": files,
                "archive": ARCHIVE.name,
                "sha256": digest(ARCHIVE),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    size = ARCHIVE.stat().st_size / BYTES_PER_MIB
    print(f"payload {ARCHIVE} ({size:.0f} MiB, {files} files)")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
