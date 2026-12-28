"""Penyimpanan otomatis per periode (SQLite di folder data/)."""
import io
import os
import sqlite3

import pandas as pd

from .extract import COLS

DB = os.environ.get("MF_DB") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "market_finding.db")


def _run(sql, args=()):
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    try:
        c.execute("CREATE TABLE IF NOT EXISTS mf(period TEXT, cat TEXT, saved TEXT, data TEXT, PRIMARY KEY(period, cat))")
        r = c.execute(sql, args).fetchall()
        c.commit()
        return r
    finally:
        c.close()


def save(period, cat, df):
    _run("INSERT OR REPLACE INTO mf VALUES(?,?,datetime('now','localtime'),?)", (period, cat, df.reindex(columns=COLS).to_json(orient="records")))


def load(period, cat):
    r = _run("SELECT data FROM mf WHERE period=? AND cat=?", (period, cat))
    d = pd.read_json(io.StringIO(r[0][0]), orient="records", dtype=False) if r else pd.DataFrame()
    return tidy(d)


def tidy(d: pd.DataFrame) -> pd.DataFrame:
    """Tipe kolom tetap, supaya tabel edit tidak berubah-ubah."""
    d = d.reindex(columns=COLS).reset_index(drop=True)
    d["pakai"] = pd.Series([True if x is None or pd.isna(x) else bool(x) for x in d["pakai"]], dtype=bool)
    for c in ("rbp", "kuota_gb", "validity_hari", "conf"):
        d[c] = pd.to_numeric(d[c], errors="coerce").astype(float)
    for c in ("catatan", "file", "img", "kuota_lain"):
        d[c] = pd.Series(["" if x is None or pd.isna(x) else str(x) for x in d[c]], dtype=object)
    d["provider"] = pd.Series([None if x is None or pd.isna(x) else x for x in d["provider"]], dtype=object)
    return d


def periods():
    return [r[0] for r in _run("SELECT period FROM mf WHERE data<>'[]' GROUP BY period ORDER BY MAX(saved) DESC, period DESC")]


def rename(old, new):
    _run("DELETE FROM mf WHERE period=?", (new,))
    _run("UPDATE mf SET period=? WHERE period=?", (new, old))
