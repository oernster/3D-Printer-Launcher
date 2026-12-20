# PrintNexus

> **Commercial licences available.** PrintNexus is free and open source under the LGPL-3.0. If those terms do not suit what you are building, a commercial licence can be bought from me separately. It covers my own code; PySide6 (LGPL-3.0) and the other third-party libraries keep their own licences. See [commercial licensing](https://ernster.dev/commercial-licensing.html).

<img width="1314" height="751" alt="{56F2392A-F4FB-4848-AA1E-2DFB0C938970}" src="https://github.com/user-attachments/assets/7c754947-c6b3-4b80-91bf-7af26788301f" />

<img width="1014" height="651" alt="{DA949606-A2CB-435C-BF8C-0D1F7CAD39E2}" src="https://github.com/user-attachments/assets/33d097ca-4289-4d00-88c3-61ed2024ff70" />

<img width="1213" height="916" alt="{4F17803B-67BC-4657-9C28-D8450556E20F}" src="https://github.com/user-attachments/assets/43a91c0e-568d-4ac2-86d6-d096feb4b492" />

If you want to change which sensors are shown or set up a new dashboard for a
different printer, see the setup guide at the repo root:
[`SETUP_NEW_PRINTER.md`](SETUP_NEW_PRINTER.md).

Non-programmer note: you can add a new printer from the launcher UI (no code).
Only follow the "customising sensors" parts of [`SETUP_NEW_PRINTER.md`](SETUP_NEW_PRINTER.md)
if your dashboard loads but some sensor values are missing.

PrintNexus, formerly 3D-Printer-Launcher, is a small Windows launcher for my
3D-printer helper tools:

- Qidi temperature dashboard (Flask app served by Waitress WSGI)
- Voron/Generic Klipper temperature dashboard (Flask app served by Waitress WSGI)
- Qidi `webcamd` SSH restart helper

The launcher is a single windowed app (PySide6/Qt) that starts each tool as its
own process, shows live log output and gives quick access to log files and
project folders. An installed copy runs the tools on the private Python that
setup puts beside it; a source checkout runs them on its `venv`. The list of
printers/tools and their Moonraker settings is configurable from the UI.

The launcher also checks for updates: shortly after launch and once a day
while running, it asks GitHub anonymously whether a newer published release
exists, with About > Check for updates doing the same on demand. If one is
found you choose Download, Skip this version or Later; a skipped version
never prompts again and a failed check stays silent. Beyond that check, the
only outbound traffic is to your own printers: the dashboards query Moonraker
and the webcam helper connects over SSH. The donate button hands its page to
your browser rather than fetching anything itself.

End-users are expected to download the setup program from this repository's
GitHub Releases page (section 2). Building from source is optional and is
documented separately in [`DEVELOPMENT.md`](DEVELOPMENT.md).

See [`TECH_DEBT.md`](TECH_DEBT.md) for what is still open, what is deliberately left and what
only looks like debt.


## Who it is for and who it is not for

It is for someone running Qidi or Voron/Klipper printers on Windows who wants one
window to start their temperature dashboards, watch live log output and reach the log
files and project folders without hunting for them. The printer list and its Moonraker
settings are editable from the UI, so adding another printer needs no code.

It is not a slicer and not a printer control surface: Mainsail and Fluidd already do
that job, so this launcher sits alongside them rather than replacing them. It needs
Moonraker reachable on your network to show any temperature at all. The packaged
release is Windows-only. The bundled tools are the author's own set (two temperature
dashboards plus a Qidi `webcamd` SSH restart helper), so a printer outside that shape
means configuring sensors by hand, as covered in
[`SETUP_NEW_PRINTER.md`](SETUP_NEW_PRINTER.md).


## 1. Repository layout (for reference)

The important pieces for day-to-day use are:

- The launcher GUI entry point: [`main.py`](main.py)
- Tool configuration model and JSON loader: [`config.py`](config.py)
- Tools/printers management dialog:
  [`manage_tools_dialog.py`](manage_tools_dialog.py)
