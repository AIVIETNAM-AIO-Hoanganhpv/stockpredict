"""Báo tín hiệu về Discord (chạy bởi GitHub Actions mỗi giờ).

Cần secret DISCORD_WEBHOOK_URL (Discord: Cài đặt kênh → Tích hợp → Webhook → Sao chép URL; GitHub: Settings →
Secrets and variables → Actions → New repository secret). Không có secret thì chỉ quét và ghi file, không gửi.

Gửi khi:
  • Forex / vàng / coin có lệnh BUY hoặc SELL MỚI, hoặc lệnh đang mở được đóng (khung 1H, 4H, D, W);
  • pha thị trường VN đổi tốt ↔ xấu (theo bao_cao/chu_ky.json của bản quét cuối ngày);
  • cổ phiếu VN có tín hiệu LEVEL 1 mới (khung tuần/tháng, từ bản quét cuối ngày);
  • tóm tắt mỗi ngày (1 tin, sau 16h30 giờ VN).
Trạng thái lần gửi trước lưu ở bao_cao/discord_trang_thai.json để không báo trùng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))

from dudoan import fx_quet as FQ  # noqa: E402

BAO_CAO = GOC / "bao_cao"
FILE_TT = BAO_CAO / "discord_trang_thai.json"
GIO_VN = dt.timezone(dt.timedelta(hours=7))
CANH_BAO = ("⚠ Chỉ để tham khảo: kiểm định chưa thấy lợi thế cho tín hiệu từng mã/forex; chỉ lọc pha thị trường "
            "VN có lợi thế (+11%/năm 2000–2026).")


def webhook() -> str:
    """Địa chỉ webhook: biến môi trường DISCORD_WEBHOOK_URL (GitHub) hoặc file co_phieu/discord_webhook.txt (máy nhà)."""
    u = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    f = GOC / "discord_webhook.txt"
    if not u and f.exists():
        u = f.read_text(encoding="utf-8").strip()
    return u if u.startswith("https://") else ""


def gui(url: str, noi_dung: str) -> None:
    """Gửi 1 tin (Discord giới hạn 2000 ký tự → tự chia)."""
    phan, cur = [], ""
    for dong in noi_dung.split("\n"):
        if len(cur) + len(dong) + 1 > 1900:
            phan.append(cur)
            cur = ""
        cur += dong + "\n"
    if cur.strip():
        phan.append(cur)
    for p in phan:
        req = urllib.request.Request(url, data=json.dumps({"content": p}).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "StockPredict"})
        for lan in range(3):
            try:
                urllib.request.urlopen(req, timeout=20).read()
                break
            except urllib.error.HTTPError as e:
                if e.code == 429 and lan < 2:
                    time.sleep(3)
                    continue
                raise
        time.sleep(1)


def so(x, ma: str = "") -> str:
    if x is None:
        return "–"
    nd = 3 if "JPY" in ma else (2 if x > 50 else 5)
    return f"{x:,.{nd}f}"


def tin_fx(moi: dict, cu: dict | None) -> str | None:
    ma, k = moi["ma"], moi["khung"]
    ten = FQ.FL.TEN_KHUNG.get(k, k)
    tt, tt_cu = moi.get("trang_thai", ""), (cu or {}).get("trang_thai", "")
    if tt.startswith("VÀO") and not (tt_cu.startswith("VÀO") and (cu or {}).get("luc") == moi.get("luc")):
        mui = "🟢" if moi["lenh"] == "BUY" else "🔴"
        dong = (f"{mui} **{moi['lenh']} {ma}** · khung {ten}\nVào ~{so(moi['vao'], ma)} (giá mở nến tới) · "
                f"SL {so(moi['cat_lo'], ma)}")
        if moi.get("sl_pip"):
            dong += f" ({moi['sl_pip']:.1f} pip)"
        if moi.get("lot"):
            dong += f" · {moi['lot']} lot (rủi ro 1% / 10.000 USD)"
        if moi.get("canh_bao"):
            dong += f"\n⚠ {moi['canh_bao']}"
        return dong + "\nThoát: tín hiệu MACD+Sto ngược chiều ở khung lớn kế tiếp, hoặc chạm SL."
    if tt_cu.startswith("ĐANG") and not tt.startswith("ĐANG"):
        lc = moi.get("lenh_cuoi") or {}
        return (f"⚪ **Đóng {tt_cu.replace('ĐANG ', '')} {ma}** · khung {ten}: {lc.get('ly_do', '')} "
                f"({lc.get('pct', 0):+.2f}%)")
    return None


def tom_tat(fx: list[dict], ck: dict) -> str:
    dong = [f"📊 **Tóm tắt {dt.datetime.now(GIO_VN):%d/%m/%Y}**"]
    if ck:
        dong.append(f"Thị trường VN: pha **{ck.get('pha')}** → {'được cầm cổ phiếu' if ck.get('nen_cam_co_phieu') else 'nên giữ tiền mặt'}")
    co = [x for x in fx if x.get("trang_thai", "").startswith(("VÀO", "ĐANG"))]
    if co:
        dong.append("Forex/vàng/coin đang có lệnh:")
        for x in co:
            dong.append(f"• {x['ma']} {FQ.FL.TEN_KHUNG.get(x['khung'], x['khung'])}: {x['trang_thai']}"
                        + (f" từ {x['vao_luc'][:16]}" if x.get("vao_luc") else "") + f", SL {so(x.get('cat_lo'), x['ma'])}")
    else:
        dong.append("Forex/vàng/coin: chưa có lệnh nào (đứng ngoài).")
    l1 = [x for x in (ck or {}).get("level1", []) if x.get("Khung") in ("W", "M")]
    if l1:
        dong.append("Cổ phiếu VN (LEVEL 1, tuần/tháng): " + ", ".join(f"{x['Mã']} {x['Tín hiệu'].split(' (')[0]}" for x in l1[:15]))
    dong.append(CANH_BAO)
    return "\n".join(dong)


def chay(gui_that: bool = True, khung=None) -> list[str]:
    url = webhook()
    tt = json.loads(FILE_TT.read_text(encoding="utf-8")) if FILE_TT.exists() else {}
    tin = []
    # 1) Forex / vàng / coin
    kq = FQ.ghi(BAO_CAO, khung=khung)
    fx_cu = tt.get("fx", {})
    fx_moi = {}
    for x in kq["ds"]:
        if x.get("loi"):
            continue
        key = f"{x['ma']}|{x['khung']}"
        fx_moi[key] = {"trang_thai": x.get("trang_thai"), "lenh": x.get("lenh"),
                       "luc": x.get("luc") if str(x.get("trang_thai", "")).startswith("VÀO") else None}
        if fx_cu:                                   # lần đầu chỉ ghi trạng thái, không báo dồn
            t = tin_fx(x, fx_cu.get(key))
            if t:
                tin.append(t)
    tt["fx"] = {**fx_cu, **fx_moi}
    # 2) Pha thị trường VN + LEVEL 1 (bản quét cuối ngày)
    try:
        ck = json.loads((BAO_CAO / "chu_ky.json").read_text(encoding="utf-8"))
    except Exception:
        ck = {}
    if ck:
        tot = bool(ck.get("nen_cam_co_phieu"))
        if "pha_tot" in tt and tt["pha_tot"] != tot:
            tin.append(("🟩 **Thị trường VN chuyển sang pha TỐT** (" if tot else "🟥 **Thị trường VN chuyển sang pha XẤU** (")
                       + f"{ck.get('pha')}) → " + ("được cầm cổ phiếu." if tot else "nên bán bớt / giữ tiền mặt."))
        tt["pha_tot"] = tot
        l1 = [x for x in ck.get("level1", []) if x.get("Khung") in ("W", "M")]
        da = set(tt.get("level1", []))
        moi = [x for x in l1 if f"{x['Mã']}|{x['Khung']}|{x['Tín hiệu']}" not in da]
        if moi and "level1" in tt:
            dong = [f"🇻🇳 **Cổ phiếu VN – tín hiệu LEVEL 1 mới ({ck.get('ngay')})**"]
            for x in moi[:20]:
                dong.append(f"• {x['Mã']} ({'tuần' if x['Khung'] == 'W' else 'tháng'}): {x['Tín hiệu']} · giá {x['Giá']:,.0f}"
                            + (f" · cắt lỗ {x['Cắt lỗ']:,.0f}" if x.get("Cắt lỗ") else ""))
            tin.append("\n".join(dong))
        tt["level1"] = [f"{x['Mã']}|{x['Khung']}|{x['Tín hiệu']}" for x in l1]
    # 3) Tóm tắt mỗi ngày (sau 16h30 giờ VN, 1 lần)
    bay_gio = dt.datetime.now(GIO_VN)
    if bay_gio.hour * 60 + bay_gio.minute >= 16 * 60 + 30 and tt.get("tom_tat") != bay_gio.strftime("%Y-%m-%d"):
        tin.append(tom_tat(kq["ds"], ck))
        tt["tom_tat"] = bay_gio.strftime("%Y-%m-%d")
    if tin and url and gui_that:
        from dudoan import du_lieu
        nguon = "MT5" if any(v == "MT5" for v in du_lieu.NGUON.values()) else "GitHub · Yahoo"
        gui(url, f"_[{nguon}]_\n" + "\n\n".join(tin)
            + ("" if any(CANH_BAO in t for t in tin) else "\n\n" + CANH_BAO))
    FILE_TT.write_text(json.dumps(tt, ensure_ascii=False, indent=1), encoding="utf-8")
    return tin


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Báo tín hiệu về Discord")
    ap.add_argument("--khong-gui", action="store_true", help="chỉ quét và in ra, không gửi")
    ap.add_argument("--thu", action="store_true", help="gửi 1 tin thử để kiểm tra webhook")
    a = ap.parse_args()
    if a.thu:
        u = webhook()
        if not u:
            sys.exit("Chưa có webhook: đặt DISCORD_WEBHOOK_URL hoặc dán URL vào co_phieu/discord_webhook.txt")
        gui(u, "✅ StockPredict đã kết nối Discord.")
        sys.exit(0)
    for t in chay(gui_that=not a.khong_gui):
        print(t, "\n")
    if not webhook():
        print("(Chưa có webhook Discord → không gửi)")
