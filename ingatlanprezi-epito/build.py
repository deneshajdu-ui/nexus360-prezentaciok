#!/usr/bin/env python3
"""Ingatlanprezi lakásoldal-építő.

Használat: python3 build.py <bemeneti mappa> <kimeneti gyökér> [--video]
A bemeneti mappában: adat.json, fotok/ (jpg/png, a sorrend a fájlnév szerint),
opcionálisan alaprajz.png és makett.jpg.
Kimenet: <kimeneti gyökér>/<slug>/index.html + kep/
"""
import json, os, sys, shutil, subprocess, html
from pathlib import Path
from PIL import Image, ImageOps
import jinja2

ITT = Path(__file__).resolve().parent


def ft(n):
    return f"{int(round(n)):,}".replace(",", " ") + " Ft"


def millio(n, tized=1):
    v = n / 1_000_000
    s = f"{v:.{tized}f}".rstrip("0").rstrip(".").replace(".", ",")
    return s


def kepek(src: Path, dst: Path, nev: str):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    big = im.copy(); big.thumbnail((2000, 2000)); big.save(dst / f"{nev}.jpg", quality=84, progressive=True)
    k = im.copy(); k.thumbnail((720, 720)); k.save(dst / f"{nev}k.jpg", quality=80, progressive=True)


def main():
    be = Path(sys.argv[1]); ki_gyoker = Path(sys.argv[2]); video = "--video" in sys.argv
    a = json.load(open(be / "adat.json", encoding="utf-8"))
    slug = a["slug"]
    ki = ki_gyoker / slug; kep = ki / "kep"
    if ki.exists():
        shutil.rmtree(ki)
    kep.mkdir(parents=True)
    if a.get("allapot") == "lezart":
        (ki / "index.html").write_text('<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Az oldal már nem érhető el</title><style>body{font-family:Arial,sans-serif;max-width:560px;margin:80px auto;padding:0 20px;color:#333;line-height:1.6}a{color:#002349}</style></head><body><h1 style="font-weight:600;color:#002349">Az oldal már nem érhető el</h1><p>Ennek az ingatlannak a hirdetése lezárult.</p><p><a href="https://nexus360.hu/ingatlanprezi/">Ingatlanprezi · NEXUS360</a></p></body></html>', encoding="utf-8")
        print("lezárva:", ki)
        return

    # fotók: 01, 02, ... sorrendben; feliratok az adat.json-ból (ha van)
    fajlok = sorted([p for p in (be / "fotok").iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")])
    feliratok = a.get("foto_feliratok", [])
    fotok = []
    for i, p in enumerate(fajlok, 1):
        nev = f"{i:02d}"
        kepek(p, kep, nev)
        fotok.append({"f": nev, "c": feliratok[i - 1] if i - 1 < len(feliratok) and feliratok[i - 1] else "Fotó"})
    # előre sorolt kiemelt képek (pl. a legjobb 8 előre)
    if a.get("foto_sorrend"):
        rend = [f"{int(x):02d}" for x in a["foto_sorrend"]]
        fotok = sorted(fotok, key=lambda f: rend.index(f["f"]) if f["f"] in rend else 999)

    ap = next((be / f"alaprajz.{x}" for x in ("png", "jpg", "jpeg", "webp") if (be / f"alaprajz.{x}").exists()), None)
    alaprajz = ap is not None
    if alaprajz:
        im = Image.open(ap); im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB"); im.thumbnail((2400, 2400)); im.save(kep / "alaprajz.png")
    makett = (be / "makett.jpg").exists()
    if makett:
        im = Image.open(be / "makett.jpg").convert("RGB"); im.thumbnail((1800, 1800)); im.save(kep / "makett.jpg", quality=85)

    kiado = a.get("tipus", "Eladó").lower().startswith("kiad")
    ingatlan = a.get("ingatlan", "lakás")
    terulet = a.get("terulet")
    if kiado:
        ar_szoveg = ft(a["ar"]) + "/hó"
        ar_rovid = ar_szoveg
        ar_al = a.get("ar_al", "")
    else:
        ar_szoveg = ft(a["ar"])
        ar_rovid = f"{millio(a['ar'])} M Ft"
        ar_al = a.get("ar_al") or (f"{millio(a['ar'] / terulet * 1, 2)} millió Ft/m²" if terulet else "")

    hely = a["telepules"] + (f" {a['kerulet']}" if a.get("kerulet") else "")
    kicker = a.get("kicker") or f"{'Kiadó' if kiado else 'Eladó'} {ingatlan} · {hely}"
    rovid_lab = a.get("rovid") or (f"{terulet} m² · {hely}" if terulet else hely)

    ik = json.load(open(ITT / "ikonok.json", encoding="utf-8"))
    env = jinja2.Environment(autoescape=True, undefined=jinja2.ChainableUndefined)
    body = env.from_string(open(ITT / "_body.html", encoding="utf-8").read())
    head = env.from_string(open(ITT / "_head.html", encoding="utf-8").read())
    tail = env.from_string(open(ITT / "_tail.html", encoding="utf-8").read())

    title = a.get("title") or f"{a['cim']} · {kicker}"
    meta = a.get("meta") or (a["leiras"][0][:155] if a.get("leiras") else title)
    hero = a.get("hero") or (fotok[0]["f"] if fotok else "01")
    ctx = dict(
        a, minta=a.get("minta", False), elonezet=a.get("elonezet", False), noindex=a.get("noindex", True), allapot=a.get("allapot", "elado"), kiado=kiado, ingatlan=ingatlan,
        kicker=kicker, rovid=a.get("rovid_fejlec") or rovid_lab, rovid_lab=rovid_lab, ar_szoveg=ar_szoveg,
        ar_rovid=ar_rovid, ar_al=ar_al, fotok=fotok, alaprajz=alaprajz, makett=makett,
        video=video or (be / "video.mp4").exists(), hero=hero, title=title, meta=meta, oldal_id=a.get("oldal_id") or slug,
        savok=a.get("savok", []), kornyek=a.get("kornyek"), kiemelesek=a.get("kiemelesek", []),
        helyisegek=a.get("helyisegek", []), telefon=a.get("telefon"), tenyek=a.get("tenyek", []),
        reszletek=a.get("reszletek", []), leiras=a.get("leiras", []), leiras_cim=a.get("leiras_cim", hely),
    )
    from markupsafe import Markup
    ctx["IKONOK"] = {k: Markup(v) for k, v in ik["IKONOK"].items()}
    ctx["IKON_SHR"] = Markup(ik["IKON_SHR"])
    out = head.render(**ctx) + body.render(**ctx) + tail.render(**ctx)
    (ki / "index.html").write_text(out, encoding="utf-8")

    if (be / "video.mp4").exists():
        shutil.copy(be / "video.mp4", kep / "video.mp4")
    elif video:
        vp = str(ITT / "video.py")
        subprocess.run([sys.executable, vp, str(be / "adat.json"), str(kep), "1920", "1080", str(kep / "video.mp4")], check=True)
        subprocess.run([sys.executable, vp, str(be / "adat.json"), str(kep), "1080", "1920", str(kep / "video-allo.mp4")], check=True)
    if (kep / "video.mp4").exists():
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "2.8", "-i", str(kep / "video.mp4"), "-frames:v", "1", "-q:v", "3", str(kep / "video.jpg")], check=True)
    print("kész:", ki)


if __name__ == "__main__":
    main()
