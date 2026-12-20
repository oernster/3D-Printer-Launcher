# Using the PrintNexus window

The window has three parts: a tray of picture buttons across the top, one card
per enabled tool on the left and the live log on the right. **How it works**,
in the tray and the About menu, is the same tour inside the application, with
each button's own picture beside what it does.


## The cards

Each enabled tool in your configuration gets a card showing:

- The tool name (e.g. "Qidi Temps", "Voron Temps", your custom labels)
- A status badge: **Stopped**, **Starting…**, **Running**, **Stopping…** or
  **Error**
- Buttons:
  - **Start / Run**: launches the script as its own `QProcess`, on the
    installed copy's private Python or the source checkout's `venv`
  - **Stop**: sends a polite terminate, then escalates to a kill quickly if needed
  - **Open log**: opens the latest log file created via `AppSpec.log_path`
  - **Open folder**: opens the underlying project directory in your file
    manager

A one-shot tool, such as the Qidi webcam restart helper, shows a single
**Run** button instead of Start and Stop.


## The tray

The tray runs across the top of the window, beneath the menu bar; hovering any
button names it. Left to right, in four groups:

- **Open Development Folder** and **Open Configuration Folder**
- **Manage Printers / Tools**, then **Start all** and **Stop all**: bulk
  control over every tool at once; each enables itself only when it has
  something to do
- **Open all logs** (each tool's log file) and **Clear log** (the live log
  pane)
- At the far right, **View licence**, the light and dark toggle, **How it
  works**, then **About**. The toggle shows the appearance it would switch to:
  the sun while the window is dark, which is how it starts.

A donate button sits on its own at the foot of the window; it hands its page
to your browser and sends nothing itself.


## The menus

The tray and the menus run the same actions.

- **File**: Open Development Folder (where PrintNexus and its tools live)
  and Open Configuration Folder (where your printer list is kept).
- **Settings**: Manage Printers / Tools and Light/Dark mode, which switches to
  whichever theme is not showing.
- **About**: View licence, How it works, About and Check for updates.

The title bar shows the version you are running. **About → About** repeats it
with the author and copyright, alongside the path to your configuration file,
which is worth quoting in any bug report; it then lists the open source
credits, each library with its licence. **About → View licence** shows the
LGPL-3.0 text. The licence, How it works and About all read themselves: the
text holds still for a few seconds, scrolls down slowly, pauses at the end and
starts again; scrolling, clicking or a key takes over at once.


## The live log

The right-hand pane shows merged live output from every running tool. Each
line is prefixed with the tool it came from; PrintNexus's own lines about a
tool also carry `[PrintNexus]`. Long lines wrap so they never run off the side
of the window. **Clear log** empties the pane and leaves the log files alone.


---

[README](README.md) · [Installing](INSTALLING.md) · [Configuring](CONFIGURING.md) · [OBS overlays](OBS.md)
