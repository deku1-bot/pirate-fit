"""Rebuild Pirate Fit's images, icons and splash screens at full quality from their originals.
run from gym-log/:  python -I assets-src/build-images.py"""
import sys, os
from PIL import Image, ImageFilter

here = os.path.dirname(os.path.abspath(__file__))
user, photos, out = os.path.join(here, "pirates"), os.path.join(here, "photos"), os.path.join(here, "..", "www", "img")
os.makedirs(os.path.join(out, "av"), exist_ok=True)

def save(im, path, q=92):
    """photos are written as WebP (about half the size of JPEG at the same look); q is the old JPEG quality"""
    path = os.path.splitext(path)[0] + ".webp"
    im.save(path, "WEBP", quality=q - 6, method=6)
    old = os.path.splitext(path)[0] + ".jpg"
    if os.path.exists(old):
        os.remove(old)

def crisp(im, size):
    """resize with Lanczos, then a light unsharp mask to restore edge contrast"""
    im = im.resize(size, Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2))

# pirate portraits: the square above each name label, at native resolution, upscaled 1.6x for 3x-density screens
grids = [
    ("grid-1.png", [0, 255, 504, 753, 1003], [0, 328, 649, 957],
     "luffy zoro sanji nami robin ace sabo shanks blackbeard dragon bartolomeo loki law kid yamato jinbe doflamingo katakuri mihawk crocodile"),
    ("grid-2.png", [0, 252, 502, 753, 1003], [0, 317, 631, 946],
     "whitebeard roger garp rayleigh hancock marco enel aokiji akainu kizaru fujitora greenbull buggy perona rebecca kuma sengoku shirahoshi vivi yasopp"),
]
AV = 384
for f, xs, ys, names in grids:
    im = Image.open(os.path.join(user, f)).convert("RGB")
    names = names.split()
    k = 0
    for y in ys:
        for x in xs:
            s = 242
            tile = im.crop((x + 3, y + 3, x + 3 + s, y + 3 + s))
            save(crisp(tile, (AV, AV)), os.path.join(out, "av", names[k] + ".jpg"), 92)
            k += 1

# crew picture for the Log tab: full original resolution
crew = Image.open(os.path.join(user, "crew.png")).convert("RGB")
save(crew, os.path.join(out, "hero-crew.jpg"), 88)

# workout and progress banners: wider framing, 1200px wide (16:10)
p3 = Image.open(os.path.join(photos, "3.png")).convert("RGB")
# workout banner: "One rep at a time." Luffy at sunset, 4:3 from the caption down to the rock
save(Image.open(os.path.join(user, "routine.png")).convert("RGB").crop((0, 150, 1254, 1090)), os.path.join(out, "hero-active.jpg"), 86)

# theme tab icons, cut from each theme's mockup (assets-src/themes/<theme>.png, 756x1344) with a soft round edge
# per theme: centre height of the Log, Progress and Me icons, and the Progress icon's size
TH = {"luffy": (1242, 1240, 1240, 92), "zoro": (1260, 1255, 1255, 92), "sanji": (1240, 1235, 1240, 92),
      "shanks": (1235, 1235, 1235, 88), "mihawk": (1232, 1232, 1232, 90), "ace": (1247, 1230, 1250, 104),
      "sabo": (1262, 1242, 1262, 120), "law": (1235, 1235, 1235, 88), "buggy": (1242, 1217, 1235, 116),
      "usopp": (1240, 1240, 1240, 88), "loki": (1245, 1225, 1243, 112), "brook": (1240, 1220, 1240, 116),
      "doflamingo": (1235, 1235, 1235, 88)}
tdir = os.path.join(out, "theme")
os.makedirs(tdir, exist_ok=True)
fm = Image.new("L", (128, 128), 0)
for y in range(128):
    for x in range(128):
        r = ((x - 63.5) ** 2 + (y - 63.5) ** 2) ** .5 / 64
        fm.putpixel((x, y), 255 if r < .78 else max(0, int(255 * (1 - (r - .78) / .22))))
