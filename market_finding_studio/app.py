"""Market Finding Studio: screenshot paket data tiap provider menjadi tabel perbandingan dan Excel.
Jalankan: streamlit run app.py
"""
import hashlib

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import excel as X, extract as E, store, table as T
from core.theme import AMBER, CHARCOAL, banner, kpi, note, section, setup, style_fig

setup("Market Finding Studio")
S = st.session_state
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


# ------------------------------------------------------------------ data per periode
def open_period(p: str):
    S.period = p
    S.seq = S.get("seq", 0) + 1
    S.cats = {k: dict(base=(b := store.load(p, k)), cur=b, ver=S.seq, imgs={}) for k in T.CATS}


def commit(k: str, df: pd.DataFrame, msg: str = ""):
    """Ubah isi tabel dari luar editor (hasil baca, hapus gambar, dst.) lalu gambar ulang editor."""
    S.seq += 1
    df = store.tidy(df)
    S.cats[k].update(base=df, cur=df, ver=S.seq)
    store.save(S.period, k, df)
    if msg:
        S[f"msg_{k}"] = msg
    st.rerun()


if "cats" not in S:
    open_period((store.periods() or ["W1"])[0])

with st.sidebar:
    st.markdown(f"<div style='font-size:1.25rem;font-weight:800;color:{AMBER}'>Market Finding Studio</div>"
                "<div style='color:#B9B2A3;font-size:.82rem;margin-bottom:12px'>Indosat Ooredoo Hutchison</div>", unsafe_allow_html=True)
    opts = list(dict.fromkeys([S.period, *store.periods()]))
    pick = st.selectbox("Periode", opts, index=0, key=f"per_{S.period}_{len(opts)}", accept_new_options=True,
                        help="Ketik nama baru (misalnya W2) lalu Enter untuk memulai tabel kosong. Periode lama tetap tersimpan.")
    if pick and pick.strip() and pick.strip() != S.period:
        open_period(pick.strip()); st.rerun()
    with st.popover("Ganti Nama Periode"):
        nn = st.text_input("Nama Baru", S.period, key=f"rn_{S.period}")
        if st.button("Simpan Nama", key="rn_go") and nn.strip() and nn.strip() != S.period:
            if nn.strip() in store.periods():
                st.error("Nama Itu Sudah Dipakai Periode Lain.")
            else:
                store.rename(S.period, nn.strip()); S.period = nn.strip(); st.rerun()
    st.divider()
    cheapest = st.checkbox("Simpan Harga Termurah Saja", False,
                         help="Bila satu provider punya beberapa harga untuk kuota dan masa berlaku yang sama, hanya yang termurah masuk tabel.")
    st.divider()
    dl_slot = st.container()


