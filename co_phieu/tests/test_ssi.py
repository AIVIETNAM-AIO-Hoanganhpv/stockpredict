"""Nguồn giá SSI FastConnect – giả lập API (không gọi mạng, không cần key)."""
import sys
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dudoan import du_lieu, ssi  # noqa: E402


@pytest.fixture
def gia_lap(monkeypatch):
    monkeypatch.setenv("SSI_CONSUMER_ID", "id_thu")
    monkeypatch.setenv("SSI_CONSUMER_SECRET", "bi_mat_thu")
    monkeypatch.delenv("STOCKPREDICT_KHONG_SSI", raising=False)
    monkeypatch.setattr(ssi, "_TT", {"token": None, "het_han": 0.0, "duong": None, "loi": ""})
    monkeypatch.setattr(ssi.time, "sleep", lambda s: None)
    goi = []

    def fake(url, body=None, token=None, timeout=30):
        goi.append(url)
        if url.endswith("AccessToken"):
            assert body == {"consumerID": "id_thu", "consumerSecret": "bi_mat_thu"}
            if "api/v2" in url:                       # đường dẫn thứ nhất lỗi → phải thử đường dẫn thứ hai
                raise OSError("404")
            return {"status": 200, "data": {"accessToken": "tk123"}}
        assert token == "tk123"
        if "DailyOhlc" in url and "pageIndex=1" in url:
            return {"status": 200, "totalRecord": 2, "data": [
                {"Symbol": "FPT", "TradingDate": "02/12/2026", "Open": "95,000", "High": "96500", "Low": "94800",
                 "Close": "96000", "Volume": "1200000"},
                {"Symbol": "FPT", "TradingDate": "01/12/2026", "Open": "94000", "High": "95200", "Low": "93500",
                 "Close": "95000", "Volume": "1000000"}]}
        return {"status": 200, "data": []}
    monkeypatch.setattr(ssi, "_goi", fake)
    return goi


def test_ssi_doc_gia_ngay(gia_lap):
    df = ssi.tai("FPT", "D", so_nam=1)
    assert list(df.index.strftime("%d/%m/%Y")) == ["01/12/2026", "02/12/2026"]      # sắp xếp cũ → mới
    assert df["close"].iloc[-1] == 96000 and df["open"].iloc[-1] == 95000            # bỏ dấu phẩy nghìn
    assert ssi._TT["duong"] == "v2.0/Market/"


def test_du_lieu_uu_tien_ssi_va_quay_ve_vietcap(gia_lap, monkeypatch):
    monkeypatch.setattr(du_lieu, "_CACHE", {})
    monkeypatch.setattr(du_lieu, "phan_loai", lambda m: ("vn", m.upper()))
    monkeypatch.setattr(ssi, "tai", lambda ma, khung: pd.DataFrame(
        {"open": [1.0], "high": [1.0], "low": [1.0], "close": [1.0], "volume": [0.0]}, index=[pd.Timestamp("2026-12-01")]))
    du_lieu.tai("FPT", "D")
    assert du_lieu.nguon("FPT", "D") == "SSI"

    def loi(ma, khung):
        raise RuntimeError("SSI hỏng")
    monkeypatch.setattr(ssi, "tai", loi)
    monkeypatch.setattr(du_lieu, "_vci", lambda ma, khung, so_nen=1300: pd.DataFrame(
        {"open": [2.0], "high": [2.0], "low": [2.0], "close": [2.0], "volume": [0.0]}, index=[pd.Timestamp("2026-12-01")]))
    du_lieu._CACHE.clear()
    assert du_lieu.tai("HPG", "D")["close"].iloc[-1] == 2.0 and du_lieu.nguon("HPG", "D") == "Vietcap"


def test_khong_co_key(monkeypatch):
    monkeypatch.delenv("SSI_CONSUMER_ID", raising=False)
    monkeypatch.delenv("SSI_CONSUMER_SECRET", raising=False)
    monkeypatch.setattr(ssi, "FILE_KEY", Path("/khong/co/ssi_key.txt"))
    assert not ssi.co_ssi() and "Chưa có key" in ssi.thu()
