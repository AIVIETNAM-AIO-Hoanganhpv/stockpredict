"""Tạo trang GreenView xem trên điện thoại: 1 file HTML nhúng sẵn dữ liệu nhiều mã (cổ phiếu VN + forex/vàng/coin).

    python co_phieu/tao_trang_dien_thoai.py <thư_mục_ra>          → <thư_mục_ra>/index.html

Thanh chọn ở đáy: Mã · Chiến lược (Cổ phiếu / BUY-SELL / chỉ giá) · Khung (Ngày, 4 giờ, 1 giờ, Tuần).
Dữ liệu cố định tại lúc tạo (không tự cập nhật). Forex/coin có thêm nến 1 giờ để xem khung 1g/4g.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))

from dudoan import du_lieu, fx_quet, greenview as G  # noqa: E402

VN = ["MSN", "FPT", "SSI", "MWG", "HPG", "VCB", "CTG", "GMD", "HCM", "VND", "DGW", "VHM"]
FX = fx_quet.DS_FX


def _vn(ma):
    df = du_lieu._vci(ma, "D", so_nen=9000)
    return G.goi_du_lieu(ma, df=df[df.index >= "2008-01-01"], qua_khu=False, so_nen=9000)


def _fx(ma):
    df = du_lieu.tai(ma, "D")
    g = {"ma": ma, "bars": G.nen(df[df.index >= "2010-01-01"]), "luc": dt.datetime.now().strftime("%d/%m/%Y %H:%M")}
    for k, ten in (("1H", "bars_1h"), ("4H", "bars_4h")):    # nến giờ riêng (Yahoo cho 1H ~2 tháng, 4H ~1 năm)
        try:
            g[ten] = G.nen(du_lieu.tai(ma, k))
        except Exception:
            pass
    return g


THANH = """<style>@media (max-width: 900px) {{ #bottomPanel {{ height: 24% !important; }} .bp-head > b, .bp-head > svg {{ display: none; }} }}</style>
<div id="dt-bar" style="position:fixed;left:0;right:0;bottom:0;z-index:99999;display:flex;gap:6px;padding:8px;background:#131722ee;border-top:1px solid #2a2e39;font:14px system-ui">
 <select id="dt-ma" style="flex:1;min-width:0;padding:8px;border-radius:8px;background:#1e222d;color:#fff;border:1px solid #363a45">{chon}</select>
 <select id="dt-cl" style="flex:1;min-width:0;padding:8px;border-radius:8px;background:#1e222d;color:#fff;border:1px solid #363a45">
  <option value="st_daihan">Cổ phiếu</option><option value="st_fx_ls">BUY/SELL</option><option value="">Chỉ giá</option></select>
 <select id="dt-tf" style="flex:1;min-width:0;padding:8px;border-radius:8px;background:#1e222d;color:#fff;border:1px solid #363a45">
  <option value="1D">Ngày</option><option value="4h">4 giờ</option><option value="1h">1 giờ</option><option value="1W">Tuần</option></select>
</div>
<script>
(function () {{
  const VN = {vn};
  async function mo() {{
    const ma = document.getElementById('dt-ma').value, cl = document.getElementById('dt-cl').value;
    let tf = document.getElementById('dt-tf').value;
    if (VN.includes(ma) && (tf === '1h' || tf === '4h')) {{ tf = '1D'; document.getElementById('dt-tf').value = '1D'; }}
    await App.loadSymbol('SP', ma, tf);
    App.chart.inds = App.chart.inds.filter(x => !String(x.id).startsWith('st_') && !['sp_plan', 'ma', 'macd', 'stoch', 'dmi', 'sp_dong_pha', 'volume'].includes(x.id));
    if (VN.includes(ma) && !App.chart.inds.some(x => x.id === 'sp_pha')) App.chart.addIndicator('sp_pha');
    if (!VN.includes(ma)) App.chart.inds = App.chart.inds.filter(x => x.id !== 'sp_pha');
    if (cl) App.chart.addIndicator(cl);
    setTimeout(() => {{ const t = document.querySelector('#legend [data-tog]'); if (t && t.textContent.includes('Thu gọn')) t.click(); }}, 300);
    const D = App.chart.D, rg = () => App.chart.api.timeScale().setVisibleLogicalRange({{ from: Math.max(0, D.n - 500), to: D.n + 5 }});
    rg(); setTimeout(rg, 600); setTimeout(rg, 1500);
  }}
  document.getElementById('dt-ma').onchange = () => {{ const ma = document.getElementById('dt-ma').value;
    document.getElementById('dt-cl').value = VN.includes(ma) ? 'st_daihan' : 'st_fx_ls'; mo(); }};
  document.getElementById('dt-cl').onchange = mo; document.getElementById('dt-tf').onchange = mo;
  const cho = setInterval(() => {{ if (window.App && App.chart && App.chart.D && App.chart.D.n) {{ clearInterval(cho); setTimeout(mo, 800); }} }}, 300);
}})();
</script>"""


def tao(thu_muc: Path, vn=VN, fx=FX) -> Path:
    with ThreadPoolExecutor(4) as ex:
        goi_vn = list(ex.map(_vn, vn))
        goi_fx = list(ex.map(_fx, fx))
    goi = goi_vn + goi_fx
    html = G.html_nhung(goi[0])
    them = json.dumps(goi[1:], ensure_ascii=False, default=str).replace("</", "<\\/")
    html = html.replace("<head>", "<head><script>window.GV_DATA_THEM=" + them + ";</script>", 1)
    chon = "".join(f"<option>{g['ma']}</option>" for g in goi)
    html = html.replace("</body>", THANH.format(chon=chon, vn=json.dumps(list(vn))) + "</body>")
    thu_muc.mkdir(parents=True, exist_ok=True)
    f = thu_muc / "index.html"
    f.write_text(html, encoding="utf-8")
    return f


if __name__ == "__main__":
    f = tao(Path(sys.argv[1] if len(sys.argv) > 1 else "trang_dien_thoai"))
    print(f, f"{f.stat().st_size // 1024} KB")