# ------------------------------------------------------------------ satu kategori
def upload_block(k, cfg, c):
    section("1. Upload Screenshot", "Taruh Gambar Di Kotak Provider Masing-Masing. Boleh Banyak Sekaligus, Termasuk Hasil Scroll Yang Saling Tumpang Tindih.")
    S.setdefault(f"up_{k}", 0)
    files = []
    cols = st.columns(3)
    for i, p in enumerate(cfg["prov"]):
        bg, fg, op = T.PROV[p]
        have = [m for m in c["imgs"].values() if m["prov"] == p]
        with cols[i % 3]:
            st.markdown(f"<div class='pv' style='background:#{bg};color:#{fg}'>{p} <span>({op}){f', {len(have)} gambar sudah dibaca' if have else ''}</span></div>", unsafe_allow_html=True)
            for f in st.file_uploader(p, type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key=f"{k}_{p}_{S[f'up_{k}']}", label_visibility="collapsed") or []:
                files.append((p, f))
    a, b = st.columns([1, 3])
    if a.button(f"Baca {len(files)} Screenshot" if files else "Baca Screenshot", type="primary", disabled=not files, key=f"go_{k}"):
        bar, new, skip, err = st.progress(0.0, "Menyiapkan..."), [], [], []
        for i, (p, f) in enumerate(files):
            bar.progress(i / len(files), f"Membaca {f.name} ({i + 1} dari {len(files)})")
            raw = f.getvalue(); h = hashlib.md5(raw).hexdigest()[:12]
            if h in c["imgs"]:
                skip.append(f.name + ("" if c["imgs"][h]["prov"] == p else f" (sudah masuk sebagai {c['imgs'][h]['prov']})")); continue
            try:
                r = E.extract(raw, p, f.name, h)
            except Exception as ex:                       # satu gambar rusak tidak menghentikan yang lain
                err.append(f"{f.name}: {ex}"); continue
            c["imgs"][h] = dict(name=f.name, prov=p, picture=r["picture"], stray=r["stray"], stated=r["stated"], n=len(r["rows"]))
            new.append(r["rows"])
        S[f"up_{k}"] += 1
        S[f"err_{k}"] = err
        n = sum(map(len, new))
        old = len(T.dedupe(c["cur"])[0])
        # gambar yang dibaca ulang setelah aplikasi ditutup: baris lamanya diganti, bukan ditumpuk
        ids = {x for d in new for x in d["img"]}
        cur = c["cur"][~c["cur"]["img"].isin(ids)]
        allr = pd.concat([d for d in [cur, *new] if len(d)], ignore_index=True) if len(cur) or n else c["cur"]
        fresh = len(T.dedupe(allr)[0]) - old
        fresh = max(fresh, 0)
        msg = f"{n} kartu paket terbaca, {fresh} paket baru masuk tabel." if n else "Tidak ada paket baru."
        if n > fresh: msg += f" {n - fresh} lainnya duplikat atau belum lengkap, lihat tab di bawah."
        if skip: msg += f" Gambar yang sudah pernah dibaca dilewati: {', '.join(skip)}."
        commit(k, allr, msg)
    if m := S.pop(f"msg_{k}", None):
        b.success(m)
    for e in S.pop(f"err_{k}", []):
        st.error(f"Gambar Tidak Bisa Dibaca. {e}")

    with st.expander("Cara Cadangan: Tempel Hasil Dari Chat AI (Tanpa API Key)"):
        st.markdown("Dipakai kalau ada tampilan aplikasi yang sulit dibaca. Kirim screenshot ke chat AI bersama perintah ini, lalu tempel jawabannya di bawah. "
                    "Dengan cara ini gambar keluar dari laptop, jadi pastikan memang boleh dibagikan.")
        st.code(E.PASTE_PROMPT, language=None, wrap_lines=True)
        t = st.text_area("Jawaban AI", key=f"paste_{k}_{c['ver']}", height=110)
        if st.button("Masukkan Ke Tabel", key=f"pgo_{k}", disabled=not t.strip()):
            try:
                d = E.parse_paste(t, cfg["prov"])
            except ValueError as ex:
                st.error(f"Belum Bisa Dibaca. {ex}")
            else:
                commit(k, pd.concat([x for x in (c["cur"], d) if len(x)], ignore_index=True) if len(d) else c["cur"], f"{len(d)} paket dari tempelan masuk.")


