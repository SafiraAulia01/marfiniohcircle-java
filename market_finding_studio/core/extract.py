"""Membaca paket (harga, kuota, masa berlaku) dari screenshot aplikasi.

Seluruh proses berjalan di komputer sendiri (OCR lokal). Tidak ada gambar yang dikirim ke internet.

Yang ditangani supaya tidak ada paket terlewat:
  * screenshot panjang hasil scroll dipotong-potong dulu, jadi tulisan kecil tetap terbaca;
  * harga boleh berada di atas, di tengah, atau di bawah kartu paket;
  * tampilan 1, 2, atau 3 kolom;
  * harga yang terbaca tetapi tidak punya kuota/masa berlaku dilaporkan, bukan dibuang diam-diam.
"""
from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont, ImageOps

COLS = ["pakai", "provider", "rbp", "kuota_gb", "validity_hari", "catatan", "file", "conf", "img", "kuota_lain"]
_ENGINE = None


# ------------------------------------------------------------------ mesin OCR
def _engine():
    global _ENGINE
    if _ENGINE is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
            eng = RapidOCR()
            _ENGINE = lambda a: [(b, t, s) for b, t, s in (eng(a)[0] or [])]
        except ImportError:                       # Python 3.13+
            from rapidocr import RapidOCR
            eng = RapidOCR()

            def run(a):
                r = eng(a)
                return [] if r.boxes is None else list(zip(r.boxes, r.txts, r.scores))
            _ENGINE = run
    return _ENGINE


@dataclass
class Tok:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    score: float

    @property
    def yc(self): return (self.y0 + self.y1) / 2

    @property
    def xc(self): return (self.x0 + self.x1) / 2

    @property
    def h(self): return self.y1 - self.y0


TILE, OVERLAP = 1500, 260


def run_ocr(img: Image.Image) -> list[Tok]:
    w, h = img.size
    target = min(max(w, 720), 1080 if h > w else 1700)
    sc = target / w
    im = img.resize((target, max(1, round(h * sc)))) if abs(sc - 1) > .01 else img
    H = im.height
    starts = [0] if H <= 1900 else list(range(0, max(1, H - OVERLAP), TILE - OVERLAP))
    toks: list[Tok] = []
    for s in starts:
        e = H if len(starts) == 1 else min(H, s + TILE)
        for box, txt, score in _engine()(np.array(im.crop((0, s, target, e)))):
            xs, ys = [float(p[0]) for p in box], [float(p[1]) + s for p in box]
            y0, y1 = min(ys), max(ys)
            if (s > 0 and y0 < s + 5) or (e < H and y1 > e - 5):
                continue                          # terpotong tepi potongan; terbaca utuh di potongan sebelahnya
            t = Tok(str(txt), min(xs) / sc, y0 / sc, max(xs) / sc, y1 / sc, float(score))
            for i, o in enumerate(toks):
                iw = min(t.x1, o.x1) - max(t.x0, o.x0)
                ih = min(t.y1, o.y1) - max(t.y0, o.y0)
                if iw > .5 * min(t.x1 - t.x0, o.x1 - o.x0) and ih > .5 * min(t.h, o.h):
                    if (len(t.text), t.score) > (len(o.text), o.score):
                        toks[i] = t
                    break
            else:
                toks.append(t)
    return toks


# ------------------------------------------------------------------ membaca angka
_DIG = str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "|": "1", "S": "5", "B": "8"})


def fix_ocr(t: str) -> str:
    t = re.sub(r"(?i)\bIDR\s?", "Rp", t)
    t = re.sub(r"(?<![A-Za-z])R[pPoOnD]\.?\s?(?=[\dOl]{1,3}[.,\s]?[\dO]{2})", "Rp", t)
    t = re.sub(r"Rp([\dOolIB|]{1,3}(?:[.,][\dOolISB|]{3})+)", lambda m: "Rp" + m.group(1).translate(_DIG), t)
    t = re.sub(r"(?<=\d)\s?(?:G8|6B|GB|Gb|gb|gB|CB)(?![A-Za-z])", "GB", t)
    t = re.sub(r"(?<=\d)[oO](?=\s?(?:GB|MB|[Hh]ar))", "0", t)
    t = re.sub(r"(?i)(?<=\d)\s?har[l1!|]\b", " Hari", t)
    return t


PRICE_RE = re.compile(r"Rp\.?\s?(\d{1,3}(?:[.,]\d{3})+(?!\d)|\d{4,7}|\d{1,4}(?=\s?(?:rb|ribu|k)\b))(?:\s?(rb|ribu|k)\b)?"
                      r"(?!\s?/\s?(?:GB|MB|hari|menit|sms))|\b(\d{1,3})\s?(?:rb|ribu)\b", re.I)
