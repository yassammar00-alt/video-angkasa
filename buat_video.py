"""
buat_video.py - gabung suara (1_hook.mp3 ... 4_fakta3.mp3) + sari kata (.srt)
dengan animasi angkasa lepas, hasilkan video.mp4 menegak 9:16.

Pasang dulu (sekali sahaja):
    py -m pip install pillow numpy imageio-ffmpeg
Jalankan:
    py buat_video.py
"""
import math
import os
import random
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

# ---------------- Tetapan (boleh ubah) ----------------
W, H, FPS = 720, 1280, 30          # tukar ke 1080, 1920 kalau nak lebih tajam (lebih lambat)
GAP = 0.5                          # jeda (saat) selepas setiap babak
NAMA = ["1_hook", "2_fakta1", "3_fakta2", "4_fakta3"]
JUDUL = [
    ("PLANET HUJAN KACA?!", ""),
    ("HD 189733 b", "ANGIN 7x KELAJUAN BUNYI"),
    ("MENANGIS DI ANGKASA", "AIR MATA TAK JATUH"),
    ("JATUH DALAM LOHONG HITAM", "DITARIK MEMANJANG"),
]
ORANYE = (255, 176, 32)


# ---------------- Alat bantu ----------------
def cari_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        p = shutil.which("ffmpeg")
        if p:
            return p
        sys.exit("ffmpeg tak dijumpai. Jalankan: py -m pip install imageio-ffmpeg")


FFMPEG = cari_ffmpeg()


def tempoh(fail):
    r = subprocess.run([FFMPEG, "-i", fail], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", r.stderr)
    if not m:
        sys.exit(f"Tak dapat baca tempoh audio: {fail}")
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])


def baca_srt(fail):
    if not os.path.exists(fail):
        return []
    txt = open(fail, encoding="utf-8-sig").read()
    cues = []
    for blok in re.split(r"\n\s*\n", txt.strip()):
        baris = blok.strip().splitlines()
        for i, b in enumerate(baris):
            m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", b)
            if m:
                g = [int(x) for x in m.groups()]
                s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                cues.append([s, e, " ".join(baris[i + 1:]).strip()])
                break
    for i in range(len(cues) - 1):          # elak kapsyen berkelip antara cue
        cues[i][1] = max(cues[i][1], cues[i + 1][0])
    return cues


def font(saiz):
    for n in ("arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(n, saiz)
        except OSError:
            pass
    return ImageFont.load_default(saiz)


S = W / 720
F_BESAR, F_KECIL, F_SARI = font(int(58 * S)), font(int(34 * S)), font(int(48 * S))


def bungkus(d, teks, f, maxw):
    baris, cur = [], ""
    for k in teks.split():
        t = (cur + " " + k).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            if cur:
                baris.append(cur)
            cur = k
    if cur:
        baris.append(cur)
    return baris


def tulis(d, teks, f, y, fill="white", bawah=False):
    baris = bungkus(d, teks, f, W - 90 * S)
    lh = int(f.size * 1.2)
    if bawah:
        y -= lh * len(baris)
    for i, b in enumerate(baris):
        d.text((W / 2, y + i * lh), b, font=f, fill=fill, anchor="mt",
               stroke_width=max(3, int(4 * S)), stroke_fill="black")
    return y + lh * len(baris)


# ---------------- Grafik asas ----------------
random.seed(7)
BINTANG = [(random.random() * W, random.random() * H, random.random() * 6.28,
            random.choice((1, 1, 2, 2, 3))) for _ in range(120)]
HUJAN = [(random.random() * (W + 400), random.random() * H, 0.7 + 0.6 * random.random())
         for _ in range(55)]

_g = np.linspace(0, 1, H)[:, None, None]
_bg = (np.array([4, 3, 16]) * (1 - _g) + np.array([16, 11, 44]) * _g) * np.ones((1, W, 1))
LATAR = Image.fromarray(_bg.astype(np.uint8), "RGB")

_cache = {}


def sfera(warna, r=240, cahaya=(-0.5, -0.6)):
    k = (warna, r)
    if k in _cache:
        return _cache[k]
    n = 2 * r + 4
    ys, xs = np.mgrid[0:n, 0:n]
    x, y = (xs - n / 2) / r, (ys - n / 2) / r
    d2 = x * x + y * y
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    lx, ly, lz = cahaya[0], cahaya[1], 0.6
    ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    dot = np.clip((x * lx + y * ly + z * lz) / ln, 0, 1)
    shade = 0.18 + 0.82 * dot
    rgb = np.stack([warna[i] * shade for i in range(3)], -1)
    a = np.clip((1 - np.sqrt(d2)) * r, 0, 1) * 255
    img = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")
    _cache[k] = img
    return img


def tempel_sfera(img, warna, cx, cy, r):
    r = max(2, int(r))
    s = sfera(warna).resize((2 * r, 2 * r), Image.BILINEAR)
    img.paste(s, (int(cx - r), int(cy - r)), s)


def bintang(d, t):
    for x, y, p, r in BINTANG:
        c = max(70, min(255, int(150 + 105 * math.sin(t * 2 + p))))
        r = r * S
        d.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=(c, c, c))