def review_block(k, cfg, c):
    section("2. Periksa Dan Perbaiki", "Klik Sel Untuk Mengubah Angka. Baris Kosong Paling Bawah Untuk Menambah Paket Yang Belum Ada.")
    show = {h: m for h, m in c["imgs"].items()}
    left, right = st.columns([1, 2.3]) if show else (None, st.container())
    if show:
        with left:
            h = st.selectbox("Gambar", list(show), format_func=lambda x: f"{show[x]['prov']}: {show[x]['name']}", key=f"im_{k}")
            with st.container(height=430):
                st.image(show[h]["picture"], width="stretch")
            st.caption("Hijau: lengkap. Oranye: ada angka yang belum terbaca. Merah: hanya harga yang terbaca.")
            if st.button("Hapus Gambar Ini Dan Paketnya", key=f"rm_{k}"):
                c["imgs"].pop(h)
                commit(k, c["cur"][c["cur"]["img"] != h], "Gambar dihapus.")
    with right:
        ed = st.data_editor(
            c["base"], key=f"ed_{k}_{c['ver']}", num_rows="dynamic", hide_index=True, width="stretch", height=500 if show else 330,
            column_order=["pakai", "provider", "rbp", "kuota_gb", "validity_hari", "catatan", "file"],
            column_config={
                "pakai": st.column_config.CheckboxColumn("Pakai", width="small", default=True),
                "provider": st.column_config.SelectboxColumn("Provider", options=cfg["prov"], width="small"),
                "rbp": st.column_config.NumberColumn("RBP (Rp)", format="localized", min_value=0),
                "kuota_gb": st.column_config.NumberColumn("Kuota (GB)", format="%g", min_value=0),
                "validity_hari": st.column_config.NumberColumn("Validity (Hari)", format="%g", min_value=0, help="Paket per jam: jam dibagi 24. Contoh 6 jam = 0.25"),
                "catatan": st.column_config.TextColumn("Catatan"),
                "file": st.column_config.TextColumn("Sumber Gambar", disabled=True),
            })
    ed = store.tidy(ed)
    if not ed.equals(c["cur"]):
        c["cur"] = ed
        store.save(S.period, k, ed)


def check_block(cfg, c, d, u, log):
    """Pemeriksaan kelengkapan: apa yang perlu dilihat, apa yang digabung, apa yang belum ada."""
    iss = T.issues(u)
    stray = [(m["prov"], m["name"], m["stray"]) for m in c["imgs"].values() if m["stray"]]
    few = []
    for p in cfg["prov"]:
        said = max([m["stated"] or 0 for m in c["imgs"].values() if m["prov"] == p] or [0])
        got = int((u.provider == p).sum())
        if said > got:
            few.append(f"<b>{p}</b>: aplikasinya menulis {said} paket, yang masuk tabel baru {got}.")
    if few:
        note("Kemungkinan Ada Paket Yang Belum Ter-Screenshot. " + " ".join(few) + " Scroll lagi di aplikasinya lalu upload lanjutannya.", "warn")
    if stray:
        note("Ada Harga Yang Terbaca Tanpa Kuota Dan Masa Berlaku. " + " ".join(f"<b>{p}</b> ({n}): {', '.join('Rp' + T.rp(x) for x in s)}." for p, n, s in stray) +
             " Biasanya kartu terpotong di tepi gambar. Cek kotak merah di gambar, tambahkan manual bila memang paket.", "warn")
    a, b, e = st.tabs([f"Perlu Dicek ({len(iss)})", f"Duplikat Digabung ({len(log)})", "Kelengkapan Provider"])
    with a:
        if len(iss):
            st.dataframe(iss, hide_index=True, width="stretch")
        else:
            note("Semua paket punya harga, kuota, dan masa berlaku yang wajar.", "ok")
    with b:
        if len(log):
            st.dataframe(log.assign(RBP=log.RBP.map(T.rp), Kuota=log.Kuota.map(T.num), Hari=log.Hari.map(T.num)), hide_index=True, width="stretch")
        else:
            st.caption("Tidak ada paket yang tertulis dua kali.")
    with e:
        cov = T.coverage(d, cfg["prov"])
        st.dataframe(cov.style.map(lambda v: "background-color:#FCEDEB;color:#B42318" if v == 0 else ""), width="stretch")
        st.caption("Jumlah paket per provider dan band. Angka 0 berarti belum ada data: bisa karena provider memang tidak menjualnya, bisa juga karena belum di-screenshot.")


