# Stick A (v0.1 r2): the USB-A stick, as built

A 17 x 46.6 mm, 4-layer, 2.0 mm board whose edge is the USB-A plug. Ten were built in November
2026. These files are the design as built.

![Stick A, top](render-top.png)

## What is on it

| Ref | Part | Job |
|---|---|---|
| U1 | Raytac MDBT50Q-1MV2 (nRF52840, chip antenna) | USB, Bluetooth LE, the firmware. FCC modular grant SH6MDBT50Q (IC 8017A-MDBT50Q) |
| U4 | Microchip ATECC608B-MAHDA (UDFN-8) | secure element: P-256 keys, signing and key agreement, on I2C |
| U2 | Torex XC6206P332MR (SOT-23) | 3.3 V regulator from VBUS, for the module and the element |
| U3 | ST USBLC6-2SC6 (SOT-23-6) | ESD protection on D+, D- and VBUS |
| SW1 | Omron B3U-1000P | the button |
| D1, D2 | white and red LEDs, 0603 | status |
| J1 | the board edge | the USB-A plug; no part |
| J2 | Tag-Connect TC2030-NL pads, bottom | SWD; no part |

Passives are 0402 and 0603. Pins: `../docs/PINOUT.md`. Schematic: `hidhop-stick-a-schematic.pdf`.
Bill of materials: `hidhop-stick-a-bom.csv`.

## What has been checked

**On hardware, on one board of the ten:**
- USB enumerates: keyboard, mouse, media keys, FIDO2 and a serial port;
- the button and both LEDs work;
- the secure element answers on I2C;
- Bluetooth advertises and pairs with a phone.

**Not measured yet:** the other nine boards, how well the 2.0 mm plug fits across USB-A ports,
radio range, and emissions.

**In KiCad 10.0.8:** no ERC violations. DRC reports three items, all understood:
- the module's ground pad 33 shows as not joined to the top ground pour, and its pad 1 has a
  thermal relief with one spoke; the module joins its ground pads inside, and its other ground
  pads reach the pour;
- two footprints (the module and the logo) differ from their library copies: the module's
  antenna keep-out lists the board's own copper layers, and the logo was edited on the board.

The schematic-to-board comparison gives 98 warnings, all about names and empty description
fields, none about connections.

## Two things to know before you use one

- **These modules carry nRF52840 revision 2** (build code AAD0, read on the board above). On
  revision 2 the debug port's protection cannot be relied on: anyone with the board and a probe
  can read it. That is fine for development. A key that leaves your hands needs revision 3 (the
  MDBT50Q-1MEN, as on Stick C). Read the build code on every module; the label does not prove it.
- **The secure element is left unlocked.** The project never locks a secure element; locking it
  is the owner's choice, and it is permanent.

## The plug

The plug is the board itself: a 12.0 mm tongue with four gold fingers on the top face (VBUS, D-,
D+, GND from left to right with the fingers up and the plug pointing away), finger centres at
-3.5, -1.0, +1.0 and +3.5 mm, the power fingers longer and nearer the tip. The arrangement
follows Adafruit's open-source Trinkey boards.

The fab's engineering review changed the plug for the build, and those changes were accepted:
a 30-degree bevel on the plug edge with the fingers trimmed back 0.52 mm for it (leaving a
0.65 mm nose), and no solder mask or printing on the finger side of the plug. On the built
boards the four finger tips line up, so all four meet the port together.

## Making one

`fab/` holds Gerbers, drill files and a placement file made from these design files with
`kicad-cli`. Ask the fab for:
- 4 layers, **2.0 mm** thick FR-4, ENIG finish;
- a 30-degree bevel on the plug edge, and no solder mask or printing on the plug's finger side;
- the board's own design rules: 0.2 mm minimum drill (one via).

All parts are on the top face; J2 on the bottom is bare pads. The board also carries the text
"JLCJLCJLCJLC", where one fab prints its order number; delete it for any other fab.

The silkscreen carries the HID-HOP logo; see `../NOTICE.md` before you make boards for anyone
else.
