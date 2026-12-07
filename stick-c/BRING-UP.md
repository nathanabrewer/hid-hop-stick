# Stick C: incoming inspection and bring-up

The checks for every Stick C board as it arrives, before it is used for anything. They come from
the project's security review of the Stick C parts, which found that neither part can be trusted
from its label: a module's marking does not prove its chip revision, and an element's package
marking does not say which part it is.

How to record:
- Keep results, revisions and lock states with each board's record.
- Keep per-device identifiers (the nRF52840 device ID, the element's serial number and lot, the
  hash of its configuration zone, Bluetooth addresses) private: they identify one physical unit.
- A board that fails a line marked **gate** stays a development board. It is never closed,
  handed to anyone as a key, or trusted to hold anything that matters.

## Before assembly (paperwork and reels)

- A1. Distributor, order number, lot and date code for the modules and the elements,
  photographed from the reel labels. Authorised distributors only.
- A2. The module label reads MDBT50Q-1MEN, the date code is 401 or later, and the black dot is
  present (Raytac's marking for revision 3). Photograph one module per reel. Supporting evidence
  only: on older stock the black dot meant revision 1.
- A3. The element reel carries the ordering code ATECC608C-MAHDA. The package marking will not
  say which part it is.

## Module, per board, over the SWD pads (J2, with a pogo-pin fixture)

- M1. First connection: record whether reads are refused (expected: refused). This proves nothing
  either way; record it.
- M2. Read CTRL-AP APPROTECTSTATUS before anything else. Expected 0.
- M3. Erase all through the control access port (`nrfjprog --recover`). Confirm ERASEALLSTATUS
  returns to 0 and APPROTECTSTATUS reads 1.
- M4. **Gate.** Read FICR.INFO.VARIANT at `0x10000104`: it must be `0x41414630` ("AAF0",
  revision 3). Also record INFO.PART (`0x10000100`) and `nrfjprog --deviceversion`, and record the
  device ID (`0x10000060`, 8 bytes) privately.
- M5. Read UICR.APPROTECT (`0x10001208`) and record it. After a recover it reads `0x5A`.
- M6. **Gate (behaviour).** Erase so that UICR is blank (all ones) and flash is empty, then pin
  reset or power cycle and read APPROTECTSTATUS. It must read 0 (closed again). A chip that stays
  open here is not revision 3, whatever M4 said.
- M7. Recover again for development. Record that UICR.APPROTECT is `0x5A` and that the unit is
  open.
- M8. Stop if the device ID has been seen before.

## Secure element, per board, bring-up build only (no writes)

- E1. **Gate.** Info in revision mode must reply exactly `00 00 60 05` (ATECC608C). Anything
  else, including `60 03` (an ATECC608B) or a higher last byte, stops the board for a person to
  look at.
- E2. Read all 128 configuration bytes. Record RevNum (bytes 4 to 7) separately from E1. Record the
  serial number (bytes 0 to 3 and 8 to 12) and the SHA-256 of the zone privately.
  Bytes 0 to 1 (`01 23`) and byte 12 (`EE`) are the same on every part of this family, so they
  are recorded, not gated.
- E3. **Gate.** LockValue and LockConfig (bytes 86 and 87) read `55 55` (unlocked); SlotLocked
  (bytes 88 and 89) reads `FF FF`; the I2C address byte (16) reads `C0`.
- E4. **Gate.** The serial number has not been seen before and differs from every other board
  in the lot.
- E5. Bytes 16 to 127 match the first board's. Blank parts from one lot should match byte for
  byte; a difference stops the board.
- E6. Random returns the fixed test pattern. That is expected on an unlocked part, and confirms
  the part behaves as unlocked rather than only reporting it. Nothing may use it as a random
  source.
- E7. Cold start: wake and Info succeed at the first try on ten consecutive power cycles. A bus
  held low here would point to an ATECC608B or a fault.
- E8. Timing: record the slowest Read observed, against the 2.5 ms figure.

What E1 to E8 cannot show: that the part is a genuine Microchip die. A blank element holds no
certified key. Microchip's pre-provisioned elements carry a certificate, but they arrive locked,
and the project never locks an element. So Stick C uses the blank part, which offers no
manufacturer provenance.

## USB-C, per board

- U1. Resistance from the plug's CC contact (A5) to ground: 5.1 kOhm. From the VCONN contact
  (B5) to ground: open.
- U2. Enumerates in both orientations on a USB-C host, on a USB-C hub, and on a phone.
- U3. Does not enumerate, and draws no more than leakage, when the host offers no power. This is
  a sanity check that the stick never drives VBUS.
- U4. Update mode is entered with the button held at plug-in, in both orientations, and not
  without it.

## Reserved site, per board

- P1. **Gate.** The site U5 on the bottom, and C7 to C10 and R6 to R11 around it, carry no parts:
  photograph the bottom. Nothing has been chosen for that site (`README.md`, "The reserved site
  U5"), so a part found there was not put there by whoever ordered the boards.

## Before any unit is closed (later, not at incoming inspection)

- C1. Both images (bootloader and firmware) are built with `CONFIG_NRF_APPROTECT_LOCK=y`, as
  shown in each one's built configuration.
- C2. UICR.APPROTECT is written to `0x00` and read back before the reset.
- C3. After a power cycle, APPROTECTSTATUS reads 0 and a memory read is refused.
- C4. The same holds after entering update mode (only the bootloader running).
- C5. A write from the application to the bootloader's pages fails.
- C6. Erase-all still recovers the unit (with the firmware's watchdog running), and what it
  leaves is recorded.

The gates are M4, M6, E1, E3 and E4.
