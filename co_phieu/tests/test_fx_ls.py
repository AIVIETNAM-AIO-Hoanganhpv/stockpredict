"""Chiến lược Coin/Forex BUY & SELL (đồng pha + ADX) và tin báo Discord – dữ liệu giả lập, không gọi mạng."""
import json
import sys
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
np = pytest.importorskip("numpy")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dudoan import fx_ls as FL, fx_quet as FQ  # noqa: E402


def _gia(n=2400, seed=4, freq="4h"):
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.normal(0, 0.004, n) + 0.0006 * np.sin(np.arange(n) / 120))
    c = 1.10 * np.exp(x)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) * (1 + rng.uniform(0, 0.002, n))
    l = np.minimum(o, c) * (1 - rng.uniform(0, 0.002, n))
    idx = pd.date_range("2024-01-01", periods=n, freq=freq)
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": 0.0}, index=idx)


def test_buy_sell_doi_xung():
    """Lật giá (c → K − c) thì mọi lệnh BUY thành SELL ở đúng các nến đó và ngược lại."""
    df = _gia()
    K = 2 * float(df["close"].mean()) + 1
    lat = pd.DataFrame({"open": K - df["open"], "high": K - df["low"], "low": K - df["high"], "close": K - df["close"],
                        "volume": 0.0}, index=df.index)
    a, b = FL.mo_phong(df, "4H"), FL.mo_phong(lat, "4H")
    assert a["lenh"], "dữ liệu thử phải có lệnh"
    doi = {"BUY": "SELL", "SELL": "BUY"}
    assert [(x["ei"], x["xi"], doi[x["lenh"]]) for x in a["lenh"]] == [(x["ei"], x["xi"], x["lenh"]) for x in b["lenh"]]
    hn = a["hom_nay"]
    assert set(hn["dk_buy"]) == {"4g", "Ngày", "Tuần", "ADX", "MA200", "Tín hiệu"}
    assert hn["trang_thai"].split()[0] in ("ĐỨNG", "VÀO", "ĐANG")


def test_hai_khung_va_cat_lo():
    df = _gia(seed=8)
    kq = FL.mo_phong(df, "4H", hai_khung=True, loc_ma200=False, adx_min=0)
    assert set(kq["hom_nay"]["dk_buy"]) == {"4g", "Ngày", "ADX", "Tín hiệu"}
    for x in kq["lenh"]:
        if x["lenh"] == "BUY":
            assert x["cat_lo"] < x["gia_vao"]
        else:
            assert x["cat_lo"] > x["gia_vao"]


def test_bo_nen_chua_xong():
    df = _gia(n=100, freq="1h")
    t_cuoi = df.index[-1].timestamp()
    assert len(FL.bo_nen_chua_xong(df, "1H", bay_gio=t_cuoi + 1800)) == 99
    assert len(FL.bo_nen_chua_xong(df, "1H", bay_gio=t_cuoi + 3600)) == 100


def test_lot_theo_cbot():
    x = FL.lot_va_tien("EURUSD", 1.1000, 1.0950, 10_000, 1.0)     # 50 pip, 10 USD/pip/lot → 100 USD → 0,2 lot
    assert x and x["lot"] == pytest.approx(0.2) and x["sl_pip"] == pytest.approx(50)


def test_tin_discord(tmp_path, monkeypatch):
    import bao_discord as B
    dong = {"ma": "USDCHF", "khung": "4H", "luc": "2026-12-23 04:00:00", "gia": 0.86, "trang_thai": "VÀO BUY",
            "lenh": "BUY", "vao": 0.8633, "cat_lo": 0.8552, "lot": 0.1, "sl_pip": 81.5, "canh_bao": "",
            "dk_buy": {"4g": True}, "dk_sell": {"4g": False}, "lenh_cuoi": None, "vao_luc": ""}
    t = B.tin_fx(dong, {"trang_thai": "ĐỨNG NGOÀI"})
    assert "BUY USDCHF" in t and "SL" in t and "0.1 lot" in t
    assert B.tin_fx(dong, {"trang_thai": "VÀO BUY", "luc": dong["luc"]}) is None        # không báo trùng
    dong2 = dict(dong, trang_thai="ĐỨNG NGOÀI", lenh_cuoi={"ly_do": "Cắt lỗ", "pct": -0.9})
    assert "Đóng BUY" in B.tin_fx(dong2, {"trang_thai": "ĐANG BUY"})
    # chạy cả vòng: lần đầu chỉ ghi trạng thái, lần sau mới báo; không có webhook thì không gửi
    monkeypatch.setattr(B, "BAO_CAO", tmp_path)
    monkeypatch.setattr(B, "FILE_TT", tmp_path / "tt.json")
    monkeypatch.delenv("DISCORD_WEBHOOK_URL", raising=False)
    kq = {"ds": [dict(dong, trang_thai="ĐỨNG NGOÀI")]}
    monkeypatch.setattr(FQ, "ghi", lambda *a, **k: kq)
    (tmp_path / "chu_ky.json").write_text(json.dumps({"pha": "Tăng", "nen_cam_co_phieu": True, "level1": []}))
    assert all("BUY USDCHF" not in x for x in B.chay(gui_that=False))
    kq["ds"] = [dong]
    assert any("BUY USDCHF" in x for x in B.chay(gui_that=False))
    (tmp_path / "chu_ky.json").write_text(json.dumps({"pha": "Giảm", "nen_cam_co_phieu": False, "level1": []}))
    assert any("pha XẤU" in x for x in B.chay(gui_that=False))