def hujan(d, t, laju=900, panjang=36):
    for x0, y0, v in HUJAN:
        jarak = y0 + laju * v * t
        ph = jarak % (H + 120)
        y = ph - 60
        x = x0 - 0.4 * ph
        d.line([(x, y), (x - 0.4 * panjang * S, y + panjang * S)],
               fill=(205, 238, 255), width=max(2, int(3 * S)))


def angkasawan(tangis=0.0):
    L = Image.new("RGBA", (320, 440), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    kaki, badan = (222, 226, 234), (240, 242, 248)
    d.rounded_rectangle([105, 300, 155, 420], 18, fill=kaki)
    d.rounded_rectangle([165, 300, 215, 420], 18, fill=kaki)
    d.rounded_rectangle([40, 190, 110, 235], 22, fill=badan)
    d.rounded_rectangle([210, 190, 280, 235], 22, fill=badan)
    d.rounded_rectangle([95, 170, 225, 320], 34, fill=badan)
    d.rectangle([125, 215, 195, 260], fill=(110, 145, 205))
    d.ellipse([85, 40, 235, 190], fill=(250, 251, 253))
    d.ellipse([105, 70, 215, 165], fill=(35, 48, 90))
    d.ellipse([120, 95, 200, 150], fill=(241, 201, 165))
    d.ellipse([138, 112, 148, 124], fill=(30, 30, 40))
    d.ellipse([172, 112, 182, 124], fill=(30, 30, 40))
    d.arc([145, 128, 175, 148], 200, 340, fill=(120, 50, 50), width=3)
    if tangis > 0:
        r = 6 + 26 * tangis
        cx, cy = 184, 128
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(150, 225, 255, 190),
                  outline=(255, 255, 255, 255), width=3)
    return L


def tampal(img, lapisan, cx, cy, skala=1.0, sx=1.0, sy=1.0, sudut=0.0):
    w, h = int(320 * skala * sx), int(440 * skala * sy)
    if w < 2 or h < 2:
        return
    l = lapisan.resize((w, h), Image.BILINEAR)
    if sudut:
        l = l.rotate(sudut, expand=True, resample=Image.BILINEAR)
    img.paste(l, (int(cx - l.width / 2), int(cy - l.height / 2)), l)


# ---------------- Babak ----------------
def babak0(img, d, t, dur):
    p = min(1.0, t / 1.3)
    e = 1 - (1 - p) ** 3
    tempel_sfera(img, (47, 127, 224), W / 2, H * 0.5, (70 + 170 * e) * S)
    hujan(d, t)


