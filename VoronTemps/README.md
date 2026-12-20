# Voron / Klipper temperature dashboard

A small web page showing a Klipper printer's temperatures, part-cooling fan speed and print progress, read live from Moonraker. It is made to sit in OBS Studio as a Browser source.

![The Voron temperature dashboard](https://github.com/user-attachments/assets/17ea60ee-63de-4779-b2b6-43881c3798af)

## Running it from the launcher

Most people never run this folder by hand. Add or edit the printer in the launcher's **Manage Printers / Tools** dialog, then press **Start** on its card; the launcher passes the Moonraker address and the dashboard port in. The same folder serves any number of Klipper printers, one card each with its own dashboard port. See [`CONFIGURING.md`](../CONFIGURING.md) in the repository root.

## Running it on its own

The dashboard imports the shared Moonraker modules at the repository root, so run it from a full checkout with the shared `venv` set up as the main README describes. From the repository root:

```powershell
.\venv\Scripts\python.exe VoronTemps\app.py --moonraker-url http://<printer-address>:7125/printer/objects/query
```

The Moonraker address is taken from the first of these that is set: `--moonraker-url`, the `MOONRAKER_API_URL` environment variable (which the launcher sets) or a `config.json` in this folder holding a `moonraker_url` value. With none of them set the dashboard says so and stops; there is no built-in address.

Run on its own, it serves on port 5000; pass `--port` to choose another, which is how several dashboards run side by side. Open `http://127.0.0.1:5000/` in a browser to check it.

## Showing it in OBS Studio

1. Add a **Browser** source to your scene and call it something like `VoronTridentTemps`.
2. Untick **Local file** and set the URL to the dashboard's address, such as `http://127.0.0.1:5000/`.
3. Size and position it as you like.

## Changing the sensors

The sensors are listed in [`fetcher.py`](fetcher.py): `TEMPERATURE_SENSORS` holds standard Klipper objects such as `extruder` and `heater_bed`, while `TEMPERATURE_SENSOR_NAMES` holds the names of your own `[temperature_sensor ...]` sections from `printer.cfg`. The ones listed are the author's own, so yours will differ. Each needs a matching element in [`templates/index.html`](templates/index.html); [`SETUP_NEW_PRINTER.md`](../SETUP_NEW_PRINTER.md) walks through it.