def unsparkle(names):
    """The mockups carry Gemini's sparkle watermark over the Me icon: white blended at ~40% at the same spot in
    every mockup (out = a*255 + (1-a)*orig). Estimate a from all mockups (the second-darkest per pixel, where
    the background is plain), keep it to the star's diamond, then invert the blend exactly."""
    import numpy as np
    X0, Y0, X1, Y1 = 595, 1180, 680, 1265
    ims = {t: np.asarray(Image.open(os.path.join(here, "themes", t + ".png")).convert("RGB")).astype(np.float64) for t in names}
    est = []
    for a in ims.values():
        ring = np.concatenate([a[Y0 - 6:Y0, X0:X1].reshape(-1, 3), a[Y1:Y1 + 6, X0:X1].reshape(-1, 3),
                               a[Y0:Y1, X0 - 6:X0].reshape(-1, 3), a[Y0:Y1, X1:X1 + 6].reshape(-1, 3)]).mean(1)
        bg = np.percentile(ring, 30)
        est.append((a[Y0:Y1, X0:X1].mean(2) - bg) / (255 - bg))
    al = np.clip(np.sort(np.array(est), 0)[1], 0, .6)
    yy, xx = np.mgrid[0:Y1 - Y0, 0:X1 - X0]
    cy = np.argmax(np.convolve(al.sum(1), np.ones(9), "same"))  # star centre: peak of the row and column sums
    cx = np.argmax(np.convolve(al.sum(0), np.ones(9), "same"))
    al[(abs(xx - cx) / 26 + abs(yy - cy) / 26 > 1.08) | (al < .03)] = 0
    al = al[..., None]
    out = {}
    for t, a in ims.items():
        a = a.copy()
        a[Y0:Y1, X0:X1] = (a[Y0:Y1, X0:X1] - al * 255) / (1 - al)
        out[t] = Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8))
    return out

