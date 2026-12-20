# Showing temperatures in OBS Studio

The dashboards are plain HTTP web pages served locally, designed to be
embedded in OBS as **Browser Source** elements, one source per printer.

- Always use **`http://`** URLs (not `https://`).
- Each enabled printer/tool must have a **unique** local **Dashboard port**
  (set in **Manage Printers / Tools**: see [`CONFIGURING.md`](CONFIGURING.md)).

By default the shipped configuration maps like:

- Qidi temps: `http://127.0.0.1:5000/`
- Voron/Klipper temps (first printer): `http://127.0.0.1:5001/`
- Additional printers: whatever **Dashboard port** you configured.


## Qidi temperature overlay

1. In PrintNexus, press **Start** on your **Qidi Temps** card. Wait until the
   status shows **Running**.
2. Open a normal browser and verify that `http://127.0.0.1:5000/` (or your
   configured Dashboard port) shows the Qidi dashboard.
3. In **OBS Studio**:
   1. Add (or select) a Scene.
   2. Click **+** in the **Sources** panel → **Browser**.
   3. Give it a name like `QidiTemps`.
   4. Untick **Local file**.
   5. Set **URL** to your local Qidi dashboard URL.
   6. Set **Width/Height** to match your canvas or desired overlay size
      (e.g. 1920×200 for a thin bar at the bottom).
   7. Optionally set **Custom CSS** to adjust background transparency or font.
4. Position and crop the Browser source in your scene as desired.


## Voron / Klipper temperature overlay

1. In PrintNexus, press **Start** on your Voron/Klipper card.
2. Verify in a browser that `http://127.0.0.1:<dashboard-port>/` shows the
   dashboard.
3. In **OBS Studio** repeat the Browser Source steps above but set the **URL**
   to the appropriate local dashboard port and name the source something like
   `VoronTridentTemps`.

You can run multiple dashboards at the same time and add one Browser source per
printer in OBS.

Running from source rather than an install, set up the `venv` first, as in
[`DEVELOPMENT.md`](DEVELOPMENT.md).


---

[README](README.md) · [Installing](INSTALLING.md) · [Configuring](CONFIGURING.md) · [Using the window](USING.md)