BARE_RE = re.compile(r"(?<![\d.,])(\d{1,3}[.,]\d00)(?![\d.,]|\s?(?:GB|MB|menit|sms|poin))", re.I)
QUOTA_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s?(GB|MB|TB)(?![A-Za-z])", re.I)
VALID_RE = re.compile(r"(\d+)\s?(hari|hr|days?|d|bulan|bln|months?|minggu|mgg|jam|hours?)\b", re.I)
UNLI_RE = re.compile(r"unlimited|\bunli\b|tanpa batas", re.I)
COUNT_RE = re.compile(r"\b(\d{1,3})\s?paket\b", re.I)
NOT_PRICE = re.compile(r"(?:hemat|cashback|saldo|pulsa|komisi|untung|poin|potongan)\s*(?:anda|kamu|saya|s/d|hingga|sebesar|utama)?\s*:?\s*$", re.I)
NOISE = {"beli", "detail", "data", "internet", "sekali", "pilih", "lihat", "buy", "bulanan", "harian", "urutkan", "paket", "hot", "promo",
         "sekarang", "selengkapnya", "kuota", "now", "hari", "rp", "gb", "masa", "aktif", "berlaku", "harga", "utama", "langganan"}


def prices_in(text: str, bare=False) -> list[int]:
    out = []
    for m in PRICE_RE.finditer(text):
        if m.group(1):
            v = int(re.sub(r"[.,]", "", m.group(1))) * (1000 if m.group(2) else 1)
        else:
            v = int(m.group(3)) * 1000
        if 1000 <= v <= 5_000_000:
            out.append((m.start(), v))
    if bare and not out:
        out = [(m.start(), int(re.sub(r"[.,]", "", m.group(1)))) for m in BARE_RE.finditer(text)]
        out = [(s, v) for s, v in out if v >= 1000]
    return [v for s, v in out if not NOT_PRICE.search(text[max(0, s - 22):s])]


def quotas_in(text: str) -> list[float]:
    out = []
    for m in QUOTA_RE.finditer(PRICE_RE.sub(" ", text)):
        v, u = float(m.group(1).replace(",", ".")), m.group(2).upper()
        out.append(round(v / 1024, 2) if u == "MB" else v * 1024 if u == "TB" else v)
    return [q for q in out if q > 0]


def validity_in(text: str) -> list[float]:
    """Dalam hari. Paket per jam memakai pecahan seperti di Excel: 3 jam = 0,125; 12 jam = 0,5."""
    out = []
    for m in VALID_RE.finditer(PRICE_RE.sub(" ", text)):
        n, u = int(m.group(1)), m.group(2).lower()
        v = n * 30 if u.startswith(("bul", "bln", "mon")) else n * 7 if u.startswith("m") else n / 24 if u.startswith(("jam", "hour")) else n
        if 0 < v <= 366:
            out.append(round(float(v), 3))
    return out


# ------------------------------------------------------------------ baris -> kartu
def _rows(toks: list[Tok], bare: bool) -> list[dict]:
    rows: list[dict] = []
    for t in sorted(toks, key=lambda t: (t.yc, t.x0)):
        for r in reversed(rows[-4:]):
            if abs(t.yc - r["yc"]) <= .5 * min(max(t.h, 1), r["h"]) + 2:
                r["toks"].append(t)
                r["yc"] = float(np.mean([x.yc for x in r["toks"]]))
                break
        else:
            rows.append({"toks": [t], "yc": t.yc, "h": max(t.h, 1)})
    for r in rows:
        r["toks"].sort(key=lambda t: t.x0)
        r["text"] = fix_ocr(" ".join(t.text for t in r["toks"]))
        r["y0"], r["y1"] = min(t.y0 for t in r["toks"]), max(t.y1 for t in r["toks"])
        r["p"], r["q"], r["v"] = prices_in(r["text"], bare), quotas_in(r["text"]), validity_in(r["text"])
        r["u"] = bool(UNLI_RE.search(r["text"]))
    return sorted(rows, key=lambda r: r["yc"])


def _anchors(rows):
    out = []
    for i, r in enumerate(rows):
        if not r["p"]:
            continue
        if out:
            a = out[-1]
            mid = rows[a[1] + 1:i]
            plain = not any(x["q"] or x["v"] for x in rows[a[0]:i + 1])
            if plain and len(mid) <= 1 and r["y0"] - rows[a[1]]["y1"] < 1.6 * max(r["h"], rows[a[1]]["h"]):
                a[1] = i                          # harga coret + harga jual pada baris berbeda
                continue
        out.append([i, i])
    return out


