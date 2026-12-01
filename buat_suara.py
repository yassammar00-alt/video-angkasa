"""
buat_suara.py - jana suara (mp3) dan sari kata (srt) untuk setiap babak.

Setiap ayat ada dua versi:
  (teks untuk DISEBUT, teks untuk DIPAPAR sebagai kapsyen)
Teks sebutan ditulis ikut bunyi (nombor jadi perkataan, huruf dieja, bahasa baku)
supaya suara tak pelat. Kapsyen kekal cantik (HD 189733 b, 7 kali ganda).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

# Cuba juga ms-MY-OsmanNeural (lelaki) dan bandingkan mana lebih jelas.
SUARA = "ms-MY-YasminNeural"
# +0% = biasa. Naikkan sikit (+5%) bagi rentak video pendek. Kalau berkelirut, guna -5%.
KELAJUAN = "+5%"

# (sebutan, kapsyen)
BABAK = {
    "1_hook": [
        ("Tahukah anda, ada planet di luar sana yang nampak cantik seperti Bumi.",
         "Tahukah anda, ada planet di luar sana yang nampak cantik seperti Bumi."),
        ("Tetapi hujannya ialah kaca!",
         "Tetapi hujannya ialah kaca!"),
    ],
    "2_fakta1": [
        ("Fakta pertama. Planet H D, satu lapan sembilan tujuh tiga tiga, bi.",
         "Fakta pertama: Planet HD 189733 b"),
        ("Nampak biru, tetapi sebenarnya neraka!",
         "Nampak biru, tetapi sebenarnya neraka!"),
        ("Saintis percaya anginnya bertiup tujuh kali ganda kelajuan bunyi,",
         "Saintis percaya anginnya bertiup 7 kali ganda kelajuan bunyi,"),
        ("dan hujannya ialah serpihan kaca yang jatuh menyerong!",
         "dan hujannya ialah serpihan kaca yang jatuh menyerong!"),
    ],
    "3_fakta2": [
        ("Fakta kedua. Menangis di angkasa lepas? Memang menyeksakan.",
         "Fakta kedua: Menangis di angkasa lepas? Memang menyeksakan."),
        ("Air mata tidak jatuh, tetapi melekat menjadi gelembung pada mata anda!",
         "Air mata tidak jatuh, tetapi melekat menjadi gelembung pada mata anda!"),
    ],
    "4_fakta3": [
        ("Dan yang paling gila. Jika jatuh ke dalam lohong hitam,",
         "Dan yang paling gila... jika jatuh ke dalam lohong hitam,"),
        ("badan anda ditarik memanjang seperti mi udang!",
         "badan anda ditarik memanjang seperti mi udang!"),
        ("Mahu tahu lebih banyak fakta pelik? Ikuti kami sekarang!",
         "Mahu tahu lebih banyak fakta pelik? Ikuti kami sekarang!"),
    ],
}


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


def masa_srt(s):
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    d, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{d:02d},{ms:03d}"


def jana_ayat(teks, fail):
    """Jana satu ayat. (Fungsi ini dipisahkan supaya senang diuji.)"""
    r = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", SUARA,
                        f"--rate={KELAJUAN}", "--text", teks, "--write-media", fail])
    return r.returncode == 0


def main():
    kerja = tempfile.mkdtemp(prefix="ayat_")
    for nama, ayat in BABAK.items():
        print(f"Menjana {nama} ...")
        klip, cues, t = [], [], 0.0
        for i, (sebut, papar) in enumerate(ayat):
            f = os.path.abspath(os.path.join(kerja, f"{nama}_{i}.mp3"))
            if not jana_ayat(sebut, f):
                sys.exit(f"Gagal menjana suara untuk {nama}. Semak internet dan cuba lagi.")
            d = tempoh(f)
            cues.append((t, t + d, papar))
            t += d
            klip.append(f)

        senarai = os.path.join(kerja, nama + ".txt")
        with open(senarai, "w", encoding="utf-8") as fh:
            for f in klip:
                fh.write("file '" + f.replace("\\", "/").replace("'", r"'\''") + "'\n")
        r = subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                            "-i", senarai, "-c:a", "libmp3lame", "-q:a", "2", nama + ".mp3"])
        if r.returncode != 0:
            sys.exit(f"Gagal menyambung audio untuk {nama}.")

        with open(nama + ".srt", "w", encoding="utf-8") as fh:
            for n, (s, e, teks) in enumerate(cues, 1):
                fh.write(f"{n}\n{masa_srt(s)} --> {masa_srt(e)}\n{teks}\n\n")

    shutil.rmtree(kerja, ignore_errors=True)
    print("\nSiap! Fail yang dijana (dalam folder ini):")
    for nama in BABAK:
        print(f"  {nama}.mp3  dan  {nama}.srt")


if __name__ == "__main__":
    main()
