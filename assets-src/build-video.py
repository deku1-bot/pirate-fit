"""Rebuild the launch video www/media/intro.mp4 from the original Gemini clip, at higher quality.
run from gym-log/:  python -I assets-src/build-video.py        (PREVIEW=some.png only writes a watermark before/after)

1. removes Gemini's sparkle watermark (bottom right) by inverting its white alpha blend, frame by frame, directly on
   the video's YUV planes (brightness at full resolution, colour at half, as the video stores them)
2. light denoise, then a Lanczos upscale 720x1280 -> 1080x1920 with contrast-adaptive sharpening, so the phone
   no longer stretches a 720p picture itself (that stretch is what made it look grainy)
3. encodes H.264 High at 10 Mbit/s with the Windows Media Foundation encoder (assets-src/mfenc.ps1), since the
   available ffmpeg build has no H.264 encoder

needs: ffmpeg (on PATH, or set FFMPEG), numpy, Pillow, Windows 10+ for the encoder
"""
import os, shutil, subprocess, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, "..")
SRC = os.path.join(root, "gemini_generated_video_afe57471.mp4")
OUT = os.path.join(root, "www", "media", "intro.mp4")
TMP = os.path.join(os.environ.get("TEMP", here), "piratefit-intro.avi")
FF = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or r"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\FloXpress\bin\ffmpeg.exe"
W, H, FPS = 720, 1280, 24

def star(size, cx, cy, r, k, ss=4):
    """alpha mask of the Gemini sparkle: 4 tips at radius r around (cx, cy), concave sides (k < 1), anti-aliased"""
    y, x = np.mgrid[0:size * ss, 0:size * ss] / ss + .5 / ss
    m = ((abs(x - cx) / r) ** k + (abs(y - cy) / r) ** k <= 1).astype(np.float64)
    return m.reshape(size, ss, size, ss).mean((1, 3))

