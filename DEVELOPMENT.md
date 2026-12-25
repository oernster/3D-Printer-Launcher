# PrintNexus: Developer Guide

This document is for contributors and power users who want to build or modify
the launcher and its setup program themselves. End-users can simply download
the setup program from this repository's GitHub Releases page and follow
[`README.md`](README.md).


## 1. Project overview

- Launcher entry point: [`main.py`](main.py)
- Version, read from the `VERSION` file: [`version.py`](version.py)
- Tool specification and path handling: [`app_spec.py`](app_spec.py)
- Persistent tool/printer config model: [`config.py`](config.py) (see `ToolEntry`, `load_tools_config()`)
- Main window UI: [`main_window.py`](main_window.py)
- The menu bar (File, Settings, About), its order and its wording: [`menus.py`](menus.py)
- The tray of picture buttons across the top, its order and its toggle: [`top_tray.py`](top_tray.py)
- How a tray button wears its picture (crop, scale by height, cache, fallback to words): [`tray_icons.py`](tray_icons.py)
- The strip along the foot of the window with the donate button, three quarters of the tray's height: [`bottom_tray.py`](bottom_tray.py); the address lives in [`version.py`](version.py)
- Handing a link to the desktop's browser, the seam the donate tests stand in front of: [`links.py`](links.py)
- The dialog whose text reads itself, under a note with Close below; About is one, sized as a count of text lines so its credits overflow under any font: [`reading_dialog.py`](reading_dialog.py)
- The licence dialog, a reading dialog over the licence file, shared with the setup program: [`licence_dialog.py`](licence_dialog.py)
- How it works, a reading dialog over a guide to the window that shows each tray picture inline beside what it does: [`help_guide.py`](help_guide.py)
- The gentle auto-scroll the licence, the guide and About read themselves with: [`auto_scroller.py`](auto_scroller.py)
- Per-tool runner widget: [`runner_widget.py`](runner_widget.py)
- Tools/printers management dialog: [`manage_tools_dialog.py`](manage_tools_dialog.py)
- The dialog's per-entry editor form: [`tool_form.py`](tool_form.py)
- Webcam helper credentials file handling: [`webcam_credentials.py`](webcam_credentials.py)
- Update check, Qt-free half (version logic, GitHub adapter, skip persistence): [`update_check.py`](update_check.py)
- Update check, Qt half (timers, worker thread, prompt, About menu entry): [`update_check_ui.py`](update_check_ui.py); installed by the entrypoint only, so windows built in tests never start timers or touch the network
- Shared styling: [`styles.py`](styles.py)
- Builds the launcher exe: [`buildexe.py`](buildexe.py)
- Builds the setup program, private runtime included: [`buildinstaller.py`](buildinstaller.py)

Shared between the launcher and the bundled tools:

- Moonraker URL handling, standard library only:
  [`moonraker.py`](moonraker.py)
- The async Moonraker client, which needs `aiohttp`:
  [`moonraker_client.py`](moonraker_client.py)

The split matters: [`moonraker.py`](moonraker.py) is imported by the launcher,
so keeping `aiohttp` out of it keeps `aiohttp` out of the Nuitka build.

At runtime `config.enabled_specs()` in [`config.py`](config.py) builds the
list of tools from the user's configuration:

- Qidi Temps: [`qidi-temps/app.py`](qidi-temps/app.py)
- Qidi `webcamd` restart: [`qidiwebcamdrestart/webcamdrestart.py`](qidiwebcamdrestart/webcamdrestart.py)
- Voron Temps: [`VoronTemps/app.py`](VoronTemps/app.py), with its Moonraker
  reading logic in [`VoronTemps/fetcher.py`](VoronTemps/fetcher.py)

Each temperature dashboard also has its own README with background and
one-off usage: [`qidi-temps/README.md`](qidi-temps/README.md) and
[`VoronTemps/README.md`](VoronTemps/README.md).

Each bundled tool runs as its own process and inserts the launcher root into
`sys.path` before importing the shared modules. [`VoronTemps/app.py`](VoronTemps/app.py)
also inserts its own folder, for its `fetcher` module: the private runtime's
`._pth` file leaves a script's own folder off `sys.path` (section 4.2). That is
why those files carry an `E402` exemption in both [`.flake8`](.flake8) and
[`pyproject.toml`](pyproject.toml).

The base directory detection and log-file naming live in
`app_spec._compute_base_dir()` and `AppSpec` in [`app_spec.py`](app_spec.py).


### 1.1 Versioning

`VERSION` at the repository root is the single source of truth. Nothing else
holds a version string:

