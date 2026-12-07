# Builds the Stick C board layout from its schematic.
#
# Usage (KiCad's own Python, which has the pcbnew module):
#   /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
#       lib/tools/gen_stick_c_board.py
#
# It exports the netlist from stick-c/hidhop-stick-c.kicad_sch, places every part, draws the
# outline, the antenna keep-out and the copper zones, lays every track at the coordinates
# written below, fills the zones and writes stick-c/hidhop-stick-c.kicad_pcb. Nothing is
# autorouted: each track is a deliberate choice recorded here. Once the board is edited by
# hand in KiCad, the .kicad_pcb file is the source and this script is the record of the
# first layout.
#
# Coordinates are millimetres in a design frame: the tip of the plug tongue at y=0, the
# board extending to +y, x across the board with 0 on its centre line, viewed from the top
# (F.Cu). They are shifted by ORIGIN on the sheet.
import os, re, subprocess, sys, tempfile
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SCH = os.path.join(REPO, "stick-c", "hidhop-stick-c.kicad_sch")
OUT = os.path.join(REPO, "stick-c", "hidhop-stick-c.kicad_pcb")
STD = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
LOCAL = os.path.join(REPO, "lib", "hidhop.pretty")
ORIGIN = (100.0, 60.0)

# ---- board -------------------------------------------------------------------------------
W = 12.6                 # board width
HW = W / 2
STEP = 0.90              # the plug housing's back face; the board widens from here
YC = 25.2                # module centre (rotated 180 degrees: antenna towards +y)
MOD_BODY = 7.75          # half length of the module body
END = YC + MOD_BODY + 0.6   # board end, beyond the antenna end of the module
R_END = 1.0              # corner radius at the far end
THICKNESS = 0.80

# ---- placement: ref -> (x, y, rotation, side) --------------------------------------------
PLACE = {
    "J1": (0.0, 0.0, 0, "F"),
    # region 1, behind the plug
    "U3": (0.0, 6.7, 270, "F"),     # ESD, in line with D+ and D-
    "R5": (-2.25, 5.4, 270, "F"),   # CC pull-down
    "U2": (-4.5, 6.7, 90, "F"),     # LDO: VIN towards the plug, GND and VOUT towards the module
    "C1": (-4.5, 3.75, 0, "F"),     # LDO input
    "U4": (4.1, 5.8, 90, "F"),      # secure element: VCC, SCL, SDA face the plug
    "C6": (2.3, 6.0, 270, "F"),     # secure element decoupling
    # region 2, before the module
    "C2": (-3.3, 11.0, 0, "F"),     # LDO output
    "SW1": (1.5, 11.5, 0, "F"),     # button
    "R2": (4.6, 11.2, 90, "F"),     # SCL pull-up
    "R1": (5.6, 11.2, 90, "F"),     # SDA pull-up
    "C5": (-4.5, 15.0, 90, "F"),    # VBUS bulk, at the module's VBUS pad
    "C3": (-2.9, 15.0, 90, "F"),    # 3V3 bulk, at VDDH
    "C4": (-1.6, 15.6, 90, "F"),    # 3V3 decoupling at VDD
    "D2": (0.0, 15.2, 90, "F"),     # red LED, cathode towards the module
    "D1": (1.6, 15.2, 90, "F"),     # white LED, cathode towards the module
    "R4": (3.6, 13.7, 180, "F"),
    "R3": (3.6, 14.8, 180, "F"),
    "U1": (0.0, YC, 180, "F"),
    # bottom: the SWD test pads at the front left, clear of every via
    "J2": (-2.0, 12.6, 0, "B"),
    # bottom, under the module: the reserved post-quantum site and its parts, none fitted
    "U5": (0.5, 23.2, 0, "B"),      # pin 1 at the right of the plug-side row, seen from the top
    "R9": (-1.05, 18.53, 270, "B"),  # PIRQ pull-up, beside the module-side vias
    "R6": (0.0, 18.53, 270, "B"),   # SDA pull-up
    "R7": (1.05, 18.53, 270, "B"),  # SCL pull-up
    "R11": (-3.77, 23.45, 180, "B"),  # pin 20 strap to VDD
    "R8": (-3.25, 26.9, 270, "B"),  # RST pull-down: the part stays in reset until firmware lets go
    "C7": (4.2, 21.75, 270, "B"),   # VDD pin 1
    "R10": (4.2, 23.68, 90, "B"),   # pin 6 strap to ground
    "C8": (4.2, 25.61, 270, "B"),   # VDD pin 8
    "C9": (-0.75, 26.86, 0, "B"),   # VDD pin 14
    "C10": (2.6, 27.5, 270, "B"),   # VDD bulk
}