- Shared Moonraker address handling used by every tool:
  [`moonraker.py`](moonraker.py)
- Shared styling: [`styles.py`](styles.py)
- Qidi temperature dashboard: [`qidi-temps/app.py`](qidi-temps/app.py)
- Voron/Klipper temperature dashboard: [`VoronTemps/app.py`](VoronTemps/app.py)
- Qidi `webcamd` restart helper:
  [`qidiwebcamdrestart/webcamdrestart.py`](qidiwebcamdrestart/webcamdrestart.py)

Each temperature dashboard also has its own more detailed README with
background and older one-off usage instructions:

- [`qidi-temps/README.md`](qidi-temps/README.md)
- [`VoronTemps/README.md`](VoronTemps/README.md)

The launcher itself is implemented by
[`main_window.py`](main_window.py) and [`runner_widget.py`](runner_widget.py),
with some path/packaging helpers in [`app_spec.py`](app_spec.py). The setup
program that installs it lives in [`installer/`](installer/).


## 2. Installing the launcher (end-user)

1. Go to this repository's **Releases** page on GitHub and download the latest
   `PrintNexus-Setup.exe`.
2. Run it. It installs for your account only, so Windows does not ask for
   administrator rights, into `%LOCALAPPDATA%\Programs\PrintNexus`.
3. Open **PrintNexus** from the Start Menu.

Setup installs the launcher, the three helper tools and a private copy of
Python carrying exactly the libraries the tools use, so there is no Python to
install and no environment to build.

Running setup again offers what fits what is installed: an update, going back
a version, a repair or a reinstall. An update keeps your printers, the saved
webcam password and the tool logs. Uninstall from Windows' Apps list or from
setup itself; your printer list and settings are kept unless you ask setup to
remove them too.

Coming from 3D Printer Launcher: PrintNexus installs beside it rather than over
it, so remove the old one from Windows' Apps list yourself. Your printer list
comes across on its own the first time PrintNexus starts. The saved webcam
password lived inside the old install, so enter it again in **Manage Printers /
Tools**.


## 3. Python environment for running from source (Windows)

Only needed when running from a clone of this repository; an installed copy
carries its own Python.

1. Install Python 3.11+ from https://www.python.org/ and ensure "Add to PATH"
   is enabled during installation.
2. Open **PowerShell** in the repository folder, which holds
   [`requirements.txt`](requirements.txt) and the three project folders.
3. Create a virtual environment (this will create a `venv/` folder):

   ```powershell
   python -m venv venv
   ```

4. Activate the environment and install dependencies:

   ```powershell
   .\venv\Scripts\activate
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

The launcher uses this environment automatically via
`AppSpec.tool_python`, so you do **not** need to manually
activate it when starting tools through the UI. That property prefers the
private `runtime/` an installed copy carries, then falls back to this `venv`.


## 4. Configuring printers and Moonraker (UI-based)

All Klipper printers are accessed via the Moonraker HTTP API. You configure
*which* printers exist and how to contact each one entirely from the launcher
UI.

1. Start PrintNexus.
2. Click **Manage Printers / Tools** in the tray or use the menu:
   **Settings → Manage Printers / Tools**. This opens
   [`manage_tools_dialog.py`](manage_tools_dialog.py).
3. In the left list select an existing printer/tool or click **Add** to create
   a new one.
4. On the right, configure:
   - **Enabled**: only enabled entries get a card in the main window.
   - **Label**: how the card appears in the main window (e.g. `Voron 2.4`,
     `Qidi X-Plus`).
   - **Project dir**: the folder containing the backend script (typically
     `VoronTemps` or `qidi-temps`).
   - **Script**: entrypoint script file (e.g. `app.py`).
   - **Moonraker IP/host**: just the hostname or IP of the printer running
     Moonraker (e.g. `voron.local`).
   - **Moonraker API port**: TCP port where Moonraker listens (default `7125`).
   - **Dashboard port**: local dashboard UI port (e.g. `5000`, `5001`, `5002`);
     use a different value per printer if you want multiple dashboards at the
     same time.
   - **Kind**: `normal` for regular tools, `oneshot` for one-shot helpers
     (this hides the Stop button and shows a single Run action).
   - **Webcam password**: only relevant for the Qidi Webcam restart tool; this
     writes a local `qidiwebcamdrestart/credentials.json` file ignored by Git.
5. Click **Save changes**. The main window updates immediately to reflect your
   changes.

Under the hood, these settings are stored in your own `tools_config.json` and
mapped to `config.ToolEntry` objects. The Moonraker IP/host and API port are
combined into the full `http://<host>:<api_port>/printer/objects/query` URL,
which is passed into the backend scripts via the `MOONRAKER_API_URL`
environment variable. You store the address once, as a host and a port and
the URL is derived from it.

