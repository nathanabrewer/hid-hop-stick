# Pinout

Both sticks use the same nRF52840 pins for the same jobs, so firmware for one runs on the other.
Pad numbers are the Raytac MDBT50Q module's. Read from the schematics' netlists.

## The nRF52840, through the module

| Job | nRF52840 pin | Module pad | Notes |
|---|---|---|---|
| USB D- | D- | 34 | native USB, full speed |
| USB D+ | D+ | 35 | |
| USB VBUS sense | VBUS | 32 | from the plug's VBUS |
| White LED (D1) | P0.06 | 22 | on when the pin is low |
| Red LED (D2) | P0.08 | 24 | on when the pin is low |
| Button (SW1) | P1.09 | 26 | to ground when pressed; use the internal pull-up |
| Secure element I2C SDA | P0.26 | 19 | 4.7 kOhm pull-up (R1, R2) |
| Secure element I2C SCL | P0.04 | 20 | |
| nRESET | P0.18 | 40 | to the SWD pads |
| SWO | P1.00 | 47 | to the SWD pads |
| SWDIO | SWDIO | 51 | to the SWD pads |
| SWDCLK | SWDCLK | 53 | to the SWD pads |
| Supply | VDD, VDDH | 28, 30 | both 3.3 V from the regulator (normal-voltage mode) |

Stick C only, to the unfitted site U5 on the bottom (below):

| Job | nRF52840 pin | Module pad |
|---|---|---|
| Second I2C bus, SCL | P0.05 | 21 |
| Second I2C bus, SDA | P0.07 | 23 |
| Site reset (RST) | P1.08 | 25 |
| Site interrupt (PIRQ) | P0.11 | 27 |

Every other module pin is unconnected. There is no 32 kHz crystal (the internal RC oscillator is
used) and no DC/DC inductor.

## Secure element

Microchip ATECC608 (Stick A: ATECC608B; Stick C: ATECC608C), UDFN-8, on the first I2C bus at
7-bit address 0x60, powered from 3.3 V. It arrives blank and unlocked. The project never locks
it: locking is the owner's choice, and on this part it cannot be undone.

## SWD pads (J2, on the bottom)

| Pad | Signal |
|---|---|
| 1 | 3.3 V (VCC, for the probe's reference) |
| 2 | SWDIO |
| 3 | nRESET |
| 4 | SWDCLK |
| 5 | GND |
| 6 | SWO |

- **Stick A:** a Tag-Connect TC2030-NL footprint; it takes the TC2030-IDC-NL cable ("no legs").
- **Stick C:** six round 1.2 mm pads on a 2.54 mm grid, at the front left of the bottom (behind
  the plug); seen from the bottom, pad 1 is at the front left. There are no guide holes, so use
  pogo pins or soldered wires.

The pads are powered from the stick: plug it into USB, then connect the probe.

## USB plugs

**Stick A** (USB-A, formed by the board edge): fingers on the top face; with them facing up and
the plug pointing away, VBUS, D-, D+, GND from left to right.

**Stick C** (USB-C plug, XKB U261-241N-4BS60, straddling the board edge):

| Contact | Use |
|---|---|
| A4, A9, B4, B9 | VBUS |
| A1, A12, B1, B12, shell | ground |
| A6, A7 | D+, D- |
| A5 | CC, 5.1 kOhm to ground (R5), so the host turns VBUS on |
| B5 | VCONN on a plug: left unconnected |
| B6, B7, SuperSpeed, SBU | unconnected |

## Expansion (Stick C)

The sticks have no header. On Stick C, the unfitted site U5 on the bottom (a 5 x 5 mm QFN-32
footprint, reserved for a second secure element, nothing fitted) brings out a second I2C bus and
two more pins as bare pads, with 3.3 V and ground beside them:

| U5 pin | Signal |
|---|---|
| 1, 8, 14, 22 | 3.3 V |
| 2, 9, 16, 23, 32, exposed pad | ground |
| 30 | SCL (P0.05) |
| 29 | SDA (P0.07) |
| 17 | RST (P1.08) |
| 18 | PIRQ (P0.11) |
| 6 | strap: 2.2 kOhm to ground if R10 is fitted |
| 20 | strap: 10 kOhm to 3.3 V if R11 is fitted |

The site's own parts (C7 to C10, R6 to R11) are not fitted: R6 and R7 are the bus's 4.7 kOhm
pull-ups, R8 holds RST low, R9 pulls PIRQ up. Fit the pull-ups if you use the bus. The 3.3 V
regulator (XC6206, 200 mA) also feeds the module and the element; its headroom has not been
measured.