# The post-quantum site, U5, is a 5 x 5 mm QFN-32 placed bottom side up: pin positions in the
# design frame, from its centre.
SX, SY = PLACE["U5"][0], PLACE["U5"][1]

FOOTPRINT_LIBS = {"hidhop": LOCAL}


def mm(v):
    return pcbnew.FromMM(v)


def P(x, y):
    return pcbnew.VECTOR2I(mm(ORIGIN[0] + x), mm(ORIGIN[1] + y))


def export_netlist():
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "stick-c.net")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr",
                    "-o", out, SCH], check=True, capture_output=True)
    return open(out).read()


def parse_netlist(s):
    comps = {}
    body = s[s.index("(components"):s.index("(libparts")]
    for blk in re.split(r'\(comp\s+(?=\(ref )', body)[1:]:
        ref = re.search(r'\(ref "([^"]+)"\)', blk).group(1)
        value = re.search(r'\(value "([^"]*)"\)', blk).group(1)
        footprint = re.search(r'\(footprint "([^"]*)"\)', blk).group(1)
        # the symbol's own UUID, not the sheet path's "/"
        uuid = re.search(r'\(tstamps "([0-9a-f]{8}-[0-9a-f-]{27})"\)', blk).group(1)
        fields = dict(re.findall(r'\(field\s+\(name "([^"]+)"\)\s*"([^"]*)"\)', blk))
        dnp = re.search(r'\(property\s+\(name "dnp"\)', blk) is not None
        comps[ref] = dict(value=value, footprint=footprint, uuid=uuid, fields=fields, dnp=dnp)
    nets = {}
    body = s[s.index("(nets"):]
    for m in re.finditer(r'\(net\s+\(code "\d+"\)\s+\(name "([^"]*)"\)(.*?)(?=\(net\s+\(code|\Z)', body, re.S):
        nodes = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', m.group(2))
        nets[m.group(1)] = nodes
    return comps, nets


def load_fp(libref):
    lib, name = libref.split(":")
    path = FOOTPRINT_LIBS.get(lib, os.path.join(STD, lib + ".pretty"))
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        sys.exit("footprint not found: " + libref)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def edge_line(board, a, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.05))
    board.Add(s)


def edge_arc(board, start, mid, end):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(P(*start), P(*mid), P(*end))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.05))
    board.Add(s)


def outline(board):
    import math
    tw = 6.10 / 2   # the tongue itself is drawn by J1's footprint
    r = R_END
    k = r * (1 - math.cos(math.radians(45)))
    edge_line(board, (tw, STEP), (HW, STEP))
    edge_line(board, (HW, STEP), (HW, END - r))
    edge_arc(board, (HW, END - r), (HW - k, END - k), (HW - r, END))
    edge_line(board, (HW - r, END), (-HW + r, END))
    edge_arc(board, (-HW + r, END), (-HW + k, END - k), (-HW, END - r))
    edge_line(board, (-HW, END - r), (-HW, STEP))
    edge_line(board, (-HW, STEP), (-tw, STEP))


def zone(board, net, layer, pts, priority=0, rule=False):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if rule:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        z.SetDoNotAllowZoneFills(True)
        ls = pcbnew.LSET(); [ls.AddLayer(l) for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)]
        z.SetLayerSet(ls)
    else:
        z.SetNet(board.FindNet(net))
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(mm(0.2))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.2))
        z.SetThermalReliefSpokeWidth(mm(0.25))
    o = z.Outline(); o.NewOutline()
    for x, y in pts:
        o.Append(P(x, y))
    board.Add(z)
    return z


def track(board, net, layer, pts, w=0.2):
    n = board.FindNet(net)
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a)); t.SetEnd(P(*b))
        t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(n)
        board.Add(t)


def via(board, net, x, y, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(drill))
    v.SetNet(board.FindNet(net))
    board.Add(v)


F, B, I1, I2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu


def routes(board):
    """Every track and via, by net, in the design frame."""
    R = YC - 7.15          # the module's row of pads facing the plug (15..33)
    T = R - 0.3            # top edge of that row
    def t(net, layer, pts, w=0.2): track(board, net, layer, pts, w)
    def v(net, x, y, d=0.6, dr=0.3): via(board, net, x, y, d, dr)

    # USB D+ and D-: straight through the ESD part, then a coupled pair to the module's left
    # side, the D+ line outside. Full speed only; kept over the solid ground of inner layer 1.
    t("/USB_DP", F, [(-0.25, 2.7), (-0.25, 2.9), (-0.95, 3.6), (-0.95, 8.95), (-1.15, 9.15),
                     (-5.5, 9.15), (-5.7, 9.35), (-5.7, YC - 5.55), (-5.5, YC - 5.35), (-4.65, YC - 5.35)])
    t("/USB_DN", F, [(0.25, 2.7), (0.25, 2.9), (0.95, 3.6), (0.95, 9.3), (0.75, 9.5),
                     (-5.15, 9.5), (-5.35, 9.7), (-5.35, YC - 6.35), (-5.15, YC - 6.15), (-4.65, YC - 6.15)])
    # ESD part's ground and VBUS pins, each to a via between the two lines
    t("/GND", F, [(0, 4.9), (0, 4.45)]); v("/GND", 0, 4.45)
    t("/VBUS", F, [(0, 8.5), (0, 8.95)]); v("/VBUS", 0, 8.95)

    # CC: A5 to the 5.1k pull-down
    t("/CC", F, [(-0.75, 2.7), (-0.75, 2.85), (-1.35, 3.45), (-1.35, 4.2), (-2.05, 4.9), (-2.25, 4.92)], 0.15)
    t("/GND", F, [(-2.25, 5.88), (-2.25, 6.6)]); v("/GND", -2.25, 6.6)

    # VBUS contacts: A4/B9 left, A9/B4 right, each pair to a via
    for layer in (F, B):
        t("/VBUS", layer, [(-1.25, 2.7), (-1.25, 2.8), (-1.75, 3.3), (-1.95, 3.3)])
        t("/VBUS", layer, [(1.25, 2.7), (1.25, 2.8), (1.75, 3.3), (1.95, 3.3)])
    v("/VBUS", -1.95, 3.3); v("/VBUS", 1.95, 3.3)
    # ground contacts and shell: joined by the outer-layer pours

    # LDO: VBUS in from C1, ground and 3V3 out
    t("/VBUS", F, [(-4.98, 3.75), (-4.98, 4.4), (-4.5, 4.88), (-4.5, 5.56)], 0.3)
    t("/VBUS", F, [(-4.98, 4.4), (-5.6, 4.7)], 0.3); v("/VBUS", -5.6, 4.7)
    t("/GND", F, [(-4.02, 3.75), (-3.5, 4.3), (-3.3, 4.6)]); v("/GND", -3.3, 4.6)
    t("/GND", F, [(-5.45, 7.84), (-4.5, 7.9)]); v("/GND", -4.5, 7.9)
    t("/+3V3", F, [(-3.55, 7.84), (-2.85, 8.35)], 0.3); v("/+3V3", -2.85, 8.35)
    # LDO output capacitor
    t("/+3V3", F, [(-3.78, 11.0), (-4.6, 11.0)], 0.3); v("/+3V3", -4.6, 11.0)
    t("/GND", F, [(-2.82, 11.0), (-2.05, 11.0)]); v("/GND", -2.05, 11.0)

    # secure element: VCC, SCL, SDA towards the plug; ground under it
    U4X, U4Y = PLACE["U4"][0], PLACE["U4"][1]
    top = U4Y - 1.462 - 0.41
    t("/+3V3", F, [(U4X - 0.75, top), (3.2, 3.8), (3.2, 3.5)], 0.15); v("/+3V3", 3.2, 3.5)
    t("/I2C_SCL", F, [(U4X + 0.25, top), (4.25, 3.7), (4.25, 3.4)], 0.15); v("/I2C_SCL", 4.25, 3.4)
    t("/I2C_SDA", F, [(U4X + 0.75, top), (5.2, 4.0), (5.2, 3.7)], 0.15); v("/I2C_SDA", 5.2, 3.7)
    t("/+3V3", F, [(2.3, 5.52), (2.3, 4.2), (3.2, 3.5)], 0.2)
    t("/GND", F, [(2.3, 6.48), (1.95, 6.9), (1.95, 7.2)]); v("/GND", 1.95, 7.2)
    t("/GND", F, [(U4X + 0.6, U4Y + 0.5), (U4X + 0.75, U4Y + 1.05), (U4X + 0.75, U4Y + 1.462)])
    t("/GND", F, [(U4X + 0.75, U4Y + 1.462), (U4X + 0.75, U4Y + 1.95), (U4X + 0.3, U4Y + 2.4)]); v("/GND", U4X + 0.3, U4Y + 2.4)

    # I2C on the bottom: SCL and SDA from the module up the right side to the element,
    # through the pull-ups' vias
    t("/I2C_SCL", F, [(1.6, T), (1.95, YC - 8.05)], 0.15); v("/I2C_SCL", 1.95, YC - 8.05)
    t("/I2C_SDA", F, [(2.0, YC - 6.25), (2.0, YC - 5.35)], 0.15); v("/I2C_SDA", 2.0, YC - 5.35)
    t("/I2C_SCL", B, [(1.95, YC - 8.05), (2.45, YC - 8.55), (4.5, YC - 8.55), (5.0, YC - 9.05),
                      (5.0, 4.3), (4.25, 3.55), (4.25, 3.4)], 0.2)
    t("/I2C_SDA", B, [(2.0, YC - 5.35), (5.1, YC - 5.35), (5.6, YC - 5.85), (5.6, 4.3), (5.2, 3.9), (5.2, 3.7)], 0.2)
    v("/I2C_SCL", 5.0, 9.4); v("/I2C_SDA", 5.6, 10.0)
    t("/I2C_SCL", F, [(5.0, 9.4), (4.6, 9.8), (4.6, 10.72)], 0.2)
    t("/I2C_SDA", F, [(5.6, 10.0), (5.6, 10.72)], 0.2)
    t("/+3V3", F, [(4.6, 11.68), (4.2, 12.08), (4.2, 12.5)], 0.2); v("/+3V3", 4.2, 12.5)
    t("/+3V3", F, [(5.6, 11.68), (5.6, 12.1), (5.2, 12.5), (4.2, 12.5)], 0.2)

    # button, LEDs and their resistors
    t("/BTN", F, [(-0.8, T), (-0.8, 13.0), (-0.2, 12.4)], 0.2)
    t("/GND", F, [(3.0, 12.2), (2.2, 12.8)]); v("/GND", 2.2, 12.8)
    t("/LED2_K", F, [(0.0, 16.0), (0.0, T)], 0.2)
    t("/LED1_K", F, [(1.6, 16.0), (1.6, 16.6), (0.8, 17.4), (0.8, T)], 0.2)
    t("/LED1_A", F, [(1.6, 14.41), (2.0, 14.8), (3.12, 14.8)], 0.2)
    t("/LED2_A", F, [(0.0, 14.41), (0.0, 13.8), (0.4, 13.4), (2.8, 13.4), (3.12, 13.7)], 0.2)
    t("/+3V3", F, [(4.08, 13.7), (4.08, 14.8)], 0.2)
    t("/+3V3", F, [(4.08, 13.7), (4.08, 13.0), (4.2, 12.5)], 0.2)

    # module power: VBUS sense, VDD and VDDH from 3V3, their capacitors
    t("/VBUS", F, [(-4.5, 15.78), (-4.5, 16.25), (-4.0, 16.75), (-4.0, T)], 0.25)
    v("/VBUS", -4.0, 16.95)
    t("/+3V3", F, [(-2.9, 15.78), (-2.9, 16.25), (-2.4, 16.75), (-2.4, T)], 0.25)
    t("/+3V3", F, [(-1.6, 16.08), (-1.6, T)], 0.25)
    t("/+3V3", F, [(-2.4, 16.75), (-1.6, 16.75)], 0.25)
    v("/+3V3", -2.0, 16.4)
    t("/+3V3", F, [(-2.0, 16.4), (-2.0, 16.75)], 0.25)
    for x, y in ((-4.5, 13.6), (-2.9, 13.6), (-1.6, 14.4)):
        v("/GND", x, y)
    t("/GND", F, [(-4.5, 14.22), (-4.5, 13.6)]); t("/GND", F, [(-2.9, 14.22), (-2.9, 13.6)])
    t("/GND", F, [(-1.6, 15.12), (-1.6, 14.4)])

    # SWD: module pads to vias, then on the bottom along the left edge to the test pads at the
    # front left. Seen from the top, J2 (bottom side up) has the odd pads on the right:
    # 1 VCC, 3 nRESET, 5 GND from the front, and 2 SWDIO, 4 SWDCLK, 6 SWO on the left.
    t("/NRESET", F, [(-3.75, YC - 3.35), (-2.85, YC - 3.35)], 0.15); v("/NRESET", -2.85, YC - 3.35)
    t("/SWO", F, [(-3.75, YC - 0.15), (-2.85, YC - 0.15)], 0.15); v("/SWO", -2.85, YC - 0.15)
    t("/SWDIO", F, [(-4.65, YC + 1.85), (-5.7, YC + 1.85)], 0.15); v("/SWDIO", -5.7, YC + 1.85)
    t("/SWDCLK", F, [(-4.65, YC + 2.65), (-5.3, YC + 2.65), (-5.45, YC + 2.8)], 0.15); v("/SWDCLK", -5.45, YC + 2.8)
    JX, JY = PLACE["J2"][0], PLACE["J2"][1]
    L, Rc = JX - 1.27, JX + 1.27      # J2's left and right columns
    t("/SWDIO", B, [(-5.7, YC + 1.85), (-5.7, JY - 2.54), (L, JY - 2.54)], 0.15)
    t("/SWDCLK", B, [(-5.45, YC + 2.8), (-5.12, YC + 2.47), (-5.12, 26.4), (-5.3, 26.22), (-5.3, JY + 0.35),
                     (L, JY + 0.35)], 0.15)
    t("/SWO", B, [(-2.85, YC - 0.15), (-4.8, YC - 0.15), (-4.8, 19.0), (-3.3, 17.5), (-3.3, JY + 2.54)], 0.15)
    t("/NRESET", B, [(-2.85, YC - 3.35), (-2.85, 16.2), (-2.2, 15.55), (-2.2, JY), (Rc, JY)], 0.15)
    v("/+3V3", -1.6, 10.2)        # on inner layer 2's 3V3 trace
    t("/+3V3", B, [(-1.6, 10.2), (Rc, JY - 2.54)], 0.2)
    # pad 5 is ground: the bottom pour

    # Post-quantum site (U5, bottom, under the module; nothing fitted). It has an I2C bus of
    # its own, so a part fitted later never shares a wire with the secure element. Module pads
    # 21 (P0.05, SCL), 23 (P0.07, SDA), 25 (P1.08, RST) and 27 (P0.11, PIRQ) drop through vias
    # behind the second row of pads; SDA and SCL go straight to the site, RST and PIRQ cross
    # under it on inner layer 2 to vias beside pins 17 and 18.
    VY = YC - 5.35
    for x, net in ((1.2, "/PQC_SCL"), (0.4, "/PQC_SDA"), (-0.4, "/PQC_RST"), (-1.2, "/PQC_PIRQ")):
        t(net, F, [(x, YC - 6.25), (x, VY)], 0.15); v(net, x, VY)
    # pins, seen from the top: plug-side row 25..32 from the left (29 SDA, 30 SCL, 32 GND),
    # left side 24..17 from the plug (22 VDD, 20 TEST, 18 PIRQ, 17 RST), right side 1..8
    # from the plug (1 VDD, 2 GND, 6 SEL, 8 VDD), far row 16..9 from the left (16 GND, 14 VDD,
    # 9 GND); the exposed pad is ground
    top, bot, lft, rgt = SY - 2.45, SY + 2.45, SX - 2.45, SX + 2.45
    t("/PQC_SDA", B, [(0.4, VY), (SX + 0.25, top - 0.55), (SX + 0.25, top)], 0.15)
    t("/PQC_SCL", B, [(1.2, VY), (SX + 0.75, top)], 0.15)
    # pull-ups beside the vias, fed from the 3V3 via in front of the module
    t("/PQC_PIRQ", B, [(-1.05, 19.04), (-1.2, 19.4), (-1.2, VY)], 0.15)
    t("/PQC_SDA", B, [(0.0, 19.04), (0.4, 19.45), (0.4, VY)], 0.15)
    t("/PQC_SCL", B, [(1.05, 19.04), (1.2, 19.4), (1.2, VY)], 0.15)
    t("/+3V3", B, [(-1.05, 18.02), (1.05, 18.02)], 0.2)
    t("/+3V3", B, [(-1.05, 18.02), (-1.05, 16.9), (-1.55, 16.4), (-2.0, 16.4)], 0.2)
    # RST and PIRQ under the site on inner layer 2
    t("/PQC_RST", I2, [(-0.4, VY), (-0.4, 25.3), (-0.95, 25.85), (-2.85, 25.85)], 0.15); v("/PQC_RST", -2.85, 25.85)
    t("/PQC_PIRQ", I2, [(-1.2, VY), (-2.2, VY + 1.0), (-2.2, 23.9), (-2.55, 24.25), (-2.85, 24.25)], 0.15)
    v("/PQC_PIRQ", -2.85, 24.25)
    t("/PQC_PIRQ", B, [(-2.85, 24.25), (-2.65, SY + 1.25), (lft, SY + 1.25)], 0.15)
    t("/PQC_RST", B, [(-2.85, 25.85), (-2.0, 25.85), (-2.0, SY + 1.75)], 0.15)
    t("/PQC_RST", B, [(-2.85, 25.85), (-3.25, 26.39)], 0.15)              # R8
    # VDD: a via beside pin 22, and a bus round the right side and the far row, fed by a via
    v("/+3V3", -2.85, 22.65)
    t("/+3V3", B, [(-2.85, 22.65), (-2.65, SY - 0.75), (lft, SY - 0.75)], 0.2)
    t("/+3V3", B, [(-4.28, 23.45), (-4.28, 22.65), (-2.85, 22.65)], 0.2)  # R11
    t("/PQC_TEST", B, [(-3.26, 23.45), (lft, SY + 0.25)], 0.15)
    t("/+3V3", B, [(rgt, SY - 1.75), (5.4, SY - 1.75), (5.4, 26.86), (SX - 1.02, 26.86)], 0.25)
    t("/+3V3", B, [(rgt, SY + 1.75), (5.4, SY + 1.75)], 0.25)
    t("/+3V3", B, [(SX - 0.75, bot), (SX - 0.75, 26.86)], 0.2)           # pin 14 to C9
    v("/+3V3", 1.5, 26.86)
    t("/PQC_SEL", B, [(rgt, SY + 0.75), (3.8, SY + 0.75), (4.05, 24.05)], 0.15)
    # ground: the decoupling capacitors to the nearest ground pins, every ground pin to the
    # exposed pad
    t("/GND", B, [(rgt, SY - 1.25), (3.6, SY - 1.25), (4.0, 22.23)], 0.2)   # pin 2 to C7
    t("/GND", B, [(4.2, 22.23), (4.2, 23.17)], 0.2)                       # R10 to C7
    t("/GND", B, [(SX + 1.75, bot), (SX + 1.75, 26.2), (3.95, 26.2)], 0.2)  # pin 9 to C8
    t("/GND", B, [(SX - 1.75, bot), (SX - 1.75, 26.86)], 0.2)            # pin 16 to C9
    for a, b in (((SX + 1.75, top + 0.2), (SX + 1.75, top + 0.85)),      # 32
                 ((rgt - 0.2, SY - 1.25), (rgt - 0.85, SY - 1.25)),      # 2
                 ((lft + 0.2, SY - 1.25), (lft + 0.85, SY - 1.25)),      # 23
                 ((SX - 1.75, bot - 0.2), (SX - 1.75, bot - 0.85)),      # 16
                 ((SX + 1.75, bot - 0.2), (SX + 1.75, bot - 0.85))):     # 9
        t("/GND", B, [a, b], 0.15)

    # inner layer 2: VBUS and 3V3 as traces, the rest of the layer is ground
    t("/VBUS", I2, [(-1.95, 3.3), (1.95, 3.3)], 0.3)
    t("/VBUS", I2, [(-1.95, 3.3), (-5.6, 4.7)], 0.3)
    t("/VBUS", I2, [(0, 8.95), (0.7, 8.25), (0.7, 4.0), (1.4, 3.3)], 0.3)
    t("/VBUS", I2, [(-5.6, 4.7), (-5.85, 4.95), (-5.85, 15.2), (-4.6, 16.45), (-4.0, 16.95)], 0.3)
    t("/+3V3", I2, [(-2.85, 8.35), (-2.85, 10.2), (-3.65, 11.0), (-4.6, 11.0)], 0.3)
    t("/+3V3", I2, [(-2.85, 10.2), (-0.9, 10.2), (-0.9, 15.0), (-2.0, 16.1), (-2.0, 16.4)], 0.3)
    t("/+3V3", I2, [(-0.9, 10.2), (2.6, 10.2), (2.6, 4.1), (3.2, 3.5)], 0.3)
    t("/+3V3", I2, [(2.6, 10.2), (4.2, 11.8), (4.2, 12.5)], 0.3)
    # to the post-quantum site: down the left under the module, to the vias at pin 22 and on
    # the site's bus
    t("/+3V3", I2, [(-2.0, 16.4), (-3.5, 17.9), (-3.5, 26.86), (1.5, 26.86)], 0.3)
    t("/+3V3", I2, [(-3.5, 22.2), (-2.85, 22.65)], 0.3)

    # stitching: ground vias where the routing leaves room, outside the antenna keep-out
    v("/GND", 5.5, YC + 3.2); v("/GND", -5.65, YC + 3.65); v("/GND", 4.6, 17.4); v("/GND", -4.7, 12.3)
    t("/GND", F, [(-4.8, T), (-4.7, 17.35)]); v("/GND", -4.7, 17.35)   # module pad 33


