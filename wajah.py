import os
import tkinter as tk
from PIL import Image, ImageTk

root = tk.Tk()
root.title("Mao")
root.attributes("-topmost", True)
c = tk.Canvas(root, width=300, height=300, bg="#202030", highlightthickness=0)
c.pack()

FOTO = {}


def muat(nama):
    f = os.path.join("gambar", nama + ".png")
    if not os.path.exists(f):
        return None
    if f not in FOTO:
        im = Image.open(f).convert("RGBA")
        im.thumbnail((300, 300))
        FOTO[f] = ImageTk.PhotoImage(im)
    return FOTO[f]


def baca(nama, default):
    try:
        return open(nama).read().strip() or default
    except Exception:
        return default


terakhir = "belum"
giliran = False


def tampil(foto):
    global terakhir
    if foto is terakhir:
        return
    c.delete("all")
    if foto:
        c.create_image(150, 150, image=foto)
    else:
        c.create_oval(40, 40, 260, 260, fill="#ffd9b3")
    terakhir = foto


def cek():
    global giliran
    e = baca("ekspresi.txt", "neutral")
    bicara = baca("bicara.txt", "0") == "1"
    foto = muat(e) or muat("neutral")
    if bicara:
        giliran = not giliran
        if giliran:
            foto = muat(e + "_buka") or muat("bicara") or foto
    tampil(foto)
    root.after(160, cek)


cek()
root.mainloop()