def _parse(toks: list[Tok], bare: bool):
    rows = _rows(toks, bare)
    anc = _anchors(rows)
    if not anc:
        return [], (0, 0.0)
    hm = float(np.median([r["h"] for r in rows]))
    gap = lambda i: rows[i]["y0"] - rows[i - 1]["y1"]
    best = None
    for mode in ("gap", "first", "last"):
        cuts, gs = [], []
        for (_, a1), (b0, _) in zip(anc, anc[1:]):
            c = b0 if mode == "first" else a1 + 1 if mode == "last" else max(range(a1 + 1, b0 + 1), key=gap)
            cuts.append(c); gs.append(gap(c) / hm)
        s = anc[0][0]
        while mode != "first" and s > 0 and gap(s) < 2.4 * hm:
            s -= 1
        e = anc[-1][1] + 1
        while mode != "last" and e < len(rows) and gap(e) < 3.2 * hm:
            e += 1
        edges, cards = [s, *cuts, e], []
        for (a0, a1), lo, hi in zip(anc, edges, edges[1:]):
            g = rows[lo:hi]
            ps = sorted({p for r in rows[a0:a1 + 1] for p in r["p"]})
            qs = list(dict.fromkeys(q for r in g for q in r["q"]))
            vs = list(dict.fromkeys(v for r in g for v in r["v"]))
            if len(vs) > 1 and 1.0 in vs and any(re.search(r"24\s?jam", r["text"], re.I) for r in g):
                vs.remove(1.0)                    # "24 jam" pada keterangan kuota berarti sepanjang hari, bukan masa berlaku
            cards.append(dict(rows=g, price=ps[0], orig=ps[-1] if len(ps) > 1 else None, q=qs, v=vs, u=any(r["u"] for r in g)))
        done = sum(bool(c["q"] or c["u"]) and len(c["v"]) == 1 for c in cards)
        sc = (done, float(np.mean(gs)) if gs else 0.0)
        if best is None or sc > best[1]:
            best = (cards, sc)
    return best


def parse_cards(toks: list[Tok], width: int):
    """Kembalikan (kartu, harga tanpa pasangan). Coba 1-3 kolom lalu pilih susunan dengan paket lengkap terbanyak."""
    text = " ".join(fix_ocr(t.text) for t in toks)
    bare = not PRICE_RE.search(text)
    best = None
    for n in (1, 2, 3):
        cards, done = [], 0
        for k in range(n):
            part = [t for t in toks if k * width / n <= min(max(t.xc, 0), width - 1) < (k + 1) * width / n]
            c, s = _parse(part, bare)
            cards += c; done += s[0]
        if best is None or done > best[1]:
            best = (cards, done)
    cards = sorted(best[0], key=lambda c: (c["rows"][0]["y0"] if c["rows"] else 0))
    good, stray = [], []
    for c in cards:
        t = [t for r in c["rows"] for t in r["toks"]]
        c["bbox"] = (min(x.x0 for x in t) - 10, min(x.y0 for x in t) - 8, max(x.x1 for x in t) + 10, max(x.y1 for x in t) + 8)
        key = [t.score for r in c["rows"] if r["p"] or r["q"] or r["v"] for t in r["toks"]]
        c["conf"] = round(float(np.mean(key)), 2) if key else 0.0
        (good if (c["q"] or c["v"] or c["u"]) else stray).append(c)
    return good, stray


def _main_quota(q: list[float]):
    """Kuota pertama; bila salah satu angka = jumlah angka lain, itu kuota total."""
    for x in q:
        if len(q) > 2 and abs(x - (sum(q) - x)) < .02:
            return x
    return q[0] if q else None


def _note(c) -> str:
    out = []
    if c["u"]:
        out.append("Unlimited")
    if len(c["v"]) > 1:
        out.append("Cek Hari: " + " / ".join(f"{v:g}" for v in c["v"]))
    for r in c["rows"]:
        t = r["text"].strip()
        words = re.findall(r"[A-Za-z]+", t)
        if r["p"] or r["q"] or r["v"] or not words or all(w.lower() in NOISE for w in words) or len("".join(words)) < 4:
            continue
        out.append(t)
    return "; ".join(dict.fromkeys(out))[:120]


