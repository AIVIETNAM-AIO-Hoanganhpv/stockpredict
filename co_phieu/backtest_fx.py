"""Backtest chiến lược Đồng pha + ADX (BUY & SELL) trên FILE DỮ LIỆU của bạn – cùng luật với bot MT5 DongPhaADX.

    python co_phieu/backtest_fx.py EURUSD_H4.csv --ma EURUSD --khung 4H [--tp fibo|ict|khong] [--ra thu_muc]

Đọc được: file xuất từ MT5 (Ctrl+U → Bars → Export, cột <DATE> <TIME> <OPEN>…), TradingView, Dukascopy,
CSV/Excel bất kỳ có cột ngày (giờ), open, high, low, close. Khung tự đoán nếu không ghi.
Kết quả: báo cáo HTML (đường vốn, thống kê kiểu MT5, danh sách lệnh) + Excel trong thư mục --ra.
"""
from __future__ import annotations

import argparse
import base64
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))

from dudoan import fx_ls as FL  # noqa: E402

TEN_COT = {"open": ("open", "<open>", "o", "mở", "giá mở"), "high": ("high", "<high>", "h", "cao"),
           "low": ("low", "<low>", "l", "thấp"), "close": ("close", "<close>", "c", "đóng", "price", "last")}


def doc_file(duong_dan: str | Path) -> pd.DataFrame:
    """Đọc nến từ CSV/TXT/Excel (MT5, TradingView, Dukascopy…) → DataFrame index thời gian, cột open/high/low/close."""
    p = Path(duong_dan)
    if p.suffix.lower() in (".xlsx", ".xls"):
        raw = pd.read_excel(p)
    else:
        raw = pd.read_csv(p, sep=None, engine="python", encoding_errors="ignore")
        if raw.shape[1] == 1:                                  # MT5 đôi khi xuất cách nhau bởi tab mà sniff hỏng
            raw = pd.read_csv(p, sep="\t", encoding_errors="ignore")
    cot = {c: str(c).strip().lower() for c in raw.columns}
    raw = raw.rename(columns=cot)
    chon = {}
    for chuan, ten in TEN_COT.items():
        for c in raw.columns:
            if c in ten or c.strip("<>") in ten:
                chon[chuan] = c
                break
    if len(chon) < 4:
        raise ValueError(f"Không tìm thấy đủ cột open/high/low/close (có: {list(raw.columns)})")
    c_ngay = next((c for c in raw.columns if c.strip("<>") in ("date", "ngày", "time", "datetime", "gmt time",
                                                                "local time", "timestamp", "thời gian")), None)
    c_gio = next((c for c in raw.columns if c.strip("<>") == "time" and c != c_ngay), None)
    if c_ngay is None:
        raise ValueError("Không tìm thấy cột ngày/giờ")
    s = raw[c_ngay].astype(str)
    if c_gio is not None:
        s = s + " " + raw[c_gio].astype(str)
    if pd.api.types.is_numeric_dtype(raw[c_ngay]) and raw[c_ngay].min() > 1e9:      # thời gian dạng số giây/ms
        don_vi = "ms" if raw[c_ngay].min() > 1e12 else "s"
        idx = pd.to_datetime(raw[c_ngay], unit=don_vi)
    else:
        idx = pd.to_datetime(s.str.replace(".", "-", regex=False).str.replace(" GMT", "", regex=False),
                             errors="coerce", dayfirst=False)
        if idx.isna().mean() > 0.2:
            idx = pd.to_datetime(s, errors="coerce", dayfirst=True)
    if getattr(idx.dt, "tz", None) is not None:
        idx = idx.dt.tz_convert("UTC").dt.tz_localize(None)
    df = pd.DataFrame({k: pd.to_numeric(raw[v], errors="coerce") for k, v in chon.items()})
    df.index = pd.DatetimeIndex(idx)
    df["volume"] = 0.0
    df = df[~df.index.isna()].dropna().sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df[(df["high"] >= df["low"]) & (df["close"] > 0)]


