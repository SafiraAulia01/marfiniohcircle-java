"""Ekspor Excel dengan susunan yang sama seperti file acuan, dan pembaca Excel minggu lalu."""
from __future__ import annotations

import io
import re

import openpyxl
import pandas as pd
import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell as cell

from . import table as T
from .extract import COLS

HDR = ["RBP (Rp)", "Kuota (GB)", "Validity (Hari)", "Rp/GB"]


def export(data: dict[str, pd.DataFrame], period: str) -> bytes:
    """data: {kunci kategori: hasil T.build}. Tiga sheet utama selalu ada, lalu Ringkasan dan Data Lengkap."""
    buf = io.BytesIO()
    wb = xlsxwriter.Workbook(buf, {"in_memory": True, "nan_inf_to_errors": False})
    cache: dict = {}

    def F(**k):
        key = tuple(sorted(k.items()))
        if key not in cache:
            cache[key] = wb.add_format({"font_name": "Times New Roman", "font_size": 11, "valign": "vcenter", **k})
        return cache[key]

    line = dict(border=1, border_color="#BFBFBF")
    for key, cfg in T.CATS.items():
        d, provs = data.get(key), cfg["prov"]
        if d is None:
            d = T.build(T.dedupe(pd.DataFrame(columns=COLS))[0])
        ws = wb.add_worksheet(cfg["sheet"])
        ws.hide_gridlines(2)
        ws.write(0, 0, f"{cfg['title']} ({period})", F(bold=True, font_size=14, font_color="#1F2328"))
        ws.write(1, 0, f"RBP = Harga Paket (Rp) | Kuota Dalam GB | Validity = Masa Aktif (Hari) | Rp/GB = RBP / Kuota | {cfg['sub']}", F(italic=True, font_size=9, font_color="#666666"))
        ws.write(2, 0, "Warna Dibandingkan Per Band, Semua Provider:", F(italic=True, font_size=9, font_color="#666666"))
        ws.merge_range(2, 5, 2, 7, "Termurah 1 (Rp/GB)", F(bg_color="#" + T.GREEN, align="center", font_size=9, **line))
        ws.merge_range(2, 8, 2, 10, "Termurah 2 (Rp/GB)", F(bg_color="#" + T.PINK, align="center", font_size=9, **line))
        ws.merge_range(3, 0, 4, 0, "Validity / Price Band", F(bold=True, align="center", text_wrap=True, **line))
        for i, p in enumerate(provs):
            bg, fg, _ = T.PROV[p]
            f = F(bold=True, align="center", text_wrap=True, bg_color="#" + bg, font_color="#" + fg, **line)
            ws.merge_range(3, 1 + 4 * i, 3, 4 + 4 * i, p, f)
            for j, h in enumerate(HDR):
                ws.write(4, 1 + 4 * i + j, h, f)
        last, r = 4 * len(provs), 5
        for it in T.layout(d, provs):
            if it[0] == "section":
                for c in range(last + 1):
                    ws.write(r, c, it[1] if c == 0 else "", F(bold=True, bg_color="#F2F2F2", top=1, bottom=1))
                r += 1; continue
            _, b, first, per = it
            top = dict(top=1, top_color="#7F7F7F") if first else dict(top=1, top_color="#E3E3E3")
            ws.write(r, 0, b if first else "", F(bold=True, align="center", right=1, **(top if first else {})))
            for i, p in enumerate(provs):
                rec = per[p]
                fill = {} if rec is None else {1: dict(bg_color="#" + T.GREEN), 2: dict(bg_color="#" + T.PINK)}.get(rec["rank"], {})
                for j, k in enumerate(("rbp", "kuota_gb", "validity_hari", "rp_gb")):
                    c = 1 + 4 * i + j
                    f = F(align="center", num_format="#,##0" if j in (0, 3) else "General", **top, **fill, **({"right": 1} if j == 3 else {}))
                    v = None if rec is None or pd.isna(rec[k]) else rec[k]
                    if v is None:
                        ws.write_blank(r, c, None, f)
                    elif k == "rp_gb":
                        ws.write_formula(r, c, f"=ROUND({cell(r, c - 3)}/{cell(r, c - 2)},0)", f, v)
                    else:
                        ws.write_number(r, c, v, f)
            r += 1
        for c in range(last + 1):
            ws.write_blank(r, c, None, F(top=1))
        ws.set_column(0, 0, 18)
        ws.set_column(1, last, 10.5)
        ws.set_row(4, 30)
        ws.freeze_panes(5, 1)
        ws.set_landscape(); ws.set_paper(8); ws.fit_to_pages(1, 0); ws.repeat_rows(3, 4)

    hd = F(bold=True, bg_color="#1F2328", font_color="#FFC933", align="center", text_wrap=True, **line)
    txt, rpf, pct = F(text_wrap=True, **line), F(num_format="#,##0", align="center", **line), F(num_format='+0%;-0%;0%', align="center", **line)
    ws = wb.add_worksheet("Ringkasan"); ws.hide_gridlines(2)
    ws.write(0, 0, f"Ringkasan Termurah Per Band ({period})", F(bold=True, font_size=14))
    ws.write(1, 0, "IOH = IM3 Dan Tri. Selisih Minus Berarti IOH Lebih Murah Dari Kompetitor Termurah.", F(italic=True, font_size=9, font_color="#666666"))
    for j, h in enumerate(["Kategori", "Band", "Termurah 1", "Rp/GB", "Termurah 2", "Rp/GB", "IOH Terendah (Rp/GB)", "Kompetitor Terendah (Rp/GB)", "Selisih IOH"]):
        ws.write(3, j, h, hd)
    r = 4
    for key, d in data.items():
        for w in T.winners(d).to_dict("records"):
            if not w["Termurah 1"]:
                continue
            ws.write(r, 0, T.CATS[key]["name"], txt); ws.write(r, 1, w["Band"], txt)
            ws.write(r, 2, w["Termurah 1"], F(text_wrap=True, bg_color="#" + T.GREEN, **line)); ws.write(r, 4, w["Termurah 2"], F(text_wrap=True, bg_color="#" + T.PINK, **line))
            for c, k in ((3, "Rp/GB 1"), (5, "Rp/GB 2"), (6, "IOH"), (7, "Kompetitor")):
                ws.write_blank(r, c, None, rpf) if pd.isna(w[k]) else ws.write_number(r, c, w[k], rpf)
            ws.write_blank(r, 8, None, pct) if pd.isna(w["Selisih"]) else ws.write_formula(r, 8, f"={cell(r, 6)}/{cell(r, 7)}-1", pct, w["Selisih"])
            r += 1
    for a, b, w in ((0, 0, 22), (1, 1, 13), (2, 2, 38), (3, 3, 10), (4, 4, 38), (5, 5, 10), (6, 8, 16)):
        ws.set_column(a, b, w)
    ws.set_row(3, 30); ws.freeze_panes(4, 0)
    ws.set_landscape(); ws.set_paper(9); ws.fit_to_pages(1, 0); ws.repeat_rows(3)

    ws = wb.add_worksheet("Data Lengkap")
    cols = [("Kategori", None, 22), ("Provider", "provider", 12), ("Band", "band", 13), ("RBP (Rp)", "rbp", 12), ("Kuota (GB)", "kuota_gb", 11), ("Validity (Hari)", "validity_hari", 14),
            ("Rp/GB", "rp_gb", 10), ("Peringkat Di Band", "rank", 17), ("Catatan", "catatan", 45), ("Sumber Gambar", "file", 32)]
    for j, (h, _, w) in enumerate(cols):
        ws.write(0, j, h, hd); ws.set_column(j, j, w)
    r = 1
    for key, d in data.items():
        for rec in d.to_dict("records"):
            for j, (_, k, _w) in enumerate(cols):
                v = T.CATS[key]["name"] if k is None else rec[k]
                f = F(num_format="#,##0") if k in ("rbp", "rp_gb") else F()
                if v is None or (not isinstance(v, str) and pd.isna(v)):
                    v = "Belum Lengkap" if k == "band" else ""
                if k == "rp_gb" and v != "":
                    ws.write_formula(r, j, f"=ROUND({cell(r, 3)}/{cell(r, 4)},0)", f, v)
                elif isinstance(v, str):
                    ws.write_string(r, j, v, f)
                else:
                    ws.write_number(r, j, v, f)
            r += 1
    ws.set_landscape(); ws.set_paper(9); ws.fit_to_pages(1, 0); ws.repeat_rows(0)
    ws.freeze_panes(1, 0); ws.autofilter(0, 0, max(r - 1, 1), len(cols) - 1)
    wb.close()
    return buf.getvalue()


