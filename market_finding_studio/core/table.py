"""Aturan tabel Market Finding: band, urutan, anti-duplikat, dan peringkat termurah."""
from __future__ import annotations

import numpy as np
import pandas as pd

SACHET = ["1D", "2D", "3D", "5D", "7D", "10/14D"]
MONTHLY = ["0 - 50K", "50 - 75K", "75 - 100K", "100 - 150K", ">150K"]
BANDS = SACHET + MONTHLY
GREEN, PINK = "D8E4BC", "FCD5B4"          # sama dengan warna di Excel acuan

PROV = {  # warna header sesuai Excel acuan, warna teks supaya terbaca, nama operator
    "IM3": ("FFC000", "000000", "Indosat IM3"), "Tri (3)": ("D13784", "FFFFFF", "Tri"), "Purple": ("94359B", "FFFFFF", "AXIS"),
    "Blue": ("4F81BD", "FFFFFF", "XL"), "Red": ("FF0000", "FFFFFF", "Telkomsel"), "Baby Blue": ("00B0F0", "000000", "by.U"),
}
IOH = ["IM3", "Tri (3)"]
CATS = {
    "organic": dict(name="Baby Care Organic", sheet="baby organic", title="Perbandingan Paket Data: Baby Care, Aplikasi Organic",
                    sub="Organic = Aplikasi Resmi Operator", prov=["IM3", "Tri (3)", "Purple", "Blue", "Red", "Baby Blue"]),
    "outlet": dict(name="Baby Care Outlet", sheet="baby outlet", title="Perbandingan Paket Data: Baby Care, Aplikasi Outlet",
                   sub="Outlet = Aplikasi Reseller Atau Mitra Outlet", prov=["IM3", "Tri (3)", "Blue", "Purple", "Red", "Baby Blue"]),
    "nonbaby": dict(name="Non Baby Care Outlet", sheet="non baby outlet", title="Perbandingan Paket Data: Non Baby Care, Aplikasi Outlet",
                    sub="Outlet = Aplikasi Reseller Atau Mitra Outlet", prov=["IM3", "Tri (3)", "Purple", "Blue", "Red", "Baby Blue"]),
}


def band_of(price, days) -> str | None:
    """Sampai 14 hari = SACHET menurut hari. Lebih dari 14 hari = MONTHLY menurut harga."""
    if pd.isna(price) or pd.isna(days) or days <= 0:
        return None
    if days <= 14:
        for lab, hi in zip(SACHET, (1, 2, 4, 6, 9, 14)):
            if days <= hi:
                return lab
    # 50.000 -> 0-50K; 75.000 -> 75-100K; 100.000 dan 150.000 -> 100-150K (mengikuti mayoritas penempatan di Excel acuan)
    return MONTHLY[0] if price <= 50000 else MONTHLY[1] if price < 75000 else MONTHLY[2] if price < 100000 else MONTHLY[3] if price <= 150000 else MONTHLY[4]


