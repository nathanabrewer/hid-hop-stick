# Usage: python3 gen_usb_c_plug_xkb.py ../hidhop.pretty/USB_C_Plug_XKB_U261-241N-4BS60.kicad_mod
# Generates the XKB U261-241N-4BS60 straddle USB-C plug footprint from its drawing (rev A1, 2024-11-14).
# Coordinates: board tip (the tongue end that enters the plug housing) at y=0, board extends to +y,
# viewed from the top (F.Cu). A-row on F.Cu, B-row on B.Cu.
import sys
out = sys.argv[1]
P = 0.50            # contact pitch
NW, NL = 0.30, 1.50 # signal pad width/length
NY0 = 1.20          # signal pad near edge, from the tip
SW, SL = 0.70, 1.40 # shell (ground latch) pad
SY0 = 1.30
SX = 7.21 / 2       # shell pad centre
TW, TL, CH = 6.10, 0.90, 0.20  # tongue width, length (into the housing), tip chamfer
HOUSING_BACK = TL   # housing back face sits at the step
FRONT = HOUSING_BACK - 10.50   # shell front
L = []
def f(v): return f"{v:.4f}".rstrip('0').rstrip('.') if '.' in f"{v:.4f}" else f"{v}"
def line(x1,y1,x2,y2,layer,w=0.1):
    L.append(f'\t(fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width {w}) (type default)) (layer "{layer}"))')
def rect(x1,y1,x2,y2,layer,w=0.05):
    for a in ((x1,y1,x2,y1),(x2,y1,x2,y2),(x2,y2,x1,y2),(x1,y2,x1,y1)): line(*a,layer,w)
def text(t,x,y,layer,size=0.4,rot=0):
    mirror = " (justify mirror)" if layer.startswith("B.") else ""
    L.append(f'\t(fp_text user "{t}" (at {f(x)} {f(y)} {rot}) (layer "{layer}") (effects (font (size {size} {size}) (thickness {size*0.15:.3f})){mirror}))')
hdr = f'''(footprint "USB_C_Plug_XKB_U261-241N-4BS60"
\t(version 20241229)
\t(generator "pcbnew")
\t(layer "F.Cu")
\t(descr "USB Type-C plug, 24 contacts, straddle mount on a 0.80 +/-0.05 mm board edge (XKB U261-241N-4BS60, LCSC C319150). Pads from the maker's drawing rev A1 (2024-11-14), cable-side PCB layout. Board tip at y=0: a {TW:.2f} x {TL:.2f} mm tongue enters the plug housing; the board may widen from y={TL:.2f}. A contacts on F.Cu, B contacts on B.Cu, numbered as the USB Type-C specification's plug front view. SH = shell ground-latch pads.")
\t(tags "USB C Type-C plug male straddle paddle 0.8mm stick")
\t(attr smd)
\t(property "Reference" "J1" (at 0 4.0 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))
\t(property "Value" "USB_C_Plug_XKB_U261-241N-4BS60" (at 0 5.2 0) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.09))))'''
pads = []
ycn = NY0 + NL/2
for n in range(1,13):
    xa = -(2.75) + P*(n-1)   # A1 at -x when viewed from the top with the tip up
    pads.append(f'\t(pad "A{n}" smd rect (at {f(xa)} {f(ycn)}) (size {NW} {NL}) (layers "F.Cu" "F.Paste" "F.Mask"))')
for n in range(1,13):
    xb = 2.75 - P*(n-1)      # B1 opposite A1 (the plug's 180-degree symmetry)
    pads.append(f'\t(pad "B{n}" smd rect (at {f(xb)} {f(ycn)}) (size {NW} {NL}) (layers "B.Cu" "B.Paste" "B.Mask"))')
ysc = SY0 + SL/2
for side in ("F","B"):
    for sx in (-SX, SX):
        pads.append(f'\t(pad "SH" smd rect (at {f(sx)} {f(ysc)}) (size {SW} {SL}) (layers "{side}.Cu" "{side}.Paste" "{side}.Mask"))')
# tongue outline on Edge.Cuts
hw = TW/2
pts = [(-hw,TL),(-hw,CH),(-hw+CH,0),(hw-CH,0),(hw,CH),(hw,TL)]
for a,b in zip(pts,pts[1:]): line(*a,*b,"Edge.Cuts",0.05)
# fab: plug body (shell 8.25 wide; housing width not dimensioned, drawn at shell width)
rect(-8.25/2, FRONT, 8.25/2, HOUSING_BACK, "F.Fab", 0.1)
line(-8.25/2, HOUSING_BACK-3.0, 8.25/2, HOUSING_BACK-3.0, "F.Fab", 0.05)
text("PLUG BODY", 0, FRONT+3.0, "F.Fab", 0.6)
text("A1", -2.75, NY0+NL+0.45, "F.Fab", 0.35)
text("A12", 2.75, NY0+NL+0.45, "F.Fab", 0.35)
text("B1", 2.75, NY0+NL+0.45, "B.Fab", 0.35)
text("B12", -2.75, NY0+NL+0.45, "B.Fab", 0.35)
text("BOARD 0.80 +/-0.05 mm; WIDEN ONLY FROM HERE", 0, TL-0.3, "Dwgs.User", 0.25)
line(-6, TL, 6, TL, "Dwgs.User", 0.05)
# courtyards: plug body off the board edge plus the solder tails on both faces
for side in ("F","B"):
    rect(-4.4, FRONT-0.25, 4.4, NY0+NL+0.25, f"{side}.CrtYd", 0.05)
# silkscreen: where the housing ends, so placement keeps clear of it
line(-4.2, NY0+NL+0.2, -3.9, NY0+NL+0.2, "F.SilkS", 0.12)
line(4.2, NY0+NL+0.2, 3.9, NY0+NL+0.2, "F.SilkS", 0.12)
open(out,"w").write(hdr+"\n"+"\n".join(L+pads)+"\n)\n")
print("pads", len(pads))