- [`version.py`](version.py) reads it, falling back to `0.0.0-dev` when the
  file is unreadable.
- [`pyproject.toml`](pyproject.toml) declares it dynamically from the same
  file.
- Both build scripts read it and stamp it into the executable's metadata.
- The application shows it in the window title and under **About → About**, so
  a bug report can carry it.

To release, change `VERSION` and nothing else.


### 1.2 Verification gate

Install the tooling with `pip install -r requirements-dev.txt`, then:

```powershell
python -m black --check .
python -m flake8 .
python -m ruff check .
python -m pytest
```

All four must pass. The Qt tests run offscreen via `QT_QPA_PLATFORM`, so no
display is needed and the application is never launched.

The same four commands run in CI on every push and pull request, from
[`.github/workflows/gate.yml`](.github/workflows/gate.yml), on `windows-latest`
against Python 3.11 (the floor in `pyproject.toml`) and 3.13. Each command is
its own step, so a red run names which one failed. Change one list and change
the other.

[`tests/test_module_size.py`](tests/test_module_size.py) enforces a 400-line
cap per module. When a module breaches it, split it rather than raising the
cap.


## 2. Development environment setup (Windows)

These instructions assume Windows 10/11 and PowerShell.

1. Install Python 3.11+ from https://www.python.org/.
2. Clone the repository:

   ```powershell
   git clone <this-repo-url>
   cd PrintNexus
   ```

3. Create and activate a virtual environment:

   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

4. Install runtime dependencies and build-time tools:

   ```powershell
   pip install --upgrade pip
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```

   `requirements.txt` pins every package of a working environment to an exact
   version, transitive dependencies included: `PySide6` for the launcher plus
   the tooling. It begins by including
   [`requirements-tools.txt`](requirements-tools.txt), which names the
   libraries the helper tools import (`aiohttp`, `Flask` with its `async`
   extra, `paramiko`, `waitress`) plus `asgiref`, the package that extra
   installs, pinned so the runtime matches the `venv`. It names nothing else,
   because the setup build installs exactly that file into the private runtime
   it ships (section 4.2).
   `requirements-dev.txt` names the verification tooling (`black`, `flake8`,
   `ruff`, `pytest`) described in section 1.2 plus `Nuitka` for packaging.

The dashboards are Flask apps served by a production WSGI server (Waitress), so
there is no Flask development server involved at runtime.

Nuitka may require Microsoft C++ Build Tools (MSVC) to be installed. If Nuitka
complains about missing compilers, install the "Desktop development with C++"
workload via Visual Studio or the standalone Build Tools.


## 3. Running the launcher from source

With the `venv` activated, you can run the launcher directly:

```powershell
python main.py
```

The launcher window should appear and you can start/stop the three tools from
there. Logs are written to `launcher_*.log` files in each tool's project
directory by `AppRunner._log()` in [`runner_widget.py`](runner_widget.py).

On Windows, Stop escalates to a hard kill quickly to ensure the dashboard port
is actually released (so you don't end up with a "stopped" card while the web
server is still listening): `AppRunner.stop()` in [`runner_widget.py`](runner_widget.py).


## 4. Building the release

The build is two scripts, run in this order from the project root with your
`venv` activated:

```powershell
python buildexe.py
```

```powershell
python buildinstaller.py
```

The first builds the launcher exe; the second packs it into the setup program
users download. The release is Windows only.

### 4.1 The launcher exe

[`buildexe.py`](buildexe.py) will:

1. Check Nuitka is installed, before anything is touched.
2. Remove any existing `dist/` directory.
3. Invoke Nuitka as a module with:
   - `--onefile`
   - `--enable-plugin=pyside6`
   - `--windows-console-mode=disable`
   - `--windows-icon-from-ico=filament.ico`
   - `--product-name` and `--file-description` from [`version.py`](version.py)
   - `--product-version` and `--file-version`, both derived from the `VERSION`
     file
   - `--include-data-dir=assets=assets`, the artwork the tray buttons wear
     (the sun and moon named once in [`styles.py`](styles.py), the donate
     mark in [`bottom_tray.py`](bottom_tray.py), the rest in
     [`top_tray.py`](top_tray.py))
   - `qt_trim_flags()`: `--noinclude-dlls` patterns that leave out the Qt
     plugins and libraries the PySide6 plugin bundles by default but nothing
     here uses (every image format but ICO, the SVG icon engine, the TLS
     backends, every platform but `qwindows`, plus `Qt6Pdf`, `Qt6Network` and
     `Qt6Svg`), plus `--nofollow-import-to=PySide6.QtNetwork`. The setup
     program builds with the same flags. Each is explained beside its constant
     in [`buildexe.py`](buildexe.py).
   - `--output-dir=dist`
   - `--output-filename=PrintNexus.exe`
   - Entry script: [`main.py`](main.py)