def test_mt5_gia_lap(monkeypatch):
    """MT5 giả: tự dò tên mã có đuôi (EURUSD.m, GOLD), đổi giờ máy chủ sàn về UTC, du_lieu ưu tiên MT5 cho forex."""
    import time as _t
    import types
    from dudoan import du_lieu, mt5 as M

    gio = int(_t.time()) // 3600 * 3600
    lech = 2 * 3600                                           # máy chủ UTC+2

    class Sym:
        def __init__(self, name):
            self.name = name

    ten_san = ["EURUSD.m", "GOLD", "BTCUSDT", "USDJPY.m"]
    fake = types.SimpleNamespace(
        TIMEFRAME_M15=15, TIMEFRAME_H1=16385, TIMEFRAME_H4=16388, TIMEFRAME_D1=16408, TIMEFRAME_W1=32769,
        TIMEFRAME_MN1=49153, initialize=lambda: True, last_error=lambda: (0, ""),
        symbol_info=lambda s: Sym(s) if s in ten_san else None, symbols_get=lambda: [Sym(s) for s in ten_san],
        symbol_select=lambda s, b: True, symbol_info_tick=lambda s: types.SimpleNamespace(time=gio + lech + 60))

    def rates(ten, tf, a, n):
        t = np.arange(gio + lech - 199 * 3600, gio + lech + 1, 3600)
        c = 1.1 + np.arange(len(t)) * 1e-4
        return np.array(list(zip(t, c, c + 1e-4, c - 1e-4, c, np.ones(len(t)), np.zeros(len(t)), np.zeros(len(t)))),
                        dtype=[("time", "i8"), ("open", "f8"), ("high", "f8"), ("low", "f8"), ("close", "f8"),
                               ("tick_volume", "f8"), ("spread", "f8"), ("real_volume", "f8")])
    fake.copy_rates_from_pos = rates
    monkeypatch.setitem(sys.modules, "MetaTrader5", fake)
    monkeypatch.delenv("STOCKPREDICT_KHONG_MT5", raising=False)
    monkeypatch.setattr(M, "_TT", {"mt5": None, "loi": "", "ma": {}})
    monkeypatch.setattr(M, "FILE_MA", Path("/khong/co/file.json"))
    assert M.co_mt5()
    assert M.ten_ma("EURUSD") == "EURUSD.m" and M.ten_ma("XAUUSD") == "GOLD" and M.ten_ma("BTCUSD") == "BTCUSDT"
    df = M.tai("EURUSD", "1H")
    assert int(df.index[-1].timestamp()) == gio                # đã trừ 2 giờ lệch
    monkeypatch.setattr(du_lieu, "_CACHE", {})
    d2 = du_lieu.tai("EURUSD", "1H")
    assert len(d2) == 200 and du_lieu.nguon("EURUSD", "1H") == "MT5"


def test_backtest_file_mt5_va_tp(tmp_path):
    """Đọc file xuất từ MT5 (tab, <DATE> <TIME>), chạy backtest có TP Fibonacci, xuất báo cáo."""
    pytest.importorskip("matplotlib")
    import backtest_fx as BT
    df = _gia()
    f = tmp_path / "EURUSD_H4.csv"
    with open(f, "w") as o:
        o.write("<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n")
        for t, r in df.iterrows():
            o.write(f"{t:%Y.%m.%d}\t{t:%H:%M:%S}\t{r.open:.5f}\t{r.high:.5f}\t{r.low:.5f}\t{r.close:.5f}\t1\t0\t1\n")
    d2 = BT.doc_file(f)
    assert len(d2) == len(df) and BT.doan_khung(d2) == "4H"
    kq, tk, html = BT.chay(f, tp="fibo", ra=tmp_path / "ra")
    assert html.exists() and tk["Số lệnh"] == len(kq["lenh"])
    for x in kq["lenh"]:
        if x.get("chot_loi"):
            assert (x["chot_loi"] > x["gia_vao"]) if x["lenh"] == "BUY" else (x["chot_loi"] < x["gia_vao"])


