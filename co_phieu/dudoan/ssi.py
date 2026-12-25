"""Giá cổ phiếu VN từ SSI FastConnect Data (API chính thức của SSI, miễn phí cho khách hàng SSI).

Cần ConsumerID và ConsumerSecret (iBoard SSI → FastConnect Data). Đặt một trong hai cách (KHÔNG đưa lên GitHub):
  • file co_phieu/ssi_key.txt – 2 dòng: dòng 1 ConsumerID, dòng 2 ConsumerSecret (file đã nằm trong .gitignore);
  • biến môi trường SSI_CONSUMER_ID và SSI_CONSUMER_SECRET.
Không có key, hoặc SSI lỗi → app tự dùng Vietcap / VNDirect như cũ. Tắt SSI: STOCKPREDICT_KHONG_SSI=1.
Tài liệu: https://guide.ssi.com.vn/ssi-products/fastconnect-data/api-specs
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

GOC = "https://fc-data.ssi.com.vn/"
DUONG = ["api/v2/Market/", "v2.0/Market/"]             # tài liệu SSI ghi 2 kiểu đường dẫn – thử lần lượt
FILE_KEY = Path(__file__).resolve().parents[1] / "ssi_key.txt"
_TT: dict = {"token": None, "het_han": 0.0, "duong": None, "loi": ""}


def _key() -> tuple[str, str] | None:
    if os.environ.get("STOCKPREDICT_KHONG_SSI"):
        return None
    cid, sec = os.environ.get("SSI_CONSUMER_ID", "").strip(), os.environ.get("SSI_CONSUMER_SECRET", "").strip()
    if (not cid or not sec) and FILE_KEY.exists():
        dong = [x.strip() for x in FILE_KEY.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
        if len(dong) >= 2:
            cid, sec = dong[0].split("=")[-1].strip(), dong[1].split("=")[-1].strip()
    return (cid, sec) if cid and sec else None


def co_ssi() -> bool:
    """Có key SSI để thử không."""
    return _key() is not None


def _goi(url: str, body: dict | None = None, token: str | None = None, timeout: int = 30) -> dict:
    h = {"Accept": "application/json", "Content-Type": "application/json", "User-Agent": "StockPredict"}
    if token:
        h["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 method="POST" if body is not None else "GET", headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _lay(d: dict, *ten):
    """Lấy giá trị theo tên khoá không phân biệt hoa/thường."""
    th = {str(k).lower(): v for k, v in (d or {}).items()}
    for t in ten:
        if t.lower() in th:
            return th[t.lower()]
    return None


def token() -> str:
    """Mã truy cập (đổi từ ConsumerID/Secret, dùng lại tới khi gần hết hạn)."""
    if _TT["token"] and time.time() < _TT["het_han"]:
        return _TT["token"]
    if time.time() < _TT.get("tam_tat", 0):           # vừa lỗi → tạm không hỏi SSI 10 phút (app khỏi chậm)
        raise RuntimeError("SSI tạm tắt sau lỗi: " + _TT["loi"])
    k = _key()
    if not k:
        raise RuntimeError("Chưa có key SSI (co_phieu/ssi_key.txt)")
    loi = []
    for duong in ([_TT["duong"]] if _TT["duong"] else DUONG):
        try:
            r = _goi(GOC + duong + "AccessToken", {"consumerID": k[0], "consumerSecret": k[1]})
            tk = _lay(_lay(r, "data") or {}, "accessToken") or _lay(r, "accessToken")
            if tk:
                _TT.update(token=tk, het_han=time.time() + 25 * 60, duong=duong)
                return tk
            loi.append(f"{duong}: {_lay(r, 'message') or r}")
        except Exception as e:
            loi.append(f"{duong}: {e}")
    _TT["loi"] = " | ".join(map(str, loi))[:300]
    _TT["tam_tat"] = time.time() + 600
    raise RuntimeError("SSI không cấp mã truy cập: " + _TT["loi"])


def _trang(ten_api: str, tham_so: dict, kich_thuoc: int = 1000) -> list[dict]:
    """Gọi 1 API dữ liệu, lấy hết các trang."""
    tk, ra, trang = token(), [], 1
    while True:
        q = dict(tham_so, pageIndex=trang, pageSize=kich_thuoc, ascending="true")
        time.sleep(0.25)                                  # giới hạn tần suất gọi của SSI
        r = _goi(GOC + _TT["duong"] + ten_api + "?" + urllib.parse.urlencode(q), token=tk)
        if str(_lay(r, "status")) not in ("200", "Success", "None") and not _lay(r, "data"):
            raise RuntimeError(f"SSI {ten_api}: {_lay(r, 'message') or r}"[:200])
        ds = _lay(r, "data") or []
        ra += ds
        tong = _lay(r, "totalRecord")
        if not ds or len(ds) < kich_thuoc or (tong and len(ra) >= int(tong)):
            return ra
        trang += 1


def _so(x):
    try:
        return float(str(x).replace(",", ""))
    except Exception:
        return float("nan")


def _bang(ds: list[dict], co_gio: bool) -> pd.DataFrame:
    hang = []
    for x in ds:
        ngay = _lay(x, "TradingDate")
        gio = _lay(x, "Time") if co_gio else None
        try:
            t = dt.datetime.strptime(f"{ngay} {gio}" if gio else str(ngay), "%d/%m/%Y %H:%M:%S" if gio else "%d/%m/%Y")
        except Exception:
            continue
        hang.append((t, _so(_lay(x, "Open")), _so(_lay(x, "High")), _so(_lay(x, "Low")), _so(_lay(x, "Close")),
                     _so(_lay(x, "Volume"))))
    df = pd.DataFrame(hang, columns=["t", "open", "high", "low", "close", "volume"]).dropna(subset=["close"])
    df = df.set_index("t").sort_index()
    return df[~df.index.duplicated(keep="last")]


def tai(ma: str, khung: str = "D", so_nam: int = 6) -> pd.DataFrame:
    """Nến cổ phiếu VN từ SSI. khung: D (ngày) hoặc 1H / 15m (trong ngày, dựng từ nến 1 phút – chỉ vài tháng gần)."""
    ma = ma.upper()
    nay = dt.date.today()
    if khung == "D":
        ds = []
        for nam in range(so_nam, 0, -1):                # từng năm một (tránh giới hạn độ dài mỗi lần gọi)
            a, b = nay - dt.timedelta(days=365 * nam), nay - dt.timedelta(days=365 * (nam - 1))
            ds += _trang("DailyOhlc", {"symbol": ma, "fromDate": a.strftime("%d/%m/%Y"), "toDate": b.strftime("%d/%m/%Y")})
        df = _bang(ds, False)
    elif khung in ("1H", "15m", "4H"):
        ds = []
        for tuan in range(12, 0, -1):                   # ~3 tháng, từng tuần
            a, b = nay - dt.timedelta(days=7 * tuan), nay - dt.timedelta(days=7 * (tuan - 1))
            ds += _trang("IntradayOhlc", {"symbol": ma, "fromDate": a.strftime("%d/%m/%Y"),
                                          "toDate": b.strftime("%d/%m/%Y"), "resollution": 1})   # SSI viết "resollution"
        m1 = _bang(ds, True)
        quy = {"1H": "60min", "15m": "15min", "4H": "240min"}[khung]
        df = m1.resample(quy, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna(subset=["close"])
    else:
        raise ValueError(f"SSI chưa hỗ trợ khung {khung}")
    if df.empty:
        raise RuntimeError(f"SSI không có dữ liệu {ma} khung {khung}")
    if khung == "D" and df["close"].median() < 500:     # một số API trả giá nghìn đồng → đổi sang đồng
        df[["open", "high", "low", "close"]] *= 1000
    return df


def thu() -> str:
    """Kiểm tra kết nối (in ra vài nến FPT)."""
    if not co_ssi():
        return "Chưa có key: tạo file co_phieu/ssi_key.txt (dòng 1 ConsumerID, dòng 2 ConsumerSecret)."
    df = tai("FPT", "D", so_nam=1)
    return f"Kết nối SSI OK (đường dẫn {_TT['duong']}). FPT {len(df)} phiên, cuối: {df.index[-1]:%d/%m/%Y} giá {df['close'].iloc[-1]:,.0f}"
