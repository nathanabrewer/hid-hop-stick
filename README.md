# HID-HOP stick boards

Open hardware for the HID-HOP stick: a small USB stick with an nRF52840 Bluetooth LE radio
module and a Microchip ATECC608 secure element, made to run the HID-HOP firmware (a keyboard and
mouse bridge for a phone, and a FIDO2 security key). The firmware is a separate open-source
project (Apache-2.0) with its own documentation: https://github.com/nathanabrewer/hid-hop-firmware.
The project's site is https://hidhop.dftz.org/.

This repository holds the board designs only: KiCad schematics and layouts, the project's own
library parts, generated schematics and renders, and fab files for the board that has been
built. Licence: CERN-OHL-P-2.0 (`LICENSE`); credits and the note on the HID-HOP name and logo are
in `NOTICE.md`.

## The boards

| | Stick A v0.1 r2 | Stick C v0.2 |
|---|---|---|
| Plug | USB-A, formed by the board edge | USB-C plug (XKB U261-241N-4BS60) |
| Radio | Raytac MDBT50Q-1MV2, nRF52840 revision 2 | Raytac MDBT50Q-1MEN, nRF52840 revision 3 |
| Secure element | ATECC608B | ATECC608C |
| Board | 17 x 46.6 mm, 4 layers, 2.0 mm | 12.6 x 33.55 mm, 4 layers, 0.80 mm |
| Debug | SWD on a Tag-Connect TC2030-NL footprint | SWD on six round pads (pogo pins) |
| State | **Ten built (November 2026); one brought up and seen working** | **Laid out and checked in KiCad; not built** |
| Folder | `stick-a/` | `stick-c/` |

Each folder's README says what has been checked and what has not. Nothing is claimed for a
board beyond what it lists.

![Stick A](stick-a/render-top.png)

## Using a stick for development

- **Pins:** `docs/PINOUT.md`. Both sticks use the same nRF52840 pins: two LEDs, one button, the
  secure element on I2C, native USB, and SWD.
- **Programming and debugging:** through the SWD pads with any probe that supports the nRF52840
  (for example a SEGGER J-Link, the debug output of a Nordic development kit, or a CMSIS-DAP
  probe).
- **The debug port:** on Stick A's revision 2 chips its protection cannot be relied on, which is
  fine for development but not for a key you hand to someone. On Stick C's revision 3 chips
  firmware can keep the port closed across resets; only an erase-all, which empties the chip,
  reopens it. Not yet tried on a Stick C (`stick-c/BRING-UP.md`).
- **The secure element** arrives blank and unlocked. The project never locks it: locking is the
  owner's choice, and it cannot be undone.
- **Expansion:** there is no header. On Stick C, the unfitted site on the bottom brings out a
  second I2C bus and two more pins (`docs/PINOUT.md`, "Expansion").

## Opening the files

KiCad 10 (the files were saved by 10.0.8). Library paths are relative to each project, so open
`stick-a/hidhop-stick-a.kicad_pro` or `stick-c/hidhop-stick-c.kicad_pro` from a copy of the
whole repository. 3D models come from KiCad's own library, installed with KiCad; the USB-C plug
has an outline-only model, and Stick A's plug is the board itself.

## Layout of this repository

| Path | What |
|---|---|
| `stick-a/` | Stick A as built: KiCad files, schematic PDF, BOM, renders, `fab/` (Gerbers, drill, placement) |
| `stick-c/` | Stick C: KiCad files, schematic PDF, BOM, renders, `BRING-UP.md` (checks for each new board) |
| `lib/` | the project's own symbols, footprints and outline models; `lib/tools/` the scripts that generate some of them and Stick C's first layout |
| `docs/PINOUT.md` | pins, SWD pads, USB contacts and the expansion pads |
| `LICENSE`, `NOTICE.md` | the licence, credits, the name and logo note |

The `lib/tools/` scripts run with KiCad's bundled Python where they need KiCad (`pcbnew`); each
says how at the top.

This repository starts from an export of the project's design files on 2026-12-07; their earlier
history is not included.