def read(raw: bytes, fname: str) -> dict[str, pd.DataFrame]:
    """Baca Excel market finding (format W1 atau hasil aplikasi ini). Band dihitung ulang dari harga dan hari."""
    wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
    norm = {re.sub(r"\W", "", p.lower()): p for p in T.PROV}
    out = {}
    for ws in wb:
        n = re.sub(r"[^a-z]", "", ws.title.lower())
        key = "nonbaby" if "non" in n else "organic" if "organic" in n else "outlet" if "outlet" in n else None
        if key is None:
            continue
        hr, pos = None, {}
        for r in range(1, 12):
            pos = {c: norm[k] for c in range(1, ws.max_column + 1) if (k := re.sub(r"\W", "", str(ws.cell(r, c).value or "").lower())) in norm}
            if len(pos) >= 2:
                hr = r; break
        if hr is None:
            continue
        rec = []
        for r in range(hr + 2, ws.max_row + 1):
            for c, p in pos.items():
                v = [ws.cell(r, c + j).value for j in range(3)]
                if isinstance(v[0], (int, float)):
                    q, d = (x if isinstance(x, (int, float)) else None for x in v[1:])
                    rec.append(dict(pakai=True, provider=p, rbp=float(v[0]), kuota_gb=q, validity_hari=d, catatan="", file=fname, conf=None, img="", kuota_lain=""))
        out[key] = pd.DataFrame(rec, columns=COLS)
    return out