def babak1(img, d, t, dur):
    for k, a in ((120, 22), (95, 40)):
        d.ellipse([590 * S - k * S, 400 * S - k * S, 590 * S + k * S, 400 * S + k * S],
                  fill=(a + 20, a // 2 + 10, 8))
    tempel_sfera(img, (255, 150, 60), 590 * S, 400 * S, 62 * S)
    tempel_sfera(img, (58, 111, 232), 260 * S, 700 * S, 210 * S)
    hujan(d, t, laju=1500)
    for i in range(9):
        y = (880 + i * 38) * S
        x = ((t * 1400 * (1 + i * 0.1) + i * 97) % (W + 400)) - 200
        d.line([(x, y), (x + 140 * S, y)], fill=(120, 170, 255), width=max(2, int(3 * S)))


def babak2(img, d, t, dur):
    tempel_sfera(img, (28, 91, 181), W / 2, H + 260 * S, 520 * S)
    tangis = min(1.0, t / (dur * 0.85))
    bob = 18 * S * math.sin(t * 2)
    tampal(img, angkasawan(tangis), W / 2, 560 * S + bob, 1.3 * S, sudut=8 * math.sin(t * 1.2))


def babak3(img, d, t, dur):
    cx, cy = W / 2, 820 * S
    p = min(1.0, t / (dur * 0.9))
    pp = p ** 1.6
    for k in range(7):
        rx, ry = (105 + k * 22) * S, (28 + k * 7) * S
        c = (255 - k * 14, 150 - k * 12, 40)
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=c, width=max(3, int(5 * S)))
    for i in range(70):
        rx = (105 + (i % 7) * 22) * S
        ry = (28 + (i % 7) * 7) * S
        a = i * 0.9 + t * (3.2 - (i % 7) * 0.3)
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        d.ellipse([x - 3 * S, y - 3 * S, x + 3 * S, y + 3 * S], fill=(255, 225, 150))
    skala = 0.85 * (1 - 0.55 * p) * S
    ay = 260 * S + (cy - 260 * S) * pp
    tampal(img, angkasawan(), cx, ay, skala, sx=1 - 0.72 * pp, sy=1 + 2.0 * pp)
    d.ellipse([cx - 62 * S, cy - 62 * S, cx + 62 * S, cy + 62 * S], fill=(0, 0, 0),
              outline=ORANYE, width=max(2, int(3 * S)))


BABAK = [babak0, babak1, babak2, babak3]


def bingkai(si, t, dur, cues, kemajuan):
    img = LATAR.copy()
    d = ImageDraw.Draw(img)
    bintang(d, t)
    BABAK[si](img, d, t, dur)
    if si == 1:                                           # goncang skrin: angin kuat
        img = ImageChops.offset(img, int(4 * S * math.sin(t * 45)), int(3 * S * math.cos(t * 38)))
    d = ImageDraw.Draw(img)
    tajuk, kecil = JUDUL[si]
    y = tulis(d, tajuk, F_BESAR, 110 * S)
    if kecil:
        tulis(d, kecil, F_KECIL, y + 6 * S, fill=ORANYE)
    for s, e, teks in cues:
        if s <= t < e + 0.05:
            tulis(d, teks, F_SARI, H - 230 * S, bawah=True)
            break
    d.rectangle([0, H - 10 * S, W * kemajuan, H], fill=ORANYE)
    if t < 0.2:                                           # kilat putih masa tukar babak
        img = Image.blend(img, Image.new("RGB", (W, H), "white"), 0.5 * (1 - t / 0.2))
    return img


def main():
    for n in NAMA:
        if not os.path.exists(n + ".mp3"):
            sys.exit(f"Fail {n}.mp3 tak jumpa. Jalankan 'py buat_suara.py' dulu, "
                     "dan pastikan skrip ini berada dalam folder yang sama.")
    durs = [tempoh(n + ".mp3") + GAP for n in NAMA]
    cues = [baca_srt(n + ".srt") for n in NAMA]
    jumlah = sum(durs)
    print(f"Jumlah tempoh video: {jumlah:.1f} saat")

    filt = ";".join(f"[{i + 1}:a]apad=whole_dur={d:.3f}[a{i}]" for i, d in enumerate(durs))
    filt += ";" + "".join(f"[a{i}]" for i in range(len(NAMA))) + f"concat=n={len(NAMA)}:v=0:a=1[a]"
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    for n in NAMA:
        cmd += ["-i", n + ".mp3"]
    cmd += ["-filter_complex", filt, "-map", "0:v", "-map", "[a]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "video.mp4"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    mula = 0.0
    bil = 0
    total = int(round(jumlah * FPS))
    try:
        for si, dur in enumerate(durs):
            for f in range(int(round(dur * FPS))):
                t = f / FPS
                img = bingkai(si, t, dur, cues[si], min(1.0, (mula + t) / jumlah))
                proc.stdin.write(img.tobytes())
                bil += 1
                if bil % 60 == 0:
                    print(f"  {bil}/{total} bingkai ({bil * 100 // total}%)")
            mula += dur
        proc.stdin.close()
    except BrokenPipeError:
        pass
    proc.wait()
    if proc.returncode != 0:
        sys.exit("ffmpeg gagal. Salin mesej ralat di atas dan hantar kepada saya.")
    print("\nSiap! Buka fail video.mp4 dalam folder ini.")


if __name__ == "__main__":
    main()
