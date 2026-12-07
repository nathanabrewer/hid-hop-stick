# Writes outline-only 3D models (VRML) for parts whose maker publishes no 3D model:
#   lib/hidhop.3dshapes/USB_C_Plug_XKB_U261-241N-4BS60_outline.wrl
# They are plain boxes at the parts' outer dimensions, for size and placement checks only.
# They are not the parts' real shapes.
#
# Coordinates are footprint millimetres (x right, y down as in the footprint, z up from the
# board's top surface). VRML models in KiCad use 1 unit = 0.1 inch, and their y axis points
# the other way, so each point is written as (x, -y, z) / 2.54.
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "hidhop.3dshapes")


def box(x0, x1, y0, y1, z0, z1, rgb):
    pts = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    pts = ["%.4f %.4f %.4f" % (x / 2.54, -y / 2.54, z / 2.54) for x, y, z in pts]
    # counter-clockwise seen from outside, in the written (y-flipped) frame
    faces = "0 1 3 2 -1 4 6 7 5 -1 0 4 5 1 -1 2 3 7 6 -1 0 2 6 4 -1 1 5 7 3 -1"
    return ("Shape { appearance Appearance { material Material { diffuseColor %.2f %.2f %.2f "
            "specularColor 0.2 0.2 0.2 shininess 0.3 } }\n"
            "  geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ %s ] }\n"
            "    coordIndex [ %s ] } }\n" % (rgb + (", ".join(pts), faces)))


def write(name, shapes):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w") as f:
        f.write("#VRML V2.0 utf8\n# Outline only: outer dimensions, not the part's real shape.\n")
        f.writelines(shapes)


METAL = (0.50, 0.50, 0.53)
GREEN = (0.10, 0.42, 0.22)
GOLD = (0.85, 0.70, 0.35)

# USB-C plug: the shell envelope of a Type-C plug (8.25 x 2.40 mm), 10.5 mm long from the
# XKB drawing, centred on the 0.80 mm board's mid-plane. The footprint's origin is the tip of
# the board tongue; the shell front is 9.6 mm beyond it and its back face is at the step
# (y = 0.9).
write("USB_C_Plug_XKB_U261-241N-4BS60_outline.wrl",
      [box(-4.125, 4.125, -9.6, 0.9, -0.8, 1.6, METAL)])

print("wrote", OUT)