def doan_khung(df: pd.DataFrame) -> str:
    giay = pd.Series(df.index).diff().dt.total_seconds().median()
    for k, s in FL.KHUNG_GIAY.items():
        if abs(giay - s) <= s * 0.2:
            return k
    if 5 * 86400 <= giay <= 8 * 86400:
        return "W"
    raise ValueError(f"Không đoán được khung (khoảng cách nến ~{giay:.0f} giây); ghi rõ --khung")


def thong_ke(kq: dict, von: float) -> dict:
    ds = [x for x in kq["lenh"]]
    gop = {}                                            # 1 lệnh = mọi lần đóng (kể cả chốt từng phần) cùng điểm vào
    for x in ds:
        gop.setdefault(x["ei"], []).append(x)
    pnl = np.array([x["pnl"] for x in ds]) if ds else np.array([])
    von_cuoi = von + pnl.sum()
    eq = von + np.cumsum(pnl) if len(pnl) else np.array([von])
    dinh = np.maximum.accumulate(np.r_[von, eq])
    sut = ((dinh - np.r_[von, eq]) / dinh).max() * 100
    lenh = list(gop.values())
    pl = np.array([sum(y["pnl"] for y in g) for g in lenh]) if lenh else np.array([])
    lai, lo = pl[pl > 0], pl[pl <= 0]
    return {"Số lệnh": len(lenh), "BUY": sum(g[0]["lenh"] == "BUY" for g in lenh),
            "SELL": sum(g[0]["lenh"] == "SELL" for g in lenh),
            "Tỉ lệ thắng (%)": round(len(lai) / len(lenh) * 100, 1) if lenh else 0,
            "Lãi ròng ($)": round(pnl.sum(), 2), "Lãi ròng (%)": round((von_cuoi / von - 1) * 100, 2),
            "Hệ số lợi nhuận": round(lai.sum() / -lo.sum(), 2) if lo.sum() < 0 else None,
            "Sụt giảm tối đa (%, theo lệnh đóng)": round(sut, 2),
            "Lệnh lãi TB ($)": round(lai.mean(), 2) if len(lai) else 0, "Lệnh lỗ TB ($)": round(lo.mean(), 2) if len(lo) else 0,
            "Chốt lời / Cắt lỗ / Tín hiệu": f"{sum('Chốt lời' in x['ly_do'] for x in ds)} / {sum(x['ly_do'] == 'Cắt lỗ' for x in ds)} / "
                                            f"{sum(x['ly_do'] not in ('Cắt lỗ', 'Đang mở') and 'Chốt lời' not in x['ly_do'] for x in ds)}"}