That file is **yours** and it is kept outside the application folder so an
update cannot overwrite it:

- Windows: `%APPDATA%\PrintNexus\tools_config.json`
- macOS and Linux: `~/.config/PrintNexus/tools_config.json`

**File → Open Configuration Folder** opens that location for you. It is
created on first run from the shipped
[`tools_config.example.json`](tools_config.example.json) template, which
contains placeholder addresses only, so a fresh install never points at
somebody else's printer. A configuration kept under the former name
(`3D-Printer-Launcher`) or beside the application is carried across
automatically the first time; the old file is left where it was.

Most users never need to touch the Python code to change printers: use the
Manage dialog instead. If you want to customise sensors or the HTML overlays
themselves, see [`SETUP_NEW_PRINTER.md`](SETUP_NEW_PRINTER.md).


## 5. Using the launcher UI

The main window is implemented by
[`main_window.py`](main_window.py), which creates one runner card per enabled
tool in your configuration. The title bar shows the version you are running
and **About → About** repeats it with the author and copyright, alongside the
path to your configuration file, which is worth quoting in any bug report. It
then lists the open source credits: each library the launcher and its tools are
built with, with its licence. **About → View licence** shows the LGPL-3.0 text
in a dialog of the launcher's own. Both read themselves: the text holds still
for a few seconds, scrolls down slowly, pauses at the end and starts again;
scrolling, clicking or a key takes over at once.

Each card shows:

- Tool name (e.g. "Qidi Temps", "Voron Temps", your custom labels)
- Status badge: **Stopped**, **Running**, **Error**, etc.
- Buttons:
  - **Start / Run**: launches the script as its own `QProcess`, on the
    installed copy's private Python or the source checkout's `venv`
  - **Stop**: sends a polite terminate, then escalates to a kill quickly if needed
  - **Open log**: opens the latest log file created via
    `AppSpec.log_path`
  - **Open folder**: opens the underlying project directory in your file
    manager

A tray of picture buttons runs across the top of the window, beneath the menu
bar; hovering any of them names it. Left to right, in four groups:

- **Open Development Folder** and **Open Configuration Folder**
- **Manage Printers / Tools**, then **Start all** and **Stop all**: bulk
  control over every tool at once; each enables itself only when it has
  something to do
- **Open all logs** (each tool's log file) and **Clear log** (the live log
  pane)
- At the far right, **View licence**, the light and dark toggle, **How it
  works**, then **About**. The toggle shows the appearance it would switch to:
  the sun while the launcher is dark, which is how it starts. **How it works**
  is a guide to the window that reads itself, showing each tray picture beside
  what it does.

The tray and the menus run the same actions (see
[`top_tray.py`](top_tray.py)).

The menu bar holds three menus:

- **File**: Open Development Folder (where the launcher and its tools live)
  and Open Configuration Folder (where your printer list is kept).
- **Settings**: Manage Printers / Tools and Light/Dark mode, which switches to
  whichever theme is not showing.
- **About**: View licence, How it works, About and Check for updates.

The right-hand pane shows merged live output from all running tools. Each line
is prefixed with the tool name by
`MainWindow.append_log()`. Long lines automatically wrap
within the log view so they never run off the side of the window.


