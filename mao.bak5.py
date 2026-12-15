import os
import json
import re
import asyncio
import subprocess
import numpy as np
import sounddevice as sd
import edge_tts
from faster_whisper import WhisperModel
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

SUARA = "id-ID-GadisNeural"
FILE_SUARA = "suara.mp3"
SR = 16000

PERSONA = (
    "Kamu Mao, teman ngobrol yang asik, hangat, dan kadang suka usil. "
    "Pakai bahasa Indonesia sehari-hari. Jawab pendek, 1-3 kalimat. "
    "Jangan pakai emoji atau format markdown. "
    "Awali setiap balasan dengan satu tag ekspresi: [neutral], [joy], [smirk], [sad], [angry], atau [surprised]."
)

FILE_RIWAYAT = "riwayat.json"


def muat_riwayat():
    try:
        with open(FILE_RIWAYAT, encoding="utf-8") as f:
            data = json.load(f)
        return [types.Content(role=d["role"], parts=[types.Part(text=d["text"])]) for d in data]
    except Exception:
        return []


riwayat = muat_riwayat()
print(f"(Mao ingat {len(riwayat)} pesan lama)")
chat = client.chats.create(
    model="gemini-3.5-flash-lite",
    config=types.GenerateContentConfig(system_instruction=PERSONA),
    history=riwayat,
)


def simpan_riwayat():
    data = []
    for c in chat.get_history():
        teks = "".join(p.text for p in (c.parts or []) if p.text and not p.thought)
        if teks:
            data.append({"role": c.role, "text": teks})
    data = data[-40:]
    if data and data[0]["role"] != "user":
        data = data[1:]
    with open(FILE_RIWAYAT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

import atexit
import sys

open("ekspresi.txt", "w").write("neutral")
open("bicara.txt", "w").write("0")
wajah = subprocess.Popen([sys.executable, "server3d.py"])
import time
import webbrowser
time.sleep(2)
webbrowser.open("http://localhost:8765")
atexit.register(wajah.terminate)


def atur_ekspresi(teks):
    m = re.search(r"\[(\w+)\]", teks)
    e = m.group(1).lower() if m else "neutral"
    try:
        open("ekspresi.txt", "w").write(e)
    except Exception:
        pass


print("Memuat telinga Mao (pertama kali agak lama)...")
telinga = WhisperModel("small", device="cpu", compute_type="int8")


def bersihkan(teks):
    teks = re.sub(r"\[[^\]]*\]", "", teks)
    teks = teks.replace("*", "")
    return teks.strip()


def ucapkan(teks):
    teks = bersihkan(teks)
    if not teks:
        return
    asyncio.run(edge_tts.Communicate(teks, SUARA).save(FILE_SUARA))
    try:
        open("bicara.txt", "w").write("1")
        subprocess.run(
            ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", FILE_SUARA]
        )
    finally:
        open("bicara.txt", "w").write("0")


def dengarkan():
    bingkai = []

    def isi(indata, jumlah, waktu, status):
        bingkai.append(indata.copy())

    with sd.InputStream(samplerate=SR, channels=1, dtype="float32", callback=isi):
        input("Merekam... bicara sekarang, tekan Enter kalau selesai.")
    if not bingkai:
        return ""
    audio = np.concatenate(bingkai).flatten()
    potongan, _ = telinga.transcribe(audio, language="id", vad_filter=True)
    return " ".join(p.text.strip() for p in potongan).strip()


print("Ngobrol sama Mao.")
print("Ketik pesan lalu Enter, atau tekan Enter kosong untuk bicara. Ketik 'keluar' untuk berhenti.")
while True:
    teks = input("Kamu: ")
    if teks.strip().lower() == "keluar":
        break
    if teks.strip() == "":
        teks = dengarkan()
        if not teks:
            print("(tidak terdengar apa-apa, coba lagi)")
            continue
        print("Kamu bilang:", teks)
    balasan = chat.send_message(teks)
    print("Mao:", balasan.text)
    atur_ekspresi(balasan.text)
    simpan_riwayat()
    try:
        ucapkan(balasan.text)
    except Exception as e:
        print("(suara gagal:", e, ")")
