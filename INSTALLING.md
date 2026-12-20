# Installing PrintNexus

PrintNexus ships as one setup program for Windows 10 or 11, 64-bit. Building
it yourself is optional and covered in [`DEVELOPMENT.md`](DEVELOPMENT.md).


## Install

1. Go to this repository's **Releases** page on GitHub and download the latest
   `PrintNexus-Setup.exe`.
2. Run it. It installs for your account only, so Windows does not ask for
   administrator rights, into `%LOCALAPPDATA%\Programs\PrintNexus`.
3. Open **PrintNexus** from the Start Menu.

Setup installs the launcher, the three helper tools and a private copy of
Python carrying exactly the libraries the tools use, so there is no Python to
install and no environment to build.

Next, add your printers: see [`CONFIGURING.md`](CONFIGURING.md).


## Update, repair or remove

Running setup again offers what fits what is installed: an update, going back
a version, a repair or a reinstall. An update keeps your printers, the saved
webcam password and the tool logs. Uninstall from Windows' Apps list or from
setup itself; your printer list and settings are kept unless you ask setup to
remove them too.

PrintNexus also checks for updates itself, shortly after launch and once a day
while running; **About → Check for updates** does the same on demand. If a
newer release is found you choose Download, Skip this version or Later; a
skipped version never prompts again and a failed check stays silent.


## Coming from 3D Printer Launcher

PrintNexus was called 3D Printer Launcher before. It installs beside the old
one rather than over it, so remove the old one from Windows' Apps list
yourself. Your printer list comes across on its own the first time PrintNexus
starts. The saved webcam password lived inside the old install, so enter it
again in **Manage Printers / Tools**.


## Start with Windows

If you want PrintNexus to start automatically when you log in:

1. Press **Win + R** and run `shell:startup`.
2. Place a shortcut to PrintNexus into this Startup folder.

From there you can start whichever tools you need.


---

[README](README.md) · [Configuring](CONFIGURING.md) · [Using the window](USING.md) · [OBS overlays](OBS.md)