def render(k, cfg):
    c = S.cats[k]
    upload_block(k, cfg, c)
    review_block(k, cfg, c)
    u, log = T.dedupe(c["cur"], cheapest)
    d = T.build(u)
    if d.empty:
        note("Tabel akan muncul di sini setelah ada screenshot yang dibaca atau paket yang diisi manual.")
        return d
    check_block(cfg, c, d, u, log)
    section(f"3. Tabel {cfg['name']}", "Susunan Sama Dengan Excel: Urut Per Band, Lalu Harga Dari Yang Terkecil.")
    w = T.winners(d); both = w[w["Selisih"].notna()]; menang = int((both["Selisih"] <= 0).sum())
    x = st.columns(4)
    with x[0]: kpi("Paket Unik", str(len(d)), f"dari {len(c['cur'])} baris terbaca")
    with x[1]: kpi("Provider Terisi", f"{d.provider.nunique()} dari {len(cfg['prov'])}", tone="dark")
    with x[2]: kpi("IOH Lebih Murah Atau Sama", f"{menang} dari {len(both)} band", "band yang ada data IOH dan kompetitor", tone="good")
    nb = int(d.band.isna().sum())
    with x[3]: kpi("Belum Masuk Tabel", str(nb), "masa berlaku belum terisi" if nb else "", tone="bad" if nb else "good")
    st.markdown(f"<p style='margin:14px 0 6px'><span class='lg' style='background:#{T.GREEN}'></span>Termurah 1 Di Band Itu &nbsp;&nbsp;&nbsp;"
                f"<span class='lg' style='background:#{T.PINK}'></span>Termurah 2 Di Band Itu &nbsp;&nbsp;&nbsp;<span style='color:#6B7280'>Dinilai dari Rp/GB, dibandingkan ke semua provider. Nilai sama mendapat warna sama.</span></p>", unsafe_allow_html=True)
    st.markdown(T.to_html(d, cfg["prov"]), unsafe_allow_html=True)
    return d


# ------------------------------------------------------------------ halaman
banner(f"Market Finding, Periode {S.period}", "Dari Screenshot Aplikasi Provider Menjadi Tabel Perbandingan Harga Dan Excel")
tabs = st.tabs([*(v["name"] for v in T.CATS.values()), "Ringkasan IOH", "Riwayat Dan Impor"])
data = {}
for t, (k, cfg) in zip(tabs, T.CATS.items()):
    with t:
        r = render(k, cfg)
        if len(r):
            data[k] = r

with tabs[3]:
    if not data:
        note("Ringkasan muncul setelah minimal satu kategori terisi.")
    for k, d in data.items():
        w = T.winners(d); b = w[w["Selisih"].notna()]
        section(T.CATS[k]["name"], "Posisi IOH (IM3 Dan Tri) Terhadap Kompetitor Termurah Di Setiap Band")
        if len(b):
            lo, hi = b.loc[b["Selisih"].idxmin()], b.loc[b["Selisih"].idxmax()]
            txt = f"IOH lebih murah atau sama di <b>{int((b['Selisih'] <= 0).sum())} dari {len(b)} band</b>."
            if lo["Selisih"] < 0: txt += f" Paling unggul di <b>{lo['Band']}</b> ({-lo['Selisih']:.0%} lebih murah)."
            if hi["Selisih"] > 0: txt += f" Paling tertinggal di <b>{hi['Band'].replace('>', '&gt;')}</b> ({hi['Selisih']:.0%} lebih mahal)."
            note(txt)
        l, r = st.columns([1.9, 1])
        with l:
            v = w[w["Termurah 1"] != ""]
            f = lambda s: s.map(T.rp)
            st.dataframe(pd.DataFrame({"Band": v["Band"], "Termurah 1": v["Termurah 1"], "Rp/GB 1": f(v["Rp/GB 1"]), "Termurah 2": v["Termurah 2"], "Rp/GB 2": f(v["Rp/GB 2"])})
                         .style.set_properties(subset=["Termurah 1", "Rp/GB 1"], **{"background-color": "#" + T.GREEN}).set_properties(subset=["Termurah 2", "Rp/GB 2"], **{"background-color": "#" + T.PINK}),
                         hide_index=True, width="stretch", height=35 * (len(v) + 1) + 3,
                         column_config={"Band": st.column_config.TextColumn(width=95), "Rp/GB 1": st.column_config.TextColumn(width=65), "Rp/GB 2": st.column_config.TextColumn(width=65)})
        with r:
            if len(b):
                y = b.iloc[::-1]
                fig = go.Figure(go.Bar(x=y["Selisih"], y=y["Band"], orientation="h", marker_color=[AMBER if s <= 0 else CHARCOAL for s in y["Selisih"]],
                                       text=[f"{s:+.0%}" for s in y["Selisih"]], textposition="outside", cliponaxis=False,
                                       customdata=y[["IOH", "Kompetitor"]].map(T.rp), hovertemplate="%{y}<br>IOH Rp%{customdata[0]}/GB<br>Kompetitor Rp%{customdata[1]}/GB<extra></extra>"))
                m = max(.1, y["Selisih"].abs().max()) * 1.35
                fig.update_xaxes(tickformat="+.0%", range=[-m, m], zeroline=True, zerolinecolor="#6B7280"); fig.update_yaxes(type="category")
                style_fig(fig, max(260, 34 * len(y) + 90), "Selisih Rp/GB IOH Terhadap Kompetitor Termurah")
                st.plotly_chart(fig, width="stretch", key=f"gap_{k}")
                st.caption("Oranye ke kiri: IOH lebih murah. Gelap ke kanan: IOH lebih mahal.")