clean = unsparkle(list(TH))
for t, (yl, yp, ym, sp) in TH.items():
    m = clean[t]
    for tab, cx, cy, s in (("log", 126, yl, 82), ("progress", 378, yp, sp), ("me", 630, ym, 82)):
        ic = m.crop((cx - s // 2, cy - s // 2, cx - s // 2 + s, cy - s // 2 + s)).resize((128, 128), Image.LANCZOS).convert("RGBA")
        ic.putalpha(fm)
        ic.save(os.path.join(tdir, "%s-%s.webp" % (t, tab)), "WEBP", quality=90, method=6)
# progress banner: the "Train like the Worst Generation" poster, uncropped at full resolution
save(Image.open(os.path.join(user, "worst-gen.png")).convert("RGB"), os.path.join(out, "hero-progress.jpg"), 88)

# default face when no avatar is chosen
save(crisp(p3.crop((170, 260, 570, 660)), (512, 512)), os.path.join(out, "face.jpg"), 90)

# app icon (Pirate Fit) for Android, the web app and the header, plus the Android splash
BG = (5, 11, 20)  # the dark edge colour of icon.png
icon = Image.open(os.path.join(user, "icon.png")).convert("RGB")
res = os.path.join(here, "..", "android", "app", "src", "main", "res")
icons = os.path.join(here, "..", "www", "icons")

def png(im, path):
    im.save(path, "PNG", optimize=True)

def placed(size, frac):
    """icon.png scaled to frac of a square canvas filled with the edge colour"""
    c = Image.new("RGB", (size, size), BG)
    s = round(size * frac)
    c.paste(icon.resize((s, s), Image.LANCZOS), ((size - s) // 2, (size - s) // 2))
    return c

def round_mask(im):
    m = Image.new("L", (im.width * 4, im.height * 4), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(m).ellipse((0, 0, m.width - 1, m.height - 1), fill=255)
    out = im.convert("RGBA")
    out.putalpha(m.resize(im.size, Image.LANCZOS))
    return out

# adaptive icon: the launcher shows the middle 72 of 108 dp, masked to a circle on most phones,
# so the poster sits at 64% of the layer: the title and tagline stay inside the circle
for d, k in [("ldpi", .75), ("mdpi", 1), ("hdpi", 1.5), ("xhdpi", 2), ("xxhdpi", 3), ("xxxhdpi", 4)]:
    f = os.path.join(res, "mipmap-" + d)
    png(placed(round(108 * k), .64), os.path.join(f, "ic_launcher_foreground.png"))
    png(icon.resize((round(48 * k),) * 2, Image.LANCZOS), os.path.join(f, "ic_launcher.png"))
    png(round_mask(placed(round(48 * k), .9)), os.path.join(f, "ic_launcher_round.png"))
    bgp = os.path.join(f, "ic_launcher_background.png")
    if os.path.exists(bgp):
        os.remove(bgp)

png(icon.resize((192, 192), Image.LANCZOS), os.path.join(icons, "icon-192.png"))
png(icon.resize((512, 512), Image.LANCZOS), os.path.join(icons, "icon-512.png"))
png(placed(512, .76), os.path.join(icons, "maskable-512.png"))
# iPhone home-screen icon for the web version: fills the tile, iOS rounds the corners
png(icon.crop((56, 56, 1198, 1198)).resize((180, 180), Image.LANCZOS), os.path.join(icons, "apple-touch-icon.png"))
# header mark: hat, skull and crossbones without the lettering
png(crisp(icon.crop((262, 112, 992, 842)), (96, 96)), os.path.join(icons, "mark.png"))

# splash screen: the icon centred on the dark edge colour, so launch flows into the intro video.
# One small layered drawable (colour + 160dp icon) instead of a full-screen PNG per screen size.
for root, dirs, files in os.walk(res, topdown=False):
    for n in files:
        if n in ("splash.png", "splash_icon.jpg"):
            os.remove(os.path.join(root, n))
    if os.path.basename(root).startswith("drawable-") and not os.listdir(root):
        os.rmdir(root)
for d, k in [("mdpi", 1), ("hdpi", 1.5), ("xhdpi", 2), ("xxhdpi", 3), ("xxxhdpi", 4)]:
    f = os.path.join(res, "drawable-" + d)
    os.makedirs(f, exist_ok=True)
    save(icon.resize((round(160 * k),) * 2, Image.LANCZOS), os.path.join(f, "splash_icon.jpg"), 90)
with open(os.path.join(res, "drawable", "splash.xml"), "w", encoding="utf-8") as fh:
    fh.write('<?xml version="1.0" encoding="utf-8"?>\n'
             '<layer-list xmlns:android="http://schemas.android.com/apk/res/android">\n'
             '    <item android:drawable="@color/ic_launcher_background" />\n'
             '    <item><bitmap android:gravity="center" android:src="@drawable/splash_icon" /></item>\n'
             '</layer-list>\n')

# iOS: the 1024 icon fills the tile (iOS rounds the corners itself, so the poster's own dark frame is trimmed),
# and the launch image is the icon on the dark colour, cropped to the screen by the storyboard
xa = os.path.join(here, "..", "ios", "App", "App", "Assets.xcassets")
if os.path.isdir(xa):
    png(icon.crop((56, 56, 1198, 1198)).resize((1024, 1024), Image.LANCZOS), os.path.join(xa, "AppIcon.appiconset", "AppIcon-512@2x.png"))
    sp = os.path.join(xa, "Splash.imageset")
    for n in os.listdir(sp):
        if n.endswith(".png"):
            os.remove(os.path.join(sp, n))
    c = Image.new("RGB", (2732, 2732), BG)
    c.paste(icon.resize((700, 700), Image.LANCZOS), (1016, 1016))
    png(c, os.path.join(sp, "splash.png"))
    with open(os.path.join(sp, "Contents.json"), "w", encoding="utf-8") as fh:
        fh.write('{\n  "images" : [ { "idiom" : "universal", "filename" : "splash.png" } ],\n  "info" : { "version" : 1, "author" : "xcode" }\n}\n')

tot = 0
for root, _, files in os.walk(out):
    for n in files:
        tot += os.path.getsize(os.path.join(root, n))
print("img folder total: %d KB" % (tot // 1024))