def labels(board):
    """Bottom silkscreen: the board's name and revision, and the module's FCC ID."""
    for text, x in (("HID-HOP Stick C v0.2", 3.8), ("Contains FCC ID:", 2.5), ("SH6MDBT50Q", 1.2)):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetLayer(pcbnew.B_SilkS)
        t.SetPosition(P(x, 11.0))
        t.SetTextAngleDegrees(90)
        t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        t.SetTextThickness(mm(0.12))
        t.SetMirrored(True)
        board.Add(t)


def main():
    comps, nets = parse_netlist(export_netlist())
    pinnet = {(r, p): n for n, nodes in nets.items() for r, p in nodes}

    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(THICKNESS))
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.45)
    ds.m_MinThroughDrill = mm(0.2)
    ds.m_CopperEdgeClearance = mm(0.3)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(mm(0.2)); nc.SetClearance(mm(0.15))
    nc.SetViaDiameter(mm(0.6)); nc.SetViaDrill(mm(0.3))

    for name in nets:
        board.Add(pcbnew.NETINFO_ITEM(board, name))

    for ref, c in sorted(comps.items()):
        fp = load_fp(c["footprint"])
        fp.SetReference(ref); fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
        for name in ("Datasheet", "Description"):
            fp.SetField(name, c["fields"].get(name, ""))
        x, y, rot, side = PLACE[ref]
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        if side == "B":
            fp.Flip(P(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        for pad in fp.Pads():
            n = pinnet.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(board.FindNet(n))
        fp.SetDNP(c["dnp"])
        if c["dnp"]:
            # No stencil openings for a part that is not fitted: the bottom stencil, if the
            # plug's contacts need one, must not put paste on the empty post-quantum site.
            # KiCad applies no margin to paste-only openings (U5's nine on its exposed pad),
            # so those are removed from the stencil file by hand (stick-c/README.md).
            fp.SetLocalSolderPasteMarginRatio(-1.0)
        # Reference designators stay on the fabrication layer only: at this density they
        # cannot sit on the silkscreen without covering pads.
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)

    outline(board)

    # Antenna keep-out from the module end to the board end, edge to edge, all copper layers.
    # The module's own keep-out stops 0.1 mm short of the board edges; this one closes them.
    ka = YC + 4.0
    zone(board, None, F, [(-HW - 0.5, ka), (HW + 0.5, ka), (HW + 0.5, END + 0.5), (-HW - 0.5, END + 0.5)],
         rule=True)

    # Ground everywhere the antenna allows: inner layer 1 solid, the other three as pours.
    full = [(-HW, STEP), (HW, STEP), (HW, END), (-HW, END)]
    tongue = [(-3.05, 0.0), (3.05, 0.0)]
    gnd_outline = [(-3.05, 0.0), (3.05, 0.0), (3.05, STEP), (HW, STEP), (HW, END), (-HW, END), (-HW, STEP), (-3.05, STEP)]
    for layer in (F, I1, I2, B):
        zone(board, "/GND", layer, gnd_outline)

    routes(board)
    labels(board)

    # Parts marked DNP stay off the assembly: the assembly drawing (fab layers) shows them in
    # outline and crossed out, never hidden, so the assembler sees the site is to stay empty.
    po = board.GetPlotOptions()
    po.SetHideDNPFPsOnFabLayers(False)
    po.SetSketchDNPFPsOnFabLayers(True)
    po.SetCrossoutDNPFPsOnFabLayers(True)
    board.SetPlotOptions(po)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
