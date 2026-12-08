"""Draws the Cozy Trivia icon: a cream mug on a saucer, on terracotta.

Usage: python tools/make_icon.py src/assets/icon.png
"""

import sys

from PIL import Image, ImageDraw

OUT = sys.argv[1]
S = 4096                      # draw big, shrink for smooth edges
SCALE = 0.7                   # size of the mug and saucer, relative to the original design
TERRACOTTA = (196, 122, 85)
TERRA_LIGHT = (206, 136, 100)
TERRA_DARK = (168, 98, 66)
CREAM = (255, 251, 244)
OATMEAL = (241, 220, 203)

img = Image.new("RGB", (S, S), TERRACOTTA)
d = ImageDraw.Draw(img)


def u(x):  # fraction of canvas -> pixels
    return int(x * S)


def p(x):  # position in the original design -> scaled toward the centre
    return u(0.5 + (x - 0.5) * SCALE)


def size(x):  # length in the original design -> scaled
    return u(x * SCALE)


# soft lighter circle behind the mug
d.ellipse([u(0.10), u(0.10), u(0.90), u(0.90)], fill=TERRA_LIGHT)

# saucer
d.ellipse([p(0.13), p(0.665), p(0.87), p(0.795)], fill=TERRA_DARK)
d.ellipse([p(0.14), p(0.645), p(0.86), p(0.770)], fill=OATMEAL)

# handle (ring on the right)
hx, hy, hr, hw = p(0.725), p(0.465), size(0.135), size(0.055)
d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=CREAM)
d.ellipse([hx - hr + hw, hy - hr + hw, hx + hr - hw, hy + hr - hw], fill=TERRA_LIGHT)

# mug body: square top, rounded bottom, centered on the saucer
body = [p(0.27), p(0.25), p(0.73), p(0.71)]
d.rounded_rectangle(body, radius=size(0.09), fill=CREAM)
d.rectangle([body[0], body[1], body[2], body[1] + size(0.09)], fill=CREAM)
# rim
d.rectangle([body[0], body[1], body[2], body[1] + size(0.032)], fill=OATMEAL)

img.resize((1024, 1024), Image.LANCZOS).save(OUT)
print("saved", OUT)
