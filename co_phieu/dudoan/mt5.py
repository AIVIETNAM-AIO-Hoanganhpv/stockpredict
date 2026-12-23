"""Lấy giá forex / vàng / coin từ MetaTrader 5 – đúng giá sàn của bạn.

Chỉ chạy trên Windows, cần: MT5 đang mở và đã đăng nhập tài khoản + thư viện `MetaTrader5`
(chạy co_phieu/cai_mt5.bat). Không có MT5 thì app tự dùng Yahoo như cũ.

Tên mã trên sàn thường có đuôi (EURUSD.m, EURUSDm, XAUUSD.pro…) hoặc tên khác (GOLD, BTCUSDT): app tự dò.
Dò sai thì ghi tay vào co_phieu/mt5_ma.json, ví dụ {"XAUUSD": "GOLD.i", "EURUSD": "EURUSD.ecn"}.
Tắt MT5 (dùng Yahoo): đặt biến môi trường STOCKPREDICT_KHONG_MT5=1.
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

import pandas as pd

FILE_MA = Path(__file__).resolve().parents[1] / "mt5_ma.json"
KHUNG = {"15m": "TIMEFRAME_M15", "1H": "TIMEFRAME_H1", "4H": "TIMEFRAME_H4", "D": "TIMEFRAME_D1",
         "W": "TIMEFRAME_W1", "M": "TIMEFRAME_MN1"}
SO_NEN = {"15m": 5000, "1H": 5000, "4H": 5000, "D": 4000, "W": 1000, "M": 300}
BI_DANH = {"XAUUSD": ["XAUUSD", "GOLD"], "XAGUSD": ["XAGUSD", "SILVER"], "USOIL": ["USOIL", "WTI", "XTIUSD"],
           "UKOIL": ["UKOIL", "BRENT", "XBRUSD"]}
_TT: dict = {"mt5": None, "loi": "", "ma": {}}


def _thu_vien():
    if _TT["mt5"] is not None:
        return _TT["mt5"] or None
    if os.environ.get("STOCKPREDICT_KHONG_MT5"):
        _TT["mt5"], _TT["loi"] = False, "Đã tắt MT5 (STOCKPREDICT_KHONG_MT5)"
        return None
    try:
        import MetaTrader5 as mt5  # noqa: N813 – chỉ có trên Windows
    except Exception:
        _TT["mt5"], _TT["loi"] = False, "Chưa cài thư viện MetaTrader5 (chạy cai_mt5.bat)"
        return None
    if not mt5.initialize():
        _TT["mt5"], _TT["loi"] = False, f"Không kết nối được MT5 (mở MT5 và đăng nhập trước): {mt5.last_error()}"
        return None
    _TT["mt5"] = mt5
    return mt5


def co_mt5() -> bool:
    """Có lấy được giá từ MT5 không (đã cài thư viện, MT5 đang mở)."""
    return _thu_vien() is not None


def ly_do() -> str:
    _thu_vien()
    return _TT["loi"]


def _chuan(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def ten_ma(ma: str) -> str | None:
    """Tên mã trên sàn MT5 ứng với `ma` (EURUSD → EURUSD / EURUSD.m / EURUSDm …)."""
    mt5 = _thu_vien()
    if mt5 is None:
        return None
    ma = ma.upper().replace("/", "")
    if ma in _TT["ma"]:
        return _TT["ma"][ma]
    tay = {}
    if FILE_MA.exists():
        try:
            tay = {k.upper(): v for k, v in json.loads(FILE_MA.read_text(encoding="utf-8")).items()}
        except Exception:
            tay = {}
    ung = [tay[ma]] if ma in tay else []
    goc = BI_DANH.get(ma, [ma])
    if ma.endswith("USD") and len(ma) > 6 or ma[:3] in ("BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOG"):
        goc = goc + [ma + "T"]                        # BTCUSD → BTCUSDT
    ung += goc
    ten = None
    for u in ung:                                     # 1) trùng tên
        if mt5.symbol_info(u) is not None:
            ten = u
            break
    if ten is None:                                   # 2) có đuôi / tiền tố (EURUSD.m, EURUSDm, mEURUSD …)
        tat_ca = [s.name for s in (mt5.symbols_get() or [])]
        for u in goc:
            cu = _chuan(u)
            khop = [s for s in tat_ca if cu in _chuan(s) and len(_chuan(s)) <= len(cu) + 4]
            if khop:
                ten = min(khop, key=lambda s: (not _chuan(s).startswith(cu), len(s)))
                break
    if ten:
        mt5.symbol_select(ten, True)
    _TT["ma"][ma] = ten
    return ten


def lech_gio(ten: str) -> int:
    """Giờ máy chủ sàn lệch UTC bao nhiêu giây (đo bằng giờ tick mới nhất; thị trường đóng thì dùng lần đo trước)."""
    mt5 = _thu_vien()
    try:
        tick = mt5.symbol_info_tick(ten)
        d = tick.time - time.time() if tick else None
    except Exception:
        d = None
    if d is not None and abs(d) < 15 * 3600:
        _TT["lech"] = int(round(d / 3600) * 3600)
    return _TT.get("lech", 0)


def tai(ma: str, khung: str, so_nen: int | None = None) -> pd.DataFrame:
    """Nến từ MT5 (giờ máy chủ của sàn), cột open/high/low/close/volume."""
    mt5 = _thu_vien()
    if mt5 is None:
        raise RuntimeError(_TT["loi"])
    ten = ten_ma(ma)
    if not ten:
        raise RuntimeError(f"Sàn MT5 không có mã {ma} – ghi tay tên mã vào co_phieu/mt5_ma.json")
    r = mt5.copy_rates_from_pos(ten, getattr(mt5, KHUNG[khung]), 0, so_nen or SO_NEN.get(khung, 3000))
    if r is None or len(r) == 0:
        raise RuntimeError(f"MT5 không trả dữ liệu {ten} khung {khung}: {mt5.last_error()}")
    df = pd.DataFrame(r)
    df.index = pd.to_datetime(df["time"], unit="s")
    if khung in ("D", "W", "M"):
        df.index = df.index.normalize()
    else:                                   # giờ máy chủ sàn (thường UTC+2/+3) → giờ UTC
        df.index = df.index - pd.Timedelta(seconds=lech_gio(ten))
    vol = df["real_volume"] if "real_volume" in df and df["real_volume"].sum() > 0 else df.get("tick_volume", 0)
    return pd.DataFrame({"open": df["open"], "high": df["high"], "low": df["low"], "close": df["close"],
                         "volume": vol}).astype(float)