def bao_cao(df, ma, khung, kq, tk, von, ra: Path, ten_tp: str) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ra.mkdir(parents=True, exist_ok=True)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 7), gridspec_kw={"height_ratios": [2, 1]}, sharex=True)
    a1.plot(df.index, df["close"], color="#555", lw=0.8)
    for x in kq["lenh"]:
        mau = "#089981" if x["pct"] >= 0 else "#f23645"
        a1.plot([x["vao_luc"], x["ra_luc"]], [x["gia_vao"], x["gia_ra"]], color=mau, lw=2)
        a1.scatter([x["vao_luc"]], [x["gia_vao"]], marker="^" if x["lenh"] == "BUY" else "v",
                   color="#2962ff" if x["lenh"] == "BUY" else "#e91e63", s=40, zorder=3)
    a1.set_title(f"{ma} {khung} – Đồng pha + ADX, TP {ten_tp} · {tk['Số lệnh']} lệnh · lãi {tk['Lãi ròng (%)']}% · "
                 f"sụt {tk['Sụt giảm tối đa (%, theo lệnh đóng)']}%")
    eq = [von] + list(von + np.cumsum([x["pnl"] for x in kq["lenh"]]))
    t = [df.index[0]] + [x["ra_luc"] for x in kq["lenh"]]
    a2.step(t, eq, where="post", color="#2962ff")
    a2.set_ylabel("Vốn ($)")
    a2.grid(alpha=0.3); a1.grid(alpha=0.3)
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=110); fig.savefig(ra / f"{ma}_{khung}.png", dpi=110)
    plt.close(fig)
    bang = pd.DataFrame([{"Lệnh": x["lenh"], "Vào lúc": x["vao_luc"], "Giá vào": x["gia_vao"], "SL": x["cat_lo"],
                          "TP": x.get("chot_loi"), "Ra lúc": x["ra_luc"], "Giá ra": x["gia_ra"], "Lý do": x["ly_do"],
                          "%": round(x["pct"], 2), "Lãi/lỗ ($)": round(x["pnl"], 2), "Grade": x.get("grade"),
                          "Điểm cộng": x.get("diem", "")} for x in kq["lenh"]])
    with pd.ExcelWriter(ra / f"{ma}_{khung}.xlsx") as w:
        pd.DataFrame([tk]).T.rename(columns={0: "Giá trị"}).to_excel(w, sheet_name="Tổng quan")
        bang.to_excel(w, sheet_name="Danh sách lệnh", index=False)
    html = (f"<html><head><meta charset='utf-8'><title>Backtest {ma} {khung}</title></head><body style='font-family:sans-serif'>"
            f"<h2>Backtest {ma} {khung} – Đồng pha + ADX (BUY &amp; SELL), TP {ten_tp}</h2>"
            f"<p>Dữ liệu: {df.index[0]:%d/%m/%Y} → {df.index[-1]:%d/%m/%Y} ({len(df)} nến) · vốn {von:,.0f} USD · "
            f"rủi ro 1%/lệnh · phí 0,03%/chiều.</p>"
            + pd.DataFrame([tk]).T.rename(columns={0: ""}).to_html()
            + f"<img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}' style='max-width:100%'>"
            + "<h3>Danh sách lệnh</h3>" + bang.to_html(index=False)
            + "<p>⚠ Mô phỏng bằng Python (không phải Strategy Tester của MT5); kiểm định trước đây chưa thấy lợi thế.</p>"
            "</body></html>")
    f = ra / f"{ma}_{khung}.html"
    f.write_text(html, encoding="utf-8")
    return f


def chay(duong_dan, ma=None, khung=None, tp="fibo", ra="ket_qua_backtest", von=10_000, file_lon=None, **kw):
    df = doc_file(duong_dan)
    khung = khung or doan_khung(df)
    ma = (ma or Path(duong_dan).stem.split("_")[0]).upper()
    lon = [doc_file(f) if f else None for f in (file_lon or [])]
    kq = FL.mo_phong(df, khung, tp=tp, von=von, lon_ngoai=lon, **kw)
    tk = thong_ke(kq, von)
    f = bao_cao(df, ma, khung, kq, tk, von, Path(ra), {"fibo": "Fibonacci", "ict": "ICT", "khong": "không"}[tp])
    return kq, tk, f


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Backtest Đồng pha + ADX trên file dữ liệu của bạn")
    ap.add_argument("file")
    ap.add_argument("--ma")
    ap.add_argument("--khung", choices=list(FL.KHUNG_GIAY))
    ap.add_argument("--tp", choices=["fibo", "ict", "khong"], default="fibo")
    ap.add_argument("--khung-tp", choices=["lenh", "lon"], default="lenh")
    ap.add_argument("--ra", default="ket_qua_backtest")
    ap.add_argument("--file-lon", nargs="*", help="file khung lớn kế tiếp (và khung lớn nữa) nếu có lịch sử dài hơn")
    ap.add_argument("--vao", choices=["tin_hieu", "ob"], default="tin_hieu", help="ob = vào lệnh chờ ở Order Block")
    ap.add_argument("--grade-min", type=int, default=1, help="Order Block: grade tối thiểu (1–5)")
    a = ap.parse_args()
    kq, tk, f = chay(a.file, a.ma, a.khung, a.tp, a.ra, file_lon=a.file_lon, khung_tp=a.khung_tp,
                     vao_kieu=a.vao, ob_grade_min=a.grade_min)
    for k, v in tk.items():
        print(f"{k}: {v}")
    print("Báo cáo:", f)
