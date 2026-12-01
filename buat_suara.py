import subprocess
import sys

# Pilih suara: ms-MY-YasminNeural (perempuan) atau ms-MY-OsmanNeural (lelaki)
SUARA = "ms-MY-YasminNeural"
# Kelajuan: +10% sampai +15% bagi rentak video pendek. Tukar ke +0% kalau terlalu laju.
KELAJUAN = "+12%"

BABAK = [
    ("1_hook",
     "Korang tahu tak, ada planet kat luar sana yang nampak cantik macam Bumi... tapi hujan dia ialah kaca!"),
    ("2_fakta1",
     "Fakta pertama: Planet HD 189733 b. Nampak biru, tapi sebenarnya neraka! "
     "Saintis percaya anginnya bertiup 7 kali ganda kelajuan bunyi, "
     "dan hujannya ialah serpihan kaca yang jatuh menyerong!"),
    ("3_fakta2",
     "Fakta kedua: Menangis kat angkasa lepas? Memang azab. "
     "Air mata tak jatuh, tapi melekat jadi gelembung kat mata korang!"),
    ("4_fakta3",
     "Dan yang paling gila... kalau jatuh dalam lohong hitam, "
     "badan korang ditarik memanjang macam mi udang! "
     "Nak lagi fakta pelik? Follow sekarang!"),
]

for nama, teks in BABAK:
    print(f"Menjana {nama} ...")
    hasil = subprocess.run([
        sys.executable, "-m", "edge_tts",
        "--voice", SUARA,
        f"--rate={KELAJUAN}",
        "--text", teks,
        "--write-media", f"{nama}.mp3",
        "--write-subtitles", f"{nama}.srt",
    ])
    if hasil.returncode != 0:
        print(f"  Gagal untuk {nama}. Semak internet dan cuba lagi.")
        sys.exit(1)

print()
print("Siap! Fail yang dijana (dalam folder ini):")
for nama, _ in BABAK:
    print(f"  {nama}.mp3  dan  {nama}.srt")
