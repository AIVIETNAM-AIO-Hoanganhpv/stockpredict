"""Quét tín hiệu BUY / SELL hôm nay (chiến lược đồng pha + ADX, dudoan/fx_ls.py) cho danh sách forex, vàng, coin.

Ghi bao_cao/fx_tin_hieu.json để web app (Hôm nay → Forex/Vàng/Coin) và tin báo Discord dùng chung.
"""
from __future__ import annotations

import datetime as dt
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import fx_ls as FL

DS_FX = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "XAUUSD",
         "BTCUSD", "ETHUSD", "BNBUSD", "SOLUSD", "XRPUSD"]
KHUNG_QUET = ["1H", "4H", "D", "W"]
FILE = "fx_tin_hieu.json"


def _mot(ma: str, khung: str, von: float, rui_ro_pct: float) -> dict:
    try:
        kq = FL.tin_hieu(ma, khung, von=von, rui_ro_pct=rui_ro_pct)
        hn = kq["hom_nay"]
        lot = hn.get("lot") or {}
        cuoi = kq["lenh"][-1] if kq["lenh"] else None
        return {"ma": ma, "khung": khung, "luc": str(hn["luc"]), "gia": hn["gia"], "trang_thai": hn["trang_thai"],
                "lenh": hn.get("lenh"), "vao": hn.get("vao"), "cat_lo": hn.get("cat_lo"),
                "vao_luc": str(hn.get("vao_luc") or ""), "lot": lot.get("lot"), "sl_pip": lot.get("sl_pip"),
                "rui_ro_usd": lot.get("rui_ro_thuc"), "canh_bao": lot.get("canh_bao", ""),
                "dk_buy": hn["dk_buy"], "dk_sell": hn["dk_sell"],
                "lenh_cuoi": ({"lenh": cuoi["lenh"], "vao_luc": str(cuoi["vao_luc"]), "ra_luc": str(cuoi["ra_luc"]),
                               "pct": round(cuoi["pct"], 2), "ly_do": cuoi["ly_do"]} if cuoi else None)}
    except Exception as e:
        return {"ma": ma, "khung": khung, "loi": str(e)[:150]}


def quet(ds=None, khung=None, von: float = 10_000, rui_ro_pct: float = 1.0, luong: int = 4) -> list[dict]:
    viec = [(m, k) for m in (ds or DS_FX) for k in (khung or KHUNG_QUET)]
    with ThreadPoolExecutor(luong) as ex:
        return list(ex.map(lambda x: _mot(x[0], x[1], von, rui_ro_pct), viec))


def ghi(thu_muc, ds=None, khung=None) -> dict:
    kq = {"luc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "ds": quet(ds, khung)}
    Path(thu_muc, FILE).write_text(json.dumps(kq, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return kq


def doc(thu_muc) -> dict:
    f = Path(thu_muc, FILE)
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except Exception:
        return {}


def dau(v: bool) -> str:
    return "✔" if v else "✖"


def chuoi_dk(dk: dict) -> str:
    return " ".join(f"{k}{dau(v)}" for k, v in dk.items())