## 6. Integrating with OBS Studio (displaying temps)

The dashboards are designed to be embedded directly into OBS via **Browser
Source** elements. You can add one source per printer.

The dashboards are plain HTTP web pages served locally.

- Always use **`http://`** URLs (not `https://`).
- Each enabled printer/tool must have a **unique** local **Dashboard port**.

By default the repository config maps like:

- Qidi temps: `http://127.0.0.1:5000/`
- Voron/Klipper temps (first printer): `http://127.0.0.1:5001/`
- Additional printers: whatever **Dashboard port** you configured.

### 6.1 Qidi temperature overlay

1. Start the launcher. (Running from source, set up the `venv` first, as in
   section 3.)
2. In the launcher, press **Start** on your **Qidi Temps** card. Wait until the
   status shows **Running**.
3. Open a normal browser and verify that `http://127.0.0.1:5000/` (or your
   configured Dashboard port) shows the Qidi dashboard.
4. In **OBS Studio**:
   1. Add (or select) a Scene.
   2. Click **+** in the **Sources** panel → **Browser**.
   3. Give it a name like `QidiTemps`.
   4. Untick **Local file**.
   5. Set **URL** to your local Qidi dashboard URL.
   6. Set **Width/Height** to match your canvas or desired overlay size
      (e.g. 1920×200 for a thin bar at the bottom).
   7. Optionally set **Custom CSS** to adjust background transparency or font.
5. Position and crop the Browser source in your scene as desired.

### 6.2 Voron / Klipper temperature overlay

1. With the launcher running, press **Start** on your Voron/Klipper card.
2. Verify in a browser that `http://127.0.0.1:<dashboard-port>/` shows the
   dashboard.
3. In **OBS Studio** repeat the Browser Source steps above but set the **URL**
   to the appropriate local dashboard port and name the source something like
   `VoronTridentTemps`.

You can run multiple dashboards at the same time and add one Browser source per
printer in OBS.


## 7. Autostart

If you want the launcher to start automatically with Windows:

1. Press **Win + R** and run `shell:startup`.
2. Place a shortcut to the launcher `.exe` into this Startup folder.

Windows will then start the launcher whenever you log in; from there you can
quickly start whichever tools you need.


## 8. Stack

| Part | Technology |
|---|---|
| Launcher window | Python 3.11+, PySide6 |
| Dashboards | Flask served by Waitress |
| Moonraker client | aiohttp |
| Webcam helper | paramiko (SSH) |
| Packaging | Nuitka, plus the Windows embeddable Python for the tools |


## 9. Tests

From the repository root, with the `venv` active:

```powershell
python -m pytest
```

CI runs the same suite on Windows under Python 3.11 and 3.13 after
`black --check`, `flake8` and `ruff check`, all four from
[`.github/workflows/gate.yml`](.github/workflows/gate.yml).


## 10. Building the executable yourself

Most users should only ever need the setup program from GitHub Releases.

If you want to build or modify the launcher from source (for example to tweak
styling in [`styles.py`](styles.py) or change which tools are launched by
default), see the full developer guide in
[`DEVELOPMENT.md`](DEVELOPMENT.md). That document covers the two build
scripts, [`buildexe.py`](buildexe.py) for the launcher exe and
[`buildinstaller.py`](buildinstaller.py) for the setup program, plus the folder
layouts the launcher runs from.


## 11. Supporting the project

PrintNexus is free and stays free: there is no paid tier, no licence
key and no feature held back behind a donation. If it saves you time, a
contribution supports its upkeep. The same link sits at the bottom left of the
launcher's own window; the launcher hands it to your browser and sends nothing
itself.

<a href="https://www.paypal.com/ncp/payment/BYQZH7K7D5VHG"><img src="docs/donate.png" alt="Donate to PrintNexus" width="120"></a>


## 12. Licence

PrintNexus is released under the [LGPL-3.0](LICENSE). A commercial
licence for my own code is also available: see
[commercial licensing](https://ernster.dev/commercial-licensing.html).