On success you will get `dist\PrintNexus.exe`.

### 4.2 The setup program

The release users download is `PrintNexus-Setup.exe`: one file that
installs the launcher, the three tool folders and a private Python for the
tools, per user and without administrator rights.
[`buildinstaller.py`](buildinstaller.py) will:

1. Check Nuitka is installed and `dist\PrintNexus.exe` is built,
   before anything is touched or downloaded.
2. Build `build\runtime`, the private Python the tools run on:
   1. Find the Windows embeddable Python matching the version and architecture
      of the interpreter running the build: the zip named by `--embed-zip`,
      else a copy cached in `build\runtime-cache`, else one downloaded from
      python.org into that cache.
   2. Unpack it into `build\runtime`.
   3. Rewrite its `._pth` file so `Lib\site-packages` is on the path. That file
      decides `sys.path` outright and leaves a script's own folder off it,
      which is why [`VoronTemps/app.py`](VoronTemps/app.py) adds its own
      folder itself.
   4. Install [`requirements-tools.txt`](requirements-tools.txt) into
      `Lib\site-packages` with the build interpreter's own pip.
   5. Remove what the tools never load: `invoke`, `pycparser` and `cffi`
      (installed because a library declares them), pip's console scripts in
      `Lib\site-packages\bin` and `sqlite3`. The constants above
      `prune_runtime()` in [`buildinstaller.py`](buildinstaller.py) give the
      reason for each.
   6. Prove the result: the runtime's `python.exe` must import every library
      in `requirements-tools.txt`, else the build stops. It runs after the
      removal, so it also proves nothing removed was needed.
3. Stage the payload with
   [`installer/build_payload.py`](installer/build_payload.py): the launcher
   exe, the runtime, the tool folders, the shared modules the tools import from
   the launcher root, `VERSION`, `LICENSE`, `LICENSE-GPL-3.0.txt` and the
   configuration template,
   zipped under `build\installer-stage`. A tool folder's saved webcam password
   and logs are never shipped.
4. Compile [`installer/app.py`](installer/app.py) into one file carrying that
   payload, the icon, the header mark, the toggle artwork, the licence and the
   licence picture its Licence button wears. Nuitka runs on one job per core,
   capped at eight: above that, compressing the payload ran out of memory.
5. Move it to `dist-installer\PrintNexus-Setup.exe`.

To build from an embeddable zip you already have, rather than the cached or
downloaded one:

```powershell
python buildinstaller.py --embed-zip C:\path\to\python-3.13.0-embed-amd64.zip
```