def dedupe(rows: pd.DataFrame, cheapest_only=False):
    """Satu paket = satu baris. Kembalikan (data unik, daftar yang digabung)."""
    d = rows.copy()
    d = d[np.array([True if x is None or pd.isna(x) else bool(x) for x in d["pakai"]], dtype=bool)]
    for c, n in (("rbp", 0), ("kuota_gb", 2), ("validity_hari", 3)):
        d[c] = pd.to_numeric(d[c], errors="coerce").astype(float).round(n)
    for c in ("catatan", "file"):
        d[c] = d[c].fillna("").astype(str)
    d = d[d["rbp"].notna() & d["provider"].notna()].reset_index(drop=True)
    log, keep = [], []
    d["_miss"] = d[["kuota_gb", "validity_hari"]].isna().sum(axis=1)
    for r in d.sort_values("_miss", kind="stable").to_dict("records"):     # yang lengkap dulu
        same = lambda k, f: r[f] == k[f] or (pd.isna(r[f]) and r["file"] != k["file"])   # yang belum lengkap hanya digabung bila dari gambar lain
        hit = next((k for k in keep if k["provider"] == r["provider"] and k["rbp"] == r["rbp"] and same(k, "kuota_gb") and same(k, "validity_hari")), None)
        if hit is None:
            keep.append(r); continue
        why = "Sama Persis" if r["_miss"] == hit["_miss"] else "Kartu Terpotong, Versi Lengkap Ada Di Gambar Lain"
        log.append(dict(Provider=r["provider"], RBP=r["rbp"], Kuota=hit["kuota_gb"], Hari=hit["validity_hari"], Alasan=why, File=r["file"]))
        if len(r["catatan"]) > len(hit["catatan"]):
            hit["catatan"] = r["catatan"]
    u = pd.DataFrame(keep, columns=d.columns).drop(columns="_miss")
    if cheapest_only and len(u):
        u = u.sort_values("rbp", kind="stable")
        dup = u.duplicated(["provider", "kuota_gb", "validity_hari"]) & u.kuota_gb.notna() & u.validity_hari.notna()
        for r in u[dup].to_dict("records"):
            log.append(dict(Provider=r["provider"], RBP=r["rbp"], Kuota=r["kuota_gb"], Hari=r["validity_hari"], Alasan="Ada Harga Lebih Murah Untuk Kuota Dan Hari Yang Sama", File=r["file"]))
        u = u[~dup]
    return u.reset_index(drop=True), pd.DataFrame(log, columns=["Provider", "RBP", "Kuota", "Hari", "Alasan", "File"])


def build(u: pd.DataFrame) -> pd.DataFrame:
    """Tambah band, Rp/GB, dan peringkat per band (1 = hijau, 2 = pink; nilai sama = peringkat sama)."""
    d = u.copy()
    d["band"] = [band_of(p, v) for p, v in zip(d["rbp"], d["validity_hari"])]
    q = pd.to_numeric(d["kuota_gb"], errors="coerce")
    d["rp_gb"] = np.floor(d["rbp"].astype(float) / q.where(q > 0) + .5)     # dibulatkan seperti ROUND di Excel
    d["rank"] = d[d.band.notna()].groupby("band")["rp_gb"].rank(method="dense")
    d["_b"] = d["band"].map({b: i for i, b in enumerate(BANDS)})
    return d.sort_values(["_b", "provider", "rbp", "kuota_gb", "validity_hari"]).drop(columns="_b").reset_index(drop=True)


def layout(d: pd.DataFrame, providers: list[str]):
    """('section', judul) atau ('row', band, baris_pertama, {provider: paket|None}). Semua band selalu muncul."""
    out = []
    for title, bands in (("CVM - SACHET", SACHET), ("CVM - MONTHLY", MONTHLY)):
        out.append(("section", title))
        for b in bands:
            per = {p: d[(d.provider == p) & (d.band == b)].to_dict("records") for p in providers}
            for i in range(max(1, *(len(v) for v in per.values()))):
                out.append(("row", b, i == 0, {p: v[i] if i < len(v) else None for p, v in per.items()}))
    return out


def rp(v) -> str:
    return "" if v is None or pd.isna(v) else f"{v:,.0f}".replace(",", ".")


def num(v) -> str:
    return "" if v is None or pd.isna(v) else f"{v:.10g}".replace(".", ",")


def issues(u: pd.DataFrame) -> pd.DataFrame:
    """Hal yang perlu dilihat mata manusia sebelum tabel dipakai."""
    out = []
    for r in u.to_dict("records"):
        w = []
        if pd.isna(r["kuota_gb"]):
            w.append("Unlimited, Tidak Ada Angka Kuota" if "unlimited" in r["catatan"].lower() else "Kuota Belum Terbaca")
        if pd.isna(r["validity_hari"]):
            w.append("Masa Berlaku Belum Terbaca")
        if "Cek Hari:" in r["catatan"]:
            w.append("Ada Lebih Dari Satu Masa Berlaku")
        if r.get("kuota_lain") and isinstance(r["kuota_lain"], str):
            w.append(f"Ada Kuota Lain ({r['kuota_lain']} GB), Pastikan Yang Dipakai Benar")
        if not pd.isna(r["kuota_gb"]) and r["kuota_gb"] > 0 and not 150 <= r["rbp"] / r["kuota_gb"] <= 25000:
            w.append("Rp/GB Tidak Wajar, Cek Salah Baca Angka")
        c = r.get("conf")
        if c is not None and not pd.isna(c) and c < .8:
            w.append("Tulisan Di Gambar Kurang Jelas")
        if w:
            out.append({"Provider": r["provider"], "RBP": rp(r["rbp"]), "Kuota": num(r["kuota_gb"]), "Hari": num(r["validity_hari"]),
                        "Yang Perlu Dicek": "; ".join(w), "File": r["file"]})
    return pd.DataFrame(out)


