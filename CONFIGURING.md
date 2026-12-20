# Configuring printers and Moonraker

All Klipper printers are reached through the Moonraker HTTP API. You decide
*which* printers exist and how to contact each one entirely from the window;
no code is involved.


## Adding or editing a printer

1. Start PrintNexus.
2. Click **Manage Printers / Tools** in the tray or use the menu:
   **Settings → Manage Printers / Tools**.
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

The Moonraker IP/host and API port are combined into the full
`http://<host>:<api_port>/printer/objects/query` URL, which is passed into the
backend scripts via the `MOONRAKER_API_URL` environment variable. You store the
address once, as a host and a port; the URL is derived from it.

To change which sensors a dashboard shows, including when one loads with some
values missing, see [`SETUP_NEW_PRINTER.md`](SETUP_NEW_PRINTER.md).


## Where the configuration lives

These settings are stored in your own `tools_config.json` and mapped to
`config.ToolEntry` objects. That file is **yours** and it is kept outside the
application folder so an update cannot overwrite it:

- Windows: `%APPDATA%\PrintNexus\tools_config.json`
- macOS and Linux: `~/.config/PrintNexus/tools_config.json`

**File → Open Configuration Folder** opens that location for you. It is
created on first run from the shipped
[`tools_config.example.json`](tools_config.example.json) template, which
contains placeholder addresses only, so a fresh install never points at
somebody else's printer. A configuration kept under the former name
(`3D-Printer-Launcher`) or beside the application is carried across
automatically the first time; the old file is left where it was.

Editing the file by hand is covered in [`DEVELOPMENT.md`](DEVELOPMENT.md).


---

[README](README.md) · [Installing](INSTALLING.md) · [Using the window](USING.md) · [OBS overlays](OBS.md)