Everything staged sits under `build\`, which the gate's linters and the module
size test skip, so the third-party code in the runtime is never read by them.

The setup program follows the house model (Stellody's installer is the
reference): one reading of the machine decides whether this run installs,
updates, goes back a version or manages a matching install; work happens on its
own progress screen; every path ends in a verdict. Before touching any file it
checks for a running launcher and for any helper tool still running from the
install's `runtime` folder, since a tool outlives a launcher that is ended by
force. An update removes what the previous version shipped but keeps the saved
webcam password and the tool logs. Each step is written to
`%TEMP%\printnexus-setup.log`.


## 5. Expected folder layout for releases

Path resolution is centralised in `_compute_base_dir()` in [`app_spec.py`](app_spec.py). When
running as a Nuitka onefile executable, the launcher:

1. Starts from `sys.argv[0]` (the path of the `.exe`).
2. Probes both the executable's directory and its parent directory for the
   three tool folders `qidi-temps/`, `qidiwebcamdrestart/` and `VoronTemps/`.
3. Picks the first directory that contains all three.

These layouts are supported out-of-the-box:

1. **Development / repo layout** (what you have in Git):

   ```text
   PrintNexus/
     main.py
     app_spec.py
     main_window.py
     runner_widget.py
     styles.py
     requirements.txt
     venv/
     qidi-temps/
     qidiwebcamdrestart/
     VoronTemps/
   ```

2. **Packaged layout** (after Nuitka build):

   ```text
   dist/
     PrintNexus.exe
   qidi-temps/
   qidiwebcamdrestart/
   VoronTemps/
   venv/
   ```

or alternatively:

```text
PrintNexus.exe
qidi-temps/
qidiwebcamdrestart/
VoronTemps/
venv/
```

3. **Installed layout** (what the setup program writes, section 4.2):

   ```text
   %LOCALAPPDATA%\Programs\PrintNexus\
     PrintNexus.exe
     moonraker.py, moonraker_client.py, webcam_credentials.py
     VERSION, LICENSE, LICENSE-GPL-3.0.txt, tools_config.example.json
     qidi-temps\
     qidiwebcamdrestart\
     VoronTemps\
     runtime\
     _uninstall\PrintNexus-Setup.exe
   ```

   The tools run on `runtime\python.exe`, which `AppSpec.tool_python` in
   [`app_spec.py`](app_spec.py) prefers over any `venv`.

When publishing a new release, attach `PrintNexus-Setup.exe` from
`dist-installer\`. It is the whole distribution: users need neither the tool
folders nor a `venv` of their own. The download page links the asset by that
name through GitHub's latest-release redirect, so the release must carry it.


## 6. Modifying or adding tools/printers

Available tools/printers are configured through the Manage dialog and the
per-user configuration file, not hard-coded in `main.py`.

Non-programmer note: if your goal is just "add my printer", use the launcher UI
(Settings → Manage Printers / Tools). You only need the sections below if you
want to share a pre-made configuration or you are changing what sensors the
dashboards display.

### 6.1 Where the configuration lives

The live configuration is per user and is **not** in the repository:

- Windows: `%APPDATA%\PrintNexus\tools_config.json`
- Everything else: `$XDG_CONFIG_HOME/PrintNexus/tools_config.json`,
  falling back to `~/.config/PrintNexus/tools_config.json`

**File → Open Configuration Folder** opens it. Set the
`PRINTNEXUS_CONFIG_DIR` environment variable to override the location,
which is what the tests do.

[`tools_config.example.json`](tools_config.example.json) is the tracked
template. It holds placeholder addresses only, is copied to the per-user
location on first run and is never written to. On first run a configuration
kept under the former name (`FORMER_APP_DIR_NAMES` in [`config.py`](config.py))
is carried across first, then one left beside the application by an older
version; either is copied once and the original left alone. A directory named
by `PRINTNEXUS_CONFIG_DIR` takes nothing from a former name.

The setup program does not find an install made under the former name: it has
its own folder and its own uninstall record, so the two sit side by side until
the old one is removed from Windows' Apps list.

### 6.2 Editing via JSON

- Structure is defined by `config.ToolEntry` in [`config.py`](config.py).
- `config.enabled_specs()` and `MainWindow._reload_tools_from_config()` consume
  the file and build corresponding `AppSpec` instances (see [`app_spec.py`](app_spec.py)).

Each entry allows you to configure:

- `label`: UI name of the card.
- `project_dir` and `script`: which backend to run.
- `kind`: `"normal"` vs `"oneshot"` (affects Start/Stop buttons).
- `enabled`: whether the card appears in the launcher.
- `moonraker_host`: the printer's hostname or IP address, nothing more.
- `moonraker_api_port`: the TCP port Moonraker listens on, default `7125`.
- `dashboard_port`: the local port this tool's own web dashboard binds.

The full Moonraker query URL is **derived** from `moonraker_host` and
`moonraker_api_port`, so there is no stored URL that can disagree with the
stored port. Older configurations that hold a `moonraker_url` (and the former
`moonraker_port` name for the dashboard port) are still read and converted on
load.

### 6.3 Editing via the Manage dialog

For most cases you should prefer the UI:

- Open **Settings → Manage Printers / Tools** or press the Manage button in
  the tray across the top of the window.
- Edit the fields as described in [`CONFIGURING.md`](CONFIGURING.md).
- Press **Save changes**: the launcher reloads the config and rebuilds its
  `AppRunner` cards live.

### 6.4 Code-level changes

Every tool runs on the one Python `AppSpec.tool_python` finds in
[`app_spec.py`](app_spec.py): the installed copy's private runtime, else the
source checkout's `venv`. A tool that needs another library therefore adds it,
pinned, to [`requirements-tools.txt`](requirements-tools.txt), which both the
`venv` (through `requirements.txt`) and the runtime the setup build makes are
installed from. [`tests/test_payload.py`](tests/test_payload.py) fails when that
file disagrees with the tools' own imports; it also fails when a shared root
module a tool imports is missing from the payload.


## 7. Licensing

The project's license is stored in [`LICENSE`](LICENSE). The launcher UI
includes an **About → View licence** action wired up in
`MainWindow.open_license()` in [`main_window.py`](main_window.py), which shows
that file in the launcher's own dialog. The dialog is
[`licence_dialog.py`](licence_dialog.py), shared with the setup program's
Licence button (which wears the launcher's licence picture) and sized to the
licence's longest line.

When redistributing binaries you must ship that license file alongside your
executable to comply with the LGPL-3 terms.

