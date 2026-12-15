import tkinter as tk

FILE = "ekspresi.txt"
WARNA = {
    "neutral": "#ffd9b3",
    "joy": "#ffe066",
    "smirk": "#ffcc99",
    "sad": "#b3d9ff",
    "angry": "#ff9999",
    "surprised": "#ffe0f0",
}

root = tk.Tk()
root.title("Mao")
root.attributes("-topmost", True)
c = tk.Canvas(root, width=300, height=300, bg="#202030", highlightthickness=0)
c.pack()


def mata(x, y, r=14):
    c.create_oval(x - r, y - r, x + r, y + r, fill="black")


from PIL import Image, ImageTk
import os

FOTO = {}


def ambil_foto(e):
    f = os.path.join("gambar", e + ".png")
    if not os.path.exists(f):
        f = os.path.join("gambar", "neutral.png")
    if not os.path.exists(f):
        return None
    if f not in FOTO:
        im = Image.open(f).convert("RGBA")
        im.thumbnail((300, 300))
        FOTO[f] = ImageTk.PhotoImage(im)
    return FOTO[f]


def gambar(e):
    c.delete("all")
    foto = ambil_foto(e)
    if foto:
        c.create_image(150, 150, image=foto)
        return
    c.create_oval(40, 40, 260, 260, fill=WARNA.get(e, WARNA["neutral"]), outline="")
    if e == "joy":
        c.create_arc(85, 110, 135, 150, start=0, extent=180, style="arc", width=5)
        c.create_arc(165, 110, 215, 150, start=0, extent=180, style="arc", width=5)
        c.create_arc(95, 150, 205, 230, start=180, extent=180, style="arc", width=5)
    elif e == "smirk":
        mata(110, 125)
        c.create_line(165, 125, 205, 125, width=5)
        c.create_line(110, 200, 170, 200, 195, 180, width=5, smooth=True)
    elif e == "sad":
        mata(110, 130)
        mata(190, 130)
        c.create_line(90, 118, 125, 105, width=4)
        c.create_line(210, 118, 175, 105, width=4)
        c.create_arc(105, 190, 195, 250, start=0, extent=180, style="arc", width=5)
    elif e == "angry":
        mata(110, 135)
        mata(190, 135)
        c.create_line(85, 105, 130, 125, width=6)
        c.create_line(215, 105, 170, 125, width=6)
        c.create_line(110, 205, 190, 205, width=5)
    elif e == "surprised":
        mata(110, 125, 18)
        mata(190, 125, 18)
        c.create_oval(135, 185, 165, 235, fill="black")
    else:
        mata(110, 130)
        mata(190, 130)
        c.create_line(115, 200, 185, 200, width=5)


terakhir = None


def cek():
    global terakhir
    try:
        e = open(FILE).read().strip()
    except Exception:
        e = "neutral"
    if e != terakhir:
        gambar(e)
        terakhir = e
    root.after(150, cek)


cek()
root.mainloop()
