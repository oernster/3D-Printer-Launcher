"""Finding what holds the install's files, against a real process table.

`running.close` is deliberately never called here: it ends every launcher by
image name, which would end the copy of whoever runs the suite.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys

import pytest

from installer import processes, running
from version import EXE_NAME

ON_WINDOWS = sys.platform == "win32"
SLEEP_S = 30


class TestCommands:
    def test_no_command_ever_touches_the_process_tree(self):
        for command in (
            running.tasklist_arguments(),
            running.taskkill_arguments(),
            running.end_pid_arguments(1234),
        ):
            assert "/t" not in [part.lower() for part in command]

    def test_the_launcher_is_ended_by_its_image_name(self):
        assert running.taskkill_arguments()[-1] == EXE_NAME

    def test_tasklists_no_match_line_is_not_a_match(self):
        none = "INFO: No tasks are running which match the specified criteria."
        assert not running.names_a_process(none)
        assert running.names_a_process(f"{EXE_NAME}   4242 Console   1  9,000 K")


class TestFamily:
    def test_every_descendant_is_found(self):
        parents = {2: 1, 3: 2, 4: 1, 9: 8}
        assert processes.family(1, parents) == {1, 2, 3, 4}

    def test_a_reused_pid_cycle_ends(self):
        assert processes.family(1, {1: 2, 2: 1}) == {1, 2}


class TestInside:
    def test_a_path_below_is_inside(self, tmp_path):
        assert processes.is_inside(tmp_path, tmp_path / "a" / "b")

    def test_climbing_out_is_not(self, tmp_path):
        assert not processes.is_inside(tmp_path / "a", tmp_path / "a" / ".." / "b")


@pytest.mark.skipif(not ON_WINDOWS, reason="the process table is read on Windows")
class TestOccupants:
    @pytest.fixture
    def child(self):
        process = subprocess.Popen(  # noqa: S603 - this interpreter, fixed code
            [sys.executable, "-c", f"import time; time.sleep({SLEEP_S})"]
        )
        yield process
        process.kill()
        process.wait()

    def test_the_table_holds_this_process(self):
        import os

        assert os.getpid() in {row.pid for row in processes.table()}

    def test_a_python_running_from_the_folder_is_found(self, child):
        folder = pathlib.Path(sys.executable).parent
        assert child.pid in running.occupants(folder)

    def test_a_python_running_from_elsewhere_is_not(self, child, tmp_path):
        assert child.pid not in running.occupants(tmp_path)

    def test_its_image_path_is_read(self, child):
        image = processes.image_path(child.pid)
        assert image is not None
        assert image.name.lower() == pathlib.Path(sys.executable).name.lower()