# ---------- read frames as planar YUV 4:2:0 ----------
raw = subprocess.run([FF, "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True, check=True).stdout
FS = W * H * 3 // 2
N = len(raw) // FS
buf = np.frombuffer(raw, np.uint8).reshape(N, FS)
Yp = buf[:, :W * H].reshape(N, H, W)
Up = buf[:, W * H:W * H * 5 // 4].reshape(N, H // 2, W // 2)
Vp = buf[:, W * H * 5 // 4:].reshape(N, H // 2, W // 2)
print(N, "frames")

# ---------- measure the watermark (on brightness) ----------
# The scenes behind it change a lot, so each pixel's low percentiles over the clip show a smooth "floor"
# everywhere except under the star, where white was blended in: v = a*white + (1-a)*floor. Floors are fitted
# around the star for several percentiles; regressing the star's values on them gives a and the white level.
X0, Y0, S = 550, 1110, 100                      # window around the sparkle (near 600,1159, ~24 px radius); even
win = Yp[:, Y0:Y0 + S, X0:X0 + S].astype(np.float64)
yy, xx = np.mgrid[0:S, 0:S] / S
basis = np.stack([np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy], -1)
lo = np.percentile(win, 5, axis=0)
med = np.median(lo)
cy0, cx0 = [c.mean() for c in np.nonzero(lo > med + (lo.max() - med) / 3)]
outside = (abs(yy * S - cy0) + abs(xx * S - cx0)) > 34

def floor_of(m):
    return basis @ np.linalg.lstsq(basis[outside], m[outside], rcond=None)[0]

# strength from statistics over all frames: under the star the scene's spread shrinks by (1-a) and its mean moves
# toward white; colour planes are measured the same way (their spread around neutral 128 shrinks by (1-ac))
dist = abs(yy * S - cy0) + abs(xx * S - cx0)
inn, ring = dist < 8, (dist > 34) & (dist < 46)
A0 = 1 - win[:, inn].std() / win[:, ring].std()
WHITE = (win[:, inn].mean() - (1 - A0) * win[:, ring].mean()) / A0
h = S // 2
cdist = abs(np.mgrid[0:h, 0:h][0] - cy0 / 2) + abs(np.mgrid[0:h, 0:h][1] - cx0 / 2)
AC = 1 - np.mean([abs(P[:, Y0 // 2:Y0 // 2 + h, X0 // 2:X0 // 2 + h].astype(np.float64) - 128)[:, cdist < 4].mean() /
                  abs(P[:, Y0 // 2:Y0 // 2 + h, X0 // 2:X0 // 2 + h].astype(np.float64) - 128)[:, (cdist > 17) & (cdist < 23)].mean()
                  for P in (Up, Vp)])
amap = (lo - floor_of(lo)) / (WHITE - floor_of(lo))
print("blend: alpha %.3f (colour %.3f), white level %.1f" % (A0, AC, WHITE))

def cost(A, cx, cy, r, k):
    return ((A * star(S, cx, cy, r, k) - amap) ** 2).sum()

best = (cost(A0, cx0, cy0, 26, .6), A0, cx0, cy0, 26., .6)
for step in (2., 1., .5, .25, .125):
    improved = True
    while improved:
        improved = False
        _, A, cx, cy, r, k = best
        for dA, dx, dy, dr, dk in ((.02, 0, 0, 0, 0), (-.02, 0, 0, 0, 0), (0, step, 0, 0, 0), (0, -step, 0, 0, 0), (0, 0, step, 0, 0),
                                   (0, 0, -step, 0, 0), (0, 0, 0, step, 0), (0, 0, 0, -step, 0), (0, 0, 0, 0, .04), (0, 0, 0, 0, -.04)):
            c = (A + dA * step / 2, cx + dx, cy + dy, r + dr, k + dk * step / 2)
            v = cost(*c)
            if v < best[0] - 1e-6:
                best, improved = (v, *c), True
_, A, cx, cy, r, k = best
print("star: centre (%.2f, %.2f) radius %.2f shape %.3f" % (X0 + cx, Y0 + cy, r, k))
# the fitted shape says where the star is; the measured map gives its true (video-softened) edge.
# core: the regressed alpha, edge band: measured, outside: zero
core = star(S, cx, cy, r - 2.5, k) > .999
band = star(S, cx, cy, r + 2.5, k) > 0
alpha = np.where(core, A0, np.where(band, np.clip(amap, 0, A0), 0))
alpha_c = alpha.reshape(S // 2, 2, S // 2, 2).mean((1, 3)) * (AC / A0)  # colour planes: half resolution, own strength

# the thin edge band keeps a faint seam (the video's own softening differs frame to frame): soften just that band
seam = (band & ~core).astype(np.float64)
seam_c = seam.reshape(S // 2, 2, S // 2, 2).max((1, 3))

def blur(a, sigma):
    """separable Gaussian blur, edges clamped"""
    r = int(3 * sigma + 1)
    g = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma ** 2)); g /= g.sum()
    for ax in (0, 1):
        p = np.pad(a, [(r, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge")
        a = sum(w * np.take(p, range(i, i + a.shape[ax]), axis=ax) for i, w in enumerate(g))
    return a

def clean(y, u, v):
    """remove the blend from one frame's planes (float arrays, edited in place)"""
    sy, sx, cy_, cx_ = slice(Y0, Y0 + S), slice(X0, X0 + S), slice(Y0 // 2, (Y0 + S) // 2), slice(X0 // 2, (X0 + S) // 2)
    p = (y[sy, sx] - alpha * WHITE) / (1 - alpha)
    y[sy, sx] = p * (1 - seam) + blur(p, 1.3) * seam
    for c in (u, v):                                          # white is neutral: chroma was pulled toward 128
        p = (c[cy_, cx_] - alpha_c * 128) / (1 - alpha_c)
        c[cy_, cx_] = p * (1 - seam_c) + blur(p, 1.) * seam_c

def rgb(y, u, v):
    """BT.709 limited-range YUV -> RGB, for the preview"""
    u = u.repeat(2, 0).repeat(2, 1) - 128; v = v.repeat(2, 0).repeat(2, 1) - 128; y = (y - 16) * 1.164
    return np.clip(np.stack([y + 1.793 * v, y - .213 * u - .533 * v, y + 2.112 * u], -1) + .5, 0, 255).astype(np.uint8)

if os.environ.get("PREVIEW"):   # before/after of a few frames around the watermark, then stop
    pv = Image.new("RGB", (6 * 240, 480))
    for i, n in enumerate(range(0, N, N // 6)[:6]):
        y, u, v = Yp[n].astype(np.float64), Up[n].astype(np.float64), Vp[n].astype(np.float64)
        before = rgb(y, u, v)[Y0:Y0 + S, X0:X0 + S]
        clean(y, u, v)
        after = rgb(y, u, v)[Y0:Y0 + S, X0:X0 + S]
        pv.paste(Image.fromarray(before).resize((240, 240), Image.LANCZOS), (i * 240, 0))
        pv.paste(Image.fromarray(after).resize((240, 240), Image.LANCZOS), (i * 240, 240))
    pv.save(os.environ["PREVIEW"]); sys.exit()

# ---------- cleaned frames -> denoise + upscale + sharpen -> near-lossless intermediate ----------
vf = "nlmeans=s=1.4:p=5:r=9,scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int,cas=strength=0.45"
enc = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                        "-i", "-", "-i", SRC, "-map", "0:v", "-map", "1:a", "-vf", vf, "-c:v", "mjpeg", "-q:v", "1",
                        "-pix_fmt", "yuvj420p", "-c:a", "pcm_s16le", TMP], stdin=subprocess.PIPE)
for n in range(N):
    y, u, v = Yp[n].astype(np.float64), Up[n].astype(np.float64), Vp[n].astype(np.float64)
    clean(y, u, v)
    for p in (y, u, v):
        enc.stdin.write(np.clip(p + .5, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close()
if enc.wait():
    sys.exit("ffmpeg failed")

# ---------- H.264 encode ----------
subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(here, "mfenc.ps1"),
                "-In", TMP, "-Out", OUT, "-W", "1080", "-H", "1920", "-Kbps", "10000"], check=True)
os.remove(TMP)
print("wrote", OUT, round(os.path.getsize(OUT) / 2 ** 20, 2), "MB")

# poster: the video's first frame, shown until playback starts (otherwise Android's WebView draws a grey play button)
import io
bmp = subprocess.run([FF, "-v", "error", "-i", OUT, "-frames:v", "1", "-f", "image2pipe", "-c:v", "bmp", "-"], capture_output=True, check=True).stdout
Image.open(io.BytesIO(bmp)).convert("RGB").save(os.path.join(root, "www", "media", "intro-poster.webp"), "WEBP", quality=82, method=6)
