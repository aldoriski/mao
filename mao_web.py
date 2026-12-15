import ast
import asyncio
import base64
import http.server
import json
import os
import re
import tempfile
import threading
import webbrowser

import edge_tts
from dotenv import load_dotenv
from faster_whisper import WhisperModel
from google import genai
from google.genai import types

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
ROOT = os.path.join(BASE, "web3d")
PORT = 8765
SUARA = "id-ID-GadisNeural"
SUARA_PITCH = "+35Hz"
SUARA_RATE = "+8%"
MODEL = "gemini-3.5-flash-lite"
FILE_RIWAYAT = "riwayat.json"
PERSONA_CADANGAN = (
    "Kamu Mao, teman ngobrol yang asik, hangat, dan kadang suka usil. "
    "Pakai bahasa Indonesia sehari-hari. Jawab pendek, 1-3 kalimat. "
    "Jangan pakai emoji atau format markdown. "
    "Awali setiap balasan dengan satu tag ekspresi: [neutral], [joy], [smirk], [sad], [angry], atau [surprised]."
)


def ambil_persona():
    try:
        pohon = ast.parse(open("mao.py", encoding="utf-8").read())
        for n in pohon.body:
            if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "PERSONA" for t in n.targets):
                return ast.literal_eval(n.value)
    except Exception:
        pass
    return PERSONA_CADANGAN


load_dotenv()
POSE_TAMBAHAN = (
    " Setelah tag ekspresi, kalau cocok, boleh tambah satu tag gerakan "
    "[pose:lambai], [pose:berpikir], atau [pose:senang]. Kalau tidak cocok, jangan tambah tag gerakan."
)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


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
    model=MODEL,
    config=types.GenerateContentConfig(system_instruction=ambil_persona() + POSE_TAMBAHAN),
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


print("Memuat telinga Mao (pertama kali agak lama)...")
telinga = WhisperModel("small", device="cpu", compute_type="int8")
kunci_chat = threading.Lock()
kunci_telinga = threading.Lock()


def bersihkan(teks):
    teks = re.sub(r"\[[^\]]*\]", "", teks)
    teks = teks.replace("*", "")
    return teks.strip()


def balas(teks):
    with kunci_chat:
        r = chat.send_message(teks)
        try:
            mentah = r.text or ""
        except Exception:
            mentah = ""
        simpan_riwayat()
    m = re.search(r"\[(\w+)\]", mentah)
    emosi = m.group(1).lower() if m else "neutral"
    pm = re.search(r"\[pose:(\w+)\]", mentah)
    bersih = bersihkan(mentah)
    audio = ""
    if bersih:
        try:
            f = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            f.close()
            asyncio.run(edge_tts.Communicate(bersih, SUARA, pitch=SUARA_PITCH, rate=SUARA_RATE).save(f.name))
            audio = base64.b64encode(open(f.name, "rb").read()).decode()
            os.remove(f.name)
        except Exception as e:
            print("(suara gagal:", e, ")")
    return {"text": bersih, "emosi": emosi, "audio": audio, "pose": pm.group(1).lower() if pm else ""}


def dengar(data):
    f = tempfile.NamedTemporaryFile(delete=False, suffix=".webm")
    f.write(data)
    f.close()
    try:
        with kunci_telinga:
            seg, _ = telinga.transcribe(f.name, language="id", vad_filter=True)
            return " ".join(s.text.strip() for s in seg).strip()
    finally:
        try:
            os.remove(f.name)
        except Exception:
            pass


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def kirim(self, obj, kode=200):
        b = json.dumps(obj).encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def aman(self):
        host = self.headers.get("Host", "")
        asal = self.headers.get("Origin", "")
        return host in ("localhost:8765", "127.0.0.1:8765") and asal in (
            "", "http://localhost:8765", "http://127.0.0.1:8765")

    def do_POST(self):
        if not self.aman():
            self.kirim({"error": "ditolak"}, 403)
            return
        n = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(n)
        try:
            if self.path == "/chat":
                teks = json.loads(data.decode("utf-8")).get("text", "").strip()
                self.kirim(balas(teks))
            elif self.path == "/listen":
                self.kirim({"text": dengar(data)})
            else:
                self.kirim({"error": "tidak dikenal"}, 404)
        except Exception as e:
            print("(error:", e, ")")
            self.kirim({"error": str(e)}, 500)

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H)
print(f"Mao siap di http://localhost:{PORT}/mao.html (tutup jendela ini atau Ctrl+C untuk berhenti)")
threading.Timer(1.0, lambda: webbrowser.open(f"http://localhost:{PORT}/mao.html")).start()
try:
    srv.serve_forever()
except KeyboardInterrupt:
    pass
