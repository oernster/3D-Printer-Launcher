# PrintNexus

> **Commercial licences available.** PrintNexus is free and open source under the LGPL-3.0. If those terms do not suit what you are building, a commercial licence can be bought from me separately. It covers my own code; PySide6 (LGPL-3.0) and the other third-party libraries keep their own licences. See [commercial licensing](https://ernster.dev/commercial-licensing.html).

<img width="975" height="725" alt="The PrintNexus main window: a tray of picture buttons across the top, one card per tool below it with status badges and Start, Stop, Open log and Open folder buttons, a merged live log pane on the right and the donate button at the foot." src="docs/screenshot-main.png" />

PrintNexus, formerly 3D-Printer-Launcher, is a small Windows launcher for my
3D-printer helper tools. One window starts each tool as its own process, shows
their live logs side by side and serves each dashboard as a local page you can
drop straight into OBS. It ships with:

- a Qidi temperature dashboard
- a Voron or generic Klipper temperature dashboard
- a Qidi `webcamd` SSH restart helper

Printers are added and edited from the window, with no code.

Here is the Voron dashboard on stream, an OBS Browser Source over the printer's
webcam (setting that up is covered in [`OBS.md`](OBS.md)):

<img width="975" height="734" alt="The Voron dashboard as an OBS overlay on the printer's webcam feed: the printer's name above its blurred network address, nine readings in a grid (extruder, heater bed, chamber, MCU, internals, NucBox, NH36, Cartographer and part cooling fan) and a print progress bar at 56.2%." src="docs/screenshot-overlay.png" />


## Who it is for and who it is not for

It is for someone running Qidi or Voron/Klipper printers on Windows who wants one
window to start their temperature dashboards, watch live log output and reach the log
files and project folders without hunting for them.

It is not a slicer and not a printer control surface: Mainsail and Fluidd already do
that job, so PrintNexus sits alongside them rather than replacing them. It needs
Moonraker reachable on your network to show any temperature at all. The packaged
release is Windows-only. The bundled tools are the author's own set, so a printer
outside that shape means configuring sensors by hand, as covered in
[`SETUP_NEW_PRINTER.md`](SETUP_NEW_PRINTER.md).


## What it sends over the network

Only what it needs. The dashboards query Moonraker on your own printers and the
webcam helper connects to your Qidi over SSH. Beyond that, shortly after launch
and once a day it asks GitHub anonymously whether a newer release exists; a
failed check stays silent. The donate button hands its page to your browser
rather than fetching anything itself.


## Quick start

1. Download `PrintNexus-Setup.exe` from this repository's **Releases** page and
   run it. It installs for your account only, with its own Python.
2. Open **PrintNexus** from the Start Menu and add your printers in **Manage
   Printers / Tools**.
3. Press **Start** on a card and add its dashboard to OBS as a Browser Source.


## Documentation

| Document | What it covers |
|---|---|
| [`INSTALLING.md`](INSTALLING.md) | Installing, updating and removing; moving from 3D Printer Launcher; starting with Windows |
| [`CONFIGURING.md`](CONFIGURING.md) | Adding printers, every field of the Manage dialog, where your configuration is kept |
| [`USING.md`](USING.md) | The cards, the tray, the menus and the live log |
| [`OBS.md`](OBS.md) | Putting the dashboards on stream as OBS Browser Sources |
| [`SETUP_NEW_PRINTER.md`](SETUP_NEW_PRINTER.md) | Choosing which sensors a dashboard shows; a dashboard for a different printer |
| [`DEVELOPMENT.md`](DEVELOPMENT.md) | Running from source, the code layout, the verification gate and building the release |
| [`TECH_DEBT.md`](TECH_DEBT.md) | What is still open, what is deliberately left and what only looks like debt |


## Stack

| Part | Technology |
|---|---|
| Launcher window | Python 3.11+, PySide6 |
| Dashboards | Flask served by Waitress |
| Moonraker client | aiohttp |
| Webcam helper | paramiko (SSH) |
| Packaging | Nuitka, plus the Windows embeddable Python for the tools |


## Tests and building

From the repository root, with the `venv` active:

```powershell
python -m pytest
```

CI runs the same suite on Windows under Python 3.11 and 3.13 after
`black --check`, `flake8` and `ruff check`, all four from
[`.github/workflows/gate.yml`](.github/workflows/gate.yml). Setting up the
`venv` and building the executable and setup program are covered in
[`DEVELOPMENT.md`](DEVELOPMENT.md).


## Supporting the project

PrintNexus is free and stays free: there is no paid tier, no licence
key and no feature held back behind a donation. If it saves you time, a
contribution supports its upkeep. The same link sits at the bottom left of the
window; PrintNexus hands it to your browser and sends nothing itself.

<a href="https://www.paypal.com/ncp/payment/BYQZH7K7D5VHG"><img src="docs/donate.png" alt="Donate to PrintNexus" width="120"></a>


## Licence

PrintNexus is released under the [LGPL-3.0](LICENSE), which builds on the
[GPL-3.0](LICENSE-GPL-3.0.txt). A commercial
licence for my own code is also available: see
[commercial licensing](https://ernster.dev/commercial-licensing.html).