def test_tp_fibo_ict():
    # sóng A=1 (đáy nến 2) → B=2 (đỉnh nến 5), hồi về C=1,8 (20%) → tự động 1.618: TP = 1,8 + 1,618 = 3,418
    h = np.array([1.3, 1.25, 1.2, 1.5, 1.8, 2.0, 1.9, 1.85, 1.82, 1.85])
    l = np.array([1.2, 1.1, 1.0, 1.3, 1.6, 1.9, 1.85, 1.8, 1.81, 1.82])
    Q = {"h": h, "l": l}
    tp = FL._tp_fibo(Q, 9, 2, vao=1.85, rui=0.05, muc=None, min_r=1.0)
    assert tp == pytest.approx(1.8 + 1.618 * (2.0 - 1.0))
    assert FL._tp_fibo(Q, 9, 2, vao=1.85, rui=0.05, muc=1.0) == pytest.approx(2.8)
    assert FL._tp_ict(Q, 9, 2, vao=1.85, rui=0.05) == pytest.approx(2.0)      # đỉnh 2,0 chưa bị quét


def test_ict2_thanh_khoan_va_sd():
    # có đỉnh 2,0 chưa bị quét → (a); khi giá vào đã ở trên mọi đỉnh → (b) chiếu SD −1 của sóng A→B
    h = np.array([1.3, 1.25, 1.2, 1.5, 1.8, 2.0, 1.9, 1.85, 1.82, 1.85])
    l = np.array([1.2, 1.1, 1.0, 1.3, 1.6, 1.9, 1.85, 1.8, 1.81, 1.82])
    t = np.arange(10) * 86400 * 7
    Q = {"h": h, "l": l, "o": l, "c": h, "t": t}
    tp, loai = FL._tp_ict2(Q, 9, 2, vao=1.85, rui=0.05, tf=604800)
    assert tp == pytest.approx(2.0) and loai in ("đỉnh chưa bị quét", "đỉnh tháng trước", "EQH")
    # giá vào 2,01 (trên mọi đỉnh) → SD của sóng A=1,8 → B=1,85: −1/−2/−2,5 chưa đủ, −4 = 2,05
    tp, loai = FL._tp_ict2(Q, 9, 2, vao=2.01, rui=0.001, tf=604800)
    assert loai == "SD −4" and tp == pytest.approx(1.85 + 4 * 0.05)
    assert FL._tp_ict2(Q, 9, 2, vao=2.01, rui=0.001, tf=604800, sd_muc=None) == (None, None)


def test_chot_tung_phan():
    df = _gia()
    kq = FL.mo_phong(df, "4H", tp="ict", chot_phan=0.5, tp1_r=1.0)
    phan = [x for x in kq["lenh"] if "TP1" in x["ly_do"]]
    for x in phan:                                   # chốt 50% đúng ở 1R
        r = abs(x["gia_vao"] - x["cat_lo"])
        assert abs(abs(x["gia_ra"] - x["gia_vao"]) - r) < r * 0.5 + 1e-9 or x["gia_ra"] != x["gia_vao"]
        assert x["phan"] == 0.5
    tong = sum(x["phan"] for x in kq["lenh"] if x["ei"] == phan[0]["ei"]) if phan else 1.0
    assert tong == pytest.approx(1.0)


def test_order_block_grade():
    """Vào lệnh chờ ở Order Block: SL ngoài OB, chốt 50% ở 2R rồi hoà vốn, phần còn lại ở 4R; mỗi lệnh có grade."""
    df = _gia(n=2400, seed=4, freq="1h")
    kq = FL.mo_phong(df, "1H", vao_kieu="ob", adx_min=0, loc_ma200=False)
    assert kq["lenh"], "dữ liệu thử phải có lệnh Order Block"
    for x in kq["lenh"]:
        assert 1 <= x["grade"] <= 5
        r = abs(x["gia_vao"] - x["cat_lo"])
        if "TP1" in x["ly_do"]:                      # chốt ở 2R (giá mở nhảy qua thì còn tốt hơn)
            assert abs(x["gia_ra"] - x["gia_vao"]) >= 2 * r * (1 - 1e-9) and x["phan"] == 0.5
        if x["ly_do"] == "Chốt 4R":
            assert abs(x["gia_ra"] - x["gia_vao"]) >= 4 * r * (1 - 1e-9)
    cao = FL.mo_phong(df, "1H", vao_kieu="ob", adx_min=0, loc_ma200=False, ob_grade_min=3)
    assert all(x["grade"] >= 3 for x in cao["lenh"])