def coverage(d: pd.DataFrame, providers) -> pd.DataFrame:
    return pd.crosstab(d["provider"], d["band"]).reindex(index=providers, columns=BANDS, fill_value=0)


def winners(d: pd.DataFrame) -> pd.DataFrame:
    """Per band: termurah 1 dan 2, serta jarak IOH terhadap kompetitor termurah."""
    rows = []
    lab = lambda x: "; ".join(f"{r.provider} {rp(r.rbp)} / {num(r.kuota_gb)} GB" for r in x.itertuples())
    for b in BANDS:
        x = d[(d.band == b) & d.rp_gb.notna()]
        a, k = x[x.provider.isin(IOH)].rp_gb.min(), x[~x.provider.isin(IOH)].rp_gb.min()
        g1, g2 = x[x["rank"] == 1], x[x["rank"] == 2]
        rows.append({"Band": b, "Termurah 1": lab(g1), "Rp/GB 1": g1.rp_gb.min(), "Termurah 2": lab(g2), "Rp/GB 2": g2.rp_gb.min(),
                     "IOH": a, "Kompetitor": k, "Selisih": a / k - 1 if a == a and k == k else np.nan})
    return pd.DataFrame(rows)


def compare(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Perubahan antar periode; paket dicocokkan lewat provider + kuota + masa berlaku."""
    key = ["provider", "kuota_gb", "validity_hari"]
    a = old.groupby(key).rbp.min().rename("lama"); b = new.groupby(key).rbp.min().rename("baru")
    m = pd.concat([a, b], axis=1).reset_index()
    m["Status"] = np.select([m.lama.isna(), m.baru.isna(), m.baru > m.lama, m.baru < m.lama], ["Baru", "Hilang", "Naik", "Turun"], "Tetap")
    m["selisih"] = m.baru - m.lama
    o = {p: i for i, p in enumerate(PROV)}
    return m.sort_values(key, key=lambda s: s.map(o) if s.name == "provider" else s).reset_index(drop=True)


def to_html(d: pd.DataFrame, providers) -> str:
    h = ['<div class="mf-wrap"><table class="mf"><thead><tr><th rowspan="2" class="band">Validity / Price Band</th>']
    for p in providers:
        bg, fg, _ = PROV[p]
        h.append(f'<th colspan="4" style="background:#{bg};color:#{fg}">{p}</th>')
    h.append("</tr><tr>")
    for p in providers:
        bg, fg, _ = PROV[p]
        h += [f'<th class="s{" l" if i == 0 else ""}" style="background:#{bg};color:#{fg}">{t}</th>' for i, t in enumerate(("RBP (Rp)", "Kuota (GB)", "Validity (Hari)", "Rp/GB"))]
    h.append("</tr></thead><tbody>")
    for it in layout(d, providers):
        if it[0] == "section":
            h.append(f'<tr class="sec-row"><td class="band">{it[1]}</td><td colspan="{4 * len(providers)}"></td></tr>'); continue
        _, b, first, per = it
        h.append(f'<tr class="{"top" if first else ""}"><td class="band">{b.replace(">", "&gt;") if first else ""}</td>')
        for p in providers:
            r = per[p]
            if r is None:
                h.append('<td class="l"></td><td></td><td></td><td></td>'); continue
            c = {1: "g", 2: "p"}.get(r["rank"], "")
            h.append(f'<td class="l {c}">{rp(r["rbp"])}</td><td class="{c}">{num(r["kuota_gb"])}</td><td class="{c}">{num(r["validity_hari"])}</td><td class="{c}">{rp(r["rp_gb"])}</td>')
        h.append("</tr>")
    return "".join(h) + "</tbody></table></div>"