with tabs[4]:
    section("Impor Excel Minggu Lalu", "Untuk Memasukkan Periode Yang Dulu Dikerjakan Manual, Format Sama Seperti File W1")
    a, b, c_ = st.columns([2, 1, 1], vertical_alignment="bottom")
    xf = a.file_uploader("File Excel", type=["xlsx"], key="imp")
    xp = b.text_input("Simpan Sebagai Periode", "W1", key="imp_p").strip()
    if c_.button("Impor", type="primary", disabled=not (xf and xp)):
        try:
            got = X.read(xf.getvalue(), xf.name)
        except Exception:
            got = {}
        if not got:
            st.error("Tidak Ada Sheet Yang Dikenali. Nama Sheet Harus Memuat Baby Organic, Baby Outlet, Atau Non Baby Outlet.")
        elif xp in store.periods():
            st.error(f"Periode {xp} Sudah Ada Isinya. Pakai Nama Lain Supaya Data Lama Tidak Tertimpa.")
        else:
            for k, d in got.items():
                store.save(xp, k, store.tidy(d))
            S.imp_msg = f"{sum(map(len, got.values()))} baris masuk ke periode {xp}."
            open_period(xp); st.rerun()
    if m := S.pop("imp_msg", None):
        st.success(m)
    section("Bandingkan Dengan Periode Lain", "Paket Dicocokkan Lewat Provider, Kuota, Dan Masa Berlaku Yang Sama")
    others = [p for p in store.periods() if p != S.period]
    if others and data:
        a, b = st.columns(2)
        o = a.selectbox("Periode Pembanding", others)
        k = b.selectbox("Kategori", list(data), format_func=lambda x: T.CATS[x]["name"])
        old = T.dedupe(store.load(o, k), cheapest)[0]
        if len(old):
            m = T.compare(old, data[k])
            n = m.Status.value_counts()
            note(f"Dibanding {o}: " + ", ".join(f"<b>{int(n.get(s, 0))}</b> {s.lower()}" for s in ("Naik", "Turun", "Baru", "Hilang", "Tetap")) + ".")
            st.dataframe(pd.DataFrame({"Provider": m.provider, "Kuota (GB)": m.kuota_gb.map(T.num), "Validity (Hari)": m.validity_hari.map(T.num), f"Harga {o}": m.lama.map(T.rp),
                                       f"Harga {S.period}": m.baru.map(T.rp), "Selisih (Rp)": m.selisih.map(T.rp), "Status": m.Status}), hide_index=True, width="stretch")
        else:
            st.caption(f"Periode {o} tidak punya data untuk kategori ini.")
    else:
        st.caption("Perlu minimal dua periode yang sudah terisi.")

with dl_slot:
    if data:
        st.download_button("Unduh Excel Lengkap", X.export(data, S.period), f"{S.period.replace(' ', '_')}_Market_Finding.xlsx", XLSX, type="primary", width="stretch")
        st.caption("Berisi 3 sheet kategori, Ringkasan, dan Data Lengkap.")
    else:
        st.caption("Tombol unduh Excel muncul di sini setelah ada data.")
