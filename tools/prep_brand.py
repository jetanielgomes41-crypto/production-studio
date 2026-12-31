"""Makes the small brand images shipped in static/brand from the full-size brand kit.
Usage: python3 tools/prep_brand.py "/path/to/EIGER VISUAL - BRANDING folder"
Masks are 8-bit alpha masks (white = ink). The program recolours them for any brand colour."""
import os, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src = sys.argv[1]; out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "brand")
os.makedirs(out, exist_ok=True)

def mask(name, width, dest):
    im = Image.open(os.path.join(src, name)).convert("RGBA")
    a = im.getchannel("A")
    bb = a.point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb: a = a.crop(bb)
    h = round(a.height * width / a.width)
    a = a.resize((width, h), Image.LANCZOS)
    a.save(os.path.join(out, dest), optimize=True); print(dest, a.size, os.path.getsize(os.path.join(out, dest)) // 1024, "KB")

def logo(name, width, dest):
    im = Image.open(os.path.join(src, name)).convert("RGBA")
    bb = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb: im = im.crop(bb)
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(os.path.join(out, dest), optimize=True); print(dest, im.size, os.path.getsize(os.path.join(out, dest)) // 1024, "KB")

mask("EIGER LOGO - MOUNTAIN SILLUETTE Glacier Gray.png", 1600, "mark.png")
mask("02 PATTERN - MOUNTAIN RIDGE_GREY.png", 1800, "ridge.png")
mask("01 PATTERN - VIEWFINDER.png", 2400, "dots.png")
mask("01 PATTERN - CROSSPOINT_GREY.png", 160, "cross.png")
logo("EIGER LOGO - MOUNTAIN+NAME_SIDE Black1.png", 1200, "logo_light.png")
logo("EIGER LOGO - MOUNTAIN+NAME_SIDE White1.png", 1200, "logo_dark.png")