def to_rows(cards, provider, fname, img_id) -> pd.DataFrame:
    rec = []
    for c in cards:
        m = _main_quota(c["q"])
        rec.append(dict(pakai=True, provider=provider, rbp=float(c["price"]), kuota_gb=m, validity_hari=c["v"][0] if c["v"] else None,
                        catatan=_note(c), file=fname, conf=c["conf"], img=img_id,
                        kuota_lain=", ".join(f"{x:g}" for x in c["q"] if x != m)))
    return pd.DataFrame(rec, columns=COLS)


def annotate(img: Image.Image, cards, stray) -> bytes:
    im = img.convert("RGB").copy()
    d = ImageDraw.Draw(im)
    size = max(14, im.width // 40)
    try:
        f = ImageFont.load_default(size=size)
    except TypeError:
        f = ImageFont.load_default()
    for c, kind in [(c, "ok" if (c["q"] or c["u"]) and c["v"] else "cek") for c in cards] + [(c, "stray") for c in stray]:
        col = {"ok": (47, 125, 79), "cek": (214, 90, 10), "stray": (180, 35, 24)}[kind]
        x0, y0, x1, y1 = c["bbox"]
        d.rectangle([max(2, x0), max(2, y0), min(im.width - 3, x1), min(im.height - 3, y1)], outline=col, width=max(3, im.width // 240))
        m = _main_quota(c["q"])
        lab = f"Rp{c['price']:,}".replace(",", ".") + (f" | {m:g} GB" if m else " | kuota ?") + (f" | {c['v'][0]:g} hari" if c["v"] else " | hari ?")
        w = d.textlength(lab, font=f)
        x = max(0, min(im.width - w - 12, x1 - w - 12)); y = max(0, y0 - 2)
        d.rectangle([x, y, x + w + 12, y + size + 8], fill=col)
        d.text((x + 6, y + 2), lab, fill="white", font=f)
    if im.width > 900:
        im.thumbnail((900, 100000))
    b = io.BytesIO(); im.save(b, "JPEG", quality=82)
    return b.getvalue()


def extract(image_bytes: bytes, provider: str, fname: str, img_id: str) -> dict:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    toks = run_ocr(img)
    cards, stray = parse_cards(toks, img.width)
    m = [int(x) for t in toks for x in COUNT_RE.findall(t.text)]
    return dict(rows=to_rows(cards, provider, fname, img_id), picture=annotate(img, cards, stray),
                stray=[c["price"] for c in stray], stated=max(m) if m else None)


# ------------------------------------------------------------------ jalur cadangan: hasil dari chat AI, ditempel manual (tanpa API key)
PASTE_PROMPT = """Baca semua screenshot paket data ini. Tulis SETIAP paket yang terlihat, jangan ada yang terlewat dan jangan ada yang ditulis dua kali.
Balas HANYA dengan JSON array, tanpa penjelasan. Format tiap paket:
{"provider": "IM3 / Tri (3) / Purple / Blue / Red / Baby Blue", "rbp": harga yang dibayar dalam rupiah (setelah diskon), "kuota_gb": kuota utama dalam GB, "validity_hari": masa berlaku dalam hari (jam dibagi 24), "catatan": "bonus singkat"}
Purple = AXIS, Blue = XL, Red = Telkomsel, Baby Blue = by.U. Kalau ada angka yang tidak terlihat jelas, isi null, jangan menebak."""


def parse_paste(text: str, providers: list[str]) -> pd.DataFrame:
    s, e = text.find("["), text.rfind("]")
    if s < 0 or e < s:
        raise ValueError("Tidak Ada JSON Array Di Teks Ini. Salin Seluruh Jawaban, Dari Tanda [ Sampai ].")
    alias = {"tri": "Tri (3)", "3": "Tri (3)", "axis": "Purple", "xl": "Blue", "telkomsel": "Red", "by.u": "Baby Blue", "byu": "Baby Blue", "indosat": "IM3"}
    low = {p.lower(): p for p in providers}
    rec = []
    for it in json.loads(text[s:e + 1]):
        num = lambda k: float(it[k]) if isinstance(it.get(k), (int, float)) else None
        p = str(it.get("provider") or "").strip().lower()
        p = low.get(p) or alias.get(p)
        if num("rbp"):
            rec.append(dict(pakai=True, provider=p, rbp=num("rbp"), kuota_gb=num("kuota_gb"), validity_hari=num("validity_hari"),
                            catatan=str(it.get("catatan") or ""), file="Tempelan AI", conf=None, img="", kuota_lain=""))
    return pd.DataFrame(rec, columns=COLS)
