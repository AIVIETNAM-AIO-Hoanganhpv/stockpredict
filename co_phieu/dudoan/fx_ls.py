"""Coin / Forex / vàng – chiến lược ĐỒNG PHA + ADX, BUY & SELL đối xứng, mọi khung (15m, 1H, 4H, D, W).

Bản Python của chiến lược GreenView `st_fx_ls` (greenview/src/js/stockpredict.js) – cùng luật, cùng cách tính
chỉ báo (SMA/EMA/RMA kiểu TradingView), để web app, bảng tín hiệu và tin báo Discord ra cùng kết quả với biểu đồ.

BUY khi: khung đang xem + 2 khung lớn kế tiếp cùng TĂNG (≥ 2/3: đỉnh/đáy cao dần, MACD > tín hiệu, Sto 13-13-5
%K > %D); ADX(14) khung lớn kế tiếp ≥ 25 với DI+ > DI−; giá đóng cửa ngày trên MA200 ngày; nến tăng + MACD+Sto
Mua1/Mua2 hoặc MA5 cắt lên MA10. SELL = đúng luật đó áp lên chuỗi giá ĐẢO DẤU. Cắt lỗ ở đáy/đỉnh gần nhất (tối đa
3 ATR); thoát khi khung lớn kế tiếp có tín hiệu MACD+Sto ngược chiều hoặc giá cắt MA200 ngày ngược hướng.
Kiểm định (co_phieu/nghien_cuu/ket_qua_fx_long_short.md): KHÔNG có lợi thế – chỉ để theo dõi.
"""
from __future__ import annotations

import math
import time

import numpy as np
import pandas as pd

KHUNG_GIAY = {"15m": 900, "1H": 3600, "4H": 14400, "D": 86400, "W": 604800}
THANG = [900, 3600, 14400, 86400, 604800, "M"]
TEN_KHUNG = {"15m": "15 phút", "1H": "1 giờ", "4H": "4 giờ", "D": "Ngày", "W": "Tuần"}
TEN_NGAN = ["15p", "1g", "4g", "Ngày", "Tuần", "Tháng"]
NAN = float("nan")


# ---------------- chỉ báo (giống ta.js) ----------------
def _sma(s, n):
    out = np.full(len(s), NAN)
    tong, dem = 0.0, 0
    for i, x in enumerate(s):
        if not math.isnan(x):
            tong += x
            dem += 1
        if i >= n:
            y = s[i - n]
            if not math.isnan(y):
                tong -= y
                dem -= 1
        if i >= n - 1 and dem == n:
            out[i] = tong / n
    return out


def _ema(s, n, alpha=None):
    a = alpha or 2 / (n + 1)
    out = np.full(len(s), NAN)
    prev, seed, dem = NAN, 0.0, 0
    for i, x in enumerate(s):
        if math.isnan(x):
            out[i] = prev
            continue
        if not math.isnan(prev):
            prev = a * x + (1 - a) * prev
            out[i] = prev
            continue
        seed += x
        dem += 1
        if dem == n:
            prev = seed / n
            out[i] = prev
    return out


def _rma(s, n):
    return _ema(s, n, 1 / n)


def _cao_nhat(s, n):
    out = np.full(len(s), NAN)
    for i in range(n - 1, len(s)):
        out[i] = np.max(s[i - n + 1:i + 1])
    return out


def _thap_nhat(s, n):
    out = np.full(len(s), NAN)
    for i in range(n - 1, len(s)):
        out[i] = np.min(s[i - n + 1:i + 1])
    return out


def _stoch(c, h, l, n):
    hh, ll = _cao_nhat(h, n), _thap_nhat(l, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = 100 * (c - ll) / (hh - ll)
    r[(hh - ll) == 0] = NAN
    return r


def _tr(B):
    h, l, c = B["h"], B["l"], B["c"]
    out = h - l
    if len(c) > 1:
        out[1:] = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])])
    return out


def _atr(B, n=14):
    return _rma(_tr(B), n)


def _dmi(B, n=14, smooth=14):
    h, l = B["h"], B["l"]
    N = len(h)
    pdm, mdm = np.full(N, NAN), np.full(N, NAN)
    for i in range(1, N):
        up, dn = h[i] - h[i - 1], l[i - 1] - l[i]
        pdm[i] = up if (up > dn and up > 0) else 0.0
        mdm[i] = dn if (dn > up and dn > 0) else 0.0
    tr = _tr(B).astype(float)
    if N:
        tr[0] = NAN
    tr = _rma(tr, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        plus, minus = 100 * _rma(pdm, n) / tr, 100 * _rma(mdm, n) / tr
        s = plus + minus
        dx = np.where(s == 0, 0.0, 100 * np.abs(plus - minus) / s)
    return {"adx": _rma(dx, smooth or n), "plus": plus, "minus": minus}


def _gt(a, b):
    """a > b, NaN → False (giống JS)."""
    return bool((not math.isnan(a)) and (not math.isnan(b)) and a > b)


# ---------------- nến ----------------
def _bars(df: pd.DataFrame) -> dict:
    df = df.dropna(subset=["open", "high", "low", "close"])
    return {"t": np.array([int(pd.Timestamp(x).timestamp()) for x in df.index], dtype=np.int64),
            "o": df["open"].to_numpy(float), "h": df["high"].to_numpy(float),
            "l": df["low"].to_numpy(float), "c": df["close"].to_numpy(float)}


def _dao_dau(B):
    return {"t": B["t"], "o": -B["o"], "h": -B["l"], "l": -B["h"], "c": -B["c"]}


def _gop(B, buoc):
    t = B["t"]
    if buoc == "M":
        dt = pd.to_datetime(t, unit="s")
        key = (dt.year * 12 + dt.month - 1).to_numpy()
        tg = np.array([int(pd.Timestamp(year=k // 12, month=k % 12 + 1, day=1).timestamp()) for k in key])
    else:
        off = 4 * 86400 if buoc == 604800 else 0
        tg = (t - off) // buoc * buoc + off
    o, h, l, c, tt = [], [], [], [], []
    for i in range(len(t)):
        if tt and tt[-1] == tg[i]:
            h[-1] = max(h[-1], B["h"][i])
            l[-1] = min(l[-1], B["l"][i])
            c[-1] = B["c"][i]
        else:
            tt.append(int(tg[i])); o.append(B["o"][i]); h.append(B["h"][i]); l.append(B["l"][i]); c.append(B["c"][i])
    return {"t": np.array(tt, dtype=np.int64), "o": np.array(o), "h": np.array(h), "l": np.array(l), "c": np.array(c)}


def _khung_lon(B, buoc):
    L = _gop(B, buoc)
    cuoi = np.full(len(L["t"]), -1)
    w = 0
    for i in range(len(B["t"])):
        while w + 1 < len(L["t"]) and L["t"][w + 1] <= B["t"][i]:
            w += 1
        cuoi[w] = i
    return {"B": L, "cuoi": cuoi}


def _khung_lon_ngoai(B, df):
    """Khung lớn từ dữ liệu riêng (VD file khung tháng dài hơn); cuoi = nến khung lệnh cuối cùng thuộc nến lớn."""
    L = _bars(df)
    cuoi = np.full(len(L["t"]), -1)
    w = 0
    for i in range(len(B["t"])):
        while w + 1 < len(L["t"]) and L["t"][w + 1] <= B["t"][i]:
            w += 1
        if L["t"][w] <= B["t"][i]:
            cuoi[w] = i
    return {"B": L, "cuoi": cuoi}


def _theo_nen(n, X, arr):
    """Giá trị của nến khung lớn ĐÃ XONG gần nhất tại từng nến khung lệnh (nến lớn cuối coi như chưa xong)."""
    out = [None] * n
    j, cuoi, m = -1, X["cuoi"], len(X["cuoi"])
    for i in range(n):
        while j + 1 < m - 1 and cuoi[j + 1] <= i:
            j += 1
        out[i] = arr[j] if (j >= 0 and cuoi[j] <= i) else None
    return out


def _su_kien(n, X, arr):
    out = [False] * n
    for j in range(len(X["cuoi"]) - 1):
        if arr[j] and X["cuoi"][j] >= 0:
            out[X["cuoi"][j]] = True
    return out


# ---------------- xu hướng & tín hiệu ----------------
def xu_huong_tang(B, k, hai_sto=False):
    """Khung đang TĂNG tại từng nến: đủ ≥ 2/3 (đỉnh/đáy cao dần · MACD > tín hiệu · Sto 13-13-5 %K > %D)."""
    c, h, l = B["c"], B["h"], B["l"]
    n = len(c)
    m = _ema(c, 12) - _ema(c, 26)
    sg = _ema(m, 9)
    K = _sma(_stoch(c, h, l, 13), 13)
    Dd = _sma(K, 5)
    Kn = _sma(_stoch(c, h, l, 8), 5)
    Dn = _sma(Kn, 3)
    up = [False] * n
    h1 = h2 = l1 = l2 = NAN
    for i in range(n):
        p = i - k
        if p >= k:
            is_h = is_l = True
            for q in range(p - k, p + k + 1):
                if q == p:
                    continue
                if h[q] > h[p]:
                    is_h = False
                if l[q] < l[p]:
                    is_l = False
            if is_h:
                h2, h1 = h1, h[p]
            if is_l:
                l2, l1 = l1, l[p]
        cao_dan = (not math.isnan(h2)) and (not math.isnan(l2)) and h1 > h2 and l1 > l2
        sto = _gt(K[i], Dd[i]) and (not hai_sto or _gt(Kn[i], Dn[i]))
        up[i] = (int(bool(cao_dan)) + int(_gt(m[i], sg[i])) + int(bool(sto))) >= 2
    return up


def macd_sto(B, nguong=2):
    """Tín hiệu MACD + Sto (Sto ngắn 8-5-3, Sto dài 13-13-5) theo slide khoá học – giống App.macdSto."""
    c, h, l, o = B["c"], B["h"], B["l"], B["o"]
    n = len(c)
    sk = _sma(_stoch(c, h, l, 8), 5); sd = _sma(sk, 3)
    lk = _sma(_stoch(c, h, l, 13), 13); ld = _sma(lk, 5)
    m = _ema(c, 12) - _ema(c, 26); sg = _ema(m, 9); hi = m - sg

    def cu(a, b, i):
        return i > 0 and _gt(a[i], b[i]) and (not math.isnan(a[i - 1])) and (not math.isnan(b[i - 1])) and a[i - 1] <= b[i - 1]

    def cd(a, b, i):
        return cu(b, a, i)

    def gan(fn, a, b, i, k):
        return any(fn(a, b, i - q) for q in range(k) if i - q >= 0)

    S = {k: [False] * n for k in ("Mua1", "Mua2", "XN1", "XN2", "XN3", "Ban")}
    for i in range(n):
        bull, bear = c[i] > o[i], c[i] < o[i]
        sXU, sXD, lXU, lXD = cu(sk, sd, i), cd(sk, sd, i), cu(lk, ld, i), cd(lk, ld, i)
        som_mua = i > 1 and _gt(0, hi[i]) and _gt(hi[i], hi[i - 1]) and _gt(hi[i - 1], hi[i - 2])
        som_ban = i > 1 and _gt(hi[i], 0) and _gt(hi[i - 1], hi[i]) and _gt(hi[i - 2], hi[i - 1])
        gap = abs(lk[i] - ld[i])
        cham_mua = (not math.isnan(gap) and gap <= nguong) or gan(cu, lk, ld, i, 2)
        cham_ban = (not math.isnan(gap) and gap <= nguong) or gan(cd, lk, ld, i, 2)
        hai_len = (sXU and (lXU or (i > 0 and cu(lk, ld, i - 1)))) or (lXU and i > 0 and cu(sk, sd, i - 1))
        hai_xuong = (sXD and (lXD or (i > 0 and cd(lk, ld, i - 1)))) or (lXD and i > 0 and cd(sk, sd, i - 1))
        macd_len = _gt(m[i], sg[i]) and gan(cu, m, sg, i, 10)
        macd_xuong = _gt(sg[i], m[i]) and gan(cd, m, sg, i, 10)
        S["Mua1"][i] = bull and sXU and som_mua
        S["Mua2"][i] = bool(bull and hai_len)
        S["XN1"][i] = bool(bull and hai_len and som_mua)
        S["XN2"][i] = bool(bull and sXU and som_mua and cham_mua)
        S["XN3"][i] = bool(bull and sXU and cham_mua and macd_len)
        S["Ban"][i] = bool(bear and ((sXD and som_ban) or hai_xuong or (sXD and som_ban and cham_ban)
                                     or (sXD and cham_ban and macd_xuong)))
    return S


def _day_gan_nhat(B, j, k=3, xa=60):
    l, c = B["l"], B["c"]
    for i in range(j - k, max(k - 1, j - xa), -1):
        if i + k >= len(l) or i - k < 0:
            continue
        if all(not (l[q] < l[i]) for q in range(i - k, i + k + 1) if q != i) and l[i] < c[j]:
            return float(l[i])
    m = float(np.min(l[max(0, j - 9):j + 1]))
    return m if m < c[j] else None


# ---------------- mô phỏng + hôm nay ----------------
def mo_phong(df: pd.DataFrame, khung: str, adx_min: float = 25, loc_ma200: bool = True, hai_khung: bool = False,
             hai_sto: bool = False, chi_macd_sto: bool = False, rui_ro_pct: float = 1.0, phi_pct: float = 0.03,
             von: float = 10_000, huong: str = "ca_hai", tp: str = "khong", muc_fibo: float | None = None,
             khung_tp: str = "lenh", tp_min_r: float = 1.0, ict_tim: int = 300, lon_ngoai: list | None = None,
             ict_sd: float | None = 1.0, chot_phan: float = 0.0, tp1_r: float = 1.0,
             vao_kieu: str = "tin_hieu", ob_grade_min: int = 1, ob_han: int = 30, ob_tp1_r: float = 2.0,
             ob_tp2_r: float = 4.0, ob_phan: float = 0.5, ob_thoat_tin_hieu: bool = False) -> dict:
    """Chạy chiến lược trên nến khung `khung` (df đã là khung đó). Trả về lệnh quá khứ + trạng thái HÔM NAY.

    tp: "khong" | "fibo" | "ict" (giống bot MT5 co_phieu/mt5/DongPhaADX.mq5); muc_fibo None = tự động
    ("hồi ít thì lên nhiều"); khung_tp "lenh" (khung đang chạy) | "lon" (khung lớn kế tiếp).
    ICT: thanh khoản mạnh (EQH, đỉnh/đáy kỳ trước) → đỉnh/đáy chưa bị quét → chiếu SD −ict_sd (None = tắt).
    chot_phan (0..1): chốt phần đó ở TP1 = giá vào + tp1_r × R rồi dời SL về hoà vốn, phần còn lại tới TP cuối.
    vao_kieu "ob": khung lớn (2 khung trên) đồng pha + ADX + MA200 → chờ BOS ở khung lệnh → lệnh chờ ở mép Order Block,
    SL ngoài OB, chốt ob_phan ở ob_tp1_r × R (dời SL hoà vốn), phần còn lại ở ob_tp2_r × R; huỷ sau ob_han nến.
    Grade = 1 + quét thanh khoản + displacement (thân lớn có FVG) + lồng OB khung lớn + khung giờ 12–16 UTC (khung < D);
    chỉ vào khi grade ≥ ob_grade_min. Kết quả mỗi lệnh có "grade"."""
    tf = KHUNG_GIAY[khung]
    k0 = THANG.index(tf)
    D = _bars(df)
    n = len(D["c"])
    if n < 60:
        raise ValueError("Chưa đủ nến")
    lon = [_khung_lon(D, b) for b in THANG[k0 + 1:k0 + 3]]
    for q, dl in enumerate(lon_ngoai or []):            # khung lớn lấy từ file riêng (lịch sử dài hơn)
        if dl is not None and q < len(lon):
            lon[q] = _khung_lon_ngoai(D, dl)
    Dn = _dao_dau(D)

    def ben(Q):
        up = xu_huong_tang(Q, 3, hai_sto)
        S = macd_sto(Q)
        m5, m10 = _sma(Q["c"], 5), _sma(Q["c"], 10)
        lonQ = [{"cuoi": X["cuoi"], "B": X["B"] if Q is D else _dao_dau(X["B"])} for X in lon]
        up_lon = [_theo_nen(n, X, xu_huong_tang(X["B"], 2, hai_sto)) for X in lonQ]
        ban = _su_kien(n, lonQ[0], macd_sto(lonQ[0]["B"])["Ban"])

        def cat(j):
            ok = False
            for x in range(max(1, j - 2), j + 1):
                deu = all(_gt(m5[q], m10[q]) for q in range(x, j + 1))
                if deu and not _gt(m5[x - 1], m10[x - 1]):
                    ok = True
            return ok and _gt(Q["c"][j], m5[j]) and _gt(Q["c"][j], m10[j])

        dung = up_lon[:1] if hai_khung else up_lon

        def tin(j):
            return Q["c"][j] > Q["o"][j] and (S["Mua1"][j] or S["Mua2"][j] or (not chi_macd_sto and cat(j)))

        def vao(j):
            return up[j] and all(u[j] is True for u in dung) and tin(j)

        return {"Q": Q, "up": up, "up_lon": dung, "tin": tin, "vao": vao, "ban": ban, "lon0": lonQ[0]["B"]}

    L, Sh = ben(D), ben(Dn)
    atr = _atr(D, 14)
    dm = _dmi(lon[0]["B"], 14, 14)
    adx, pdi, mdi = (_theo_nen(n, lon[0], dm[x]) for x in ("adx", "plus", "minus"))
    if loc_ma200:
        if tf >= 86400:
            ma = _sma(D["c"], 200 if tf == 86400 else 40)
            lech = [None if math.isnan(ma[i]) else D["c"][i] - ma[i] for i in range(n)]
        else:
            X = _khung_lon(D, 86400)
            mm, cc = _theo_nen(n, X, _sma(X["B"]["c"], 200)), _theo_nen(n, X, X["B"]["c"])
            lech = [None if (mm[i] is None or cc[i] is None or math.isnan(mm[i])) else cc[i] - mm[i] for i in range(n)]
    else:
        lech = [None] * n

    def chung(i, s):
        v = lech[i]
        return v is None or (v > 0 if s > 0 else v < 0)

    def adx_ok(i, s):
        if not adx_min > 0:
            return True
        a = adx[i]
        if a is None or math.isnan(a) or not a >= adx_min:
            return False
        return _gt(pdi[i], mdi[i]) if s > 0 else _gt(mdi[i], pdi[i])

    def diem_dung(B_, i, s):
        st = _day_gan_nhat(B_["Q"], i, 3, 60)
        if st is None:
            return None
        st = max(st, D["c"][i] - 3 * atr[i]) if s > 0 else min(-st, D["c"][i] + 3 * atr[i])
        return st if (st < D["c"][i] if s > 0 else st > D["c"][i]) else None

    def cong_ob(i, s_):
        """Cổng xu hướng cho Order Block: 2 khung lớn đồng pha + ADX + MA200 ngày."""
        B_ = L if s_ > 0 else Sh
        return all(u[i] is True for u in B_["up_lon"]) and adx_ok(i, s_) and chung(i, s_)

    than_tb = _sma(np.abs(D["c"] - D["o"]), 20)

    def setup_ob(B_, i, s_):
        """BOS ở nến i (không gian giá của phía lệnh) → Order Block + grade; None nếu không có."""
        Q, k = B_["Q"], 3
        p = next((p for p in range(i - k, max(k, i - 80) - 1, -1) if _la_dinh(Q, p, k, i)), None)
        if p is None or not (Q["c"][i] > Q["h"][p] >= Q["c"][i - 1]):
            return None                                     # chưa phá đỉnh gần nhất lần đầu
        il = p + int(np.argmin(Q["l"][p:i + 1]))             # đáy của nhịp hồi trước cú bứt phá
        ob = next((j for j in range(il, max(0, il - 10) - 1, -1) if Q["c"][j] < Q["o"][j]), None)
        if ob is None:
            return None
        ob_h, ob_l = float(Q["h"][ob]), float(Q["l"][ob])
        sl = ob_l - 0.1 * atr[i]
        if not ob_h < Q["c"][i] or ob_h - sl <= 0:
            return None
        diem = []
        # (1) quét thanh khoản: quanh đáy nhịp hồi có nến xuyên đáy cũ rồi đóng cửa quay lên
        pl = next((q for q in range(il - k, max(k, il - 60) - 1, -1) if _la_day(Q, q, k, il)), None)
        if pl is not None:
            muc = Q["l"][pl]
            if any(Q["l"][j] < muc < Q["c"][j] for j in range(max(0, il - 2), min(i, il + 2) + 1)):
                diem.append("quét thanh khoản")
        # (2) displacement: nến thân ≥ 1,5 lần trung bình và để lại FVG (đáy nến 3 > đỉnh nến 1)
        lon_than = any(abs(Q["c"][j] - Q["o"][j]) >= 1.5 * than_tb[j] for j in range(il + 1, i + 1) if not math.isnan(than_tb[j]))
        fvg = any(Q["l"][j + 1] > Q["h"][j - 1] for j in range(il + 1, i) if j - 1 >= 0)
        if lon_than and fvg:
            diem.append("displacement + FVG")
        # (3) lồng trong Order Block khung lớn còn hiệu lực (chưa bị đóng cửa xuyên qua)
        zl = chi_so_lon[i]
        if zl is not None:
            H = B_["lon0"]
            for j in range(zl - 1, max(0, zl - 60) - 1, -1):
                if H["c"][j] < H["o"][j] and any(H["c"][q] > H["h"][j] for q in range(j + 1, min(zl, j + 3) + 1)) \
                        and not any(H["c"][q] < H["l"][j] for q in range(j + 1, zl + 1)) \
                        and ob_l <= H["h"][j] and ob_h >= H["l"][j]:
                    diem.append("lồng OB khung lớn")
                    break
        # (4) khung giờ 12–16 UTC (chỉ khung dưới ngày)
        if tf < 86400 and 12 <= pd.Timestamp(D["t"][i], unit="s").hour < 16:
            diem.append("khung giờ 12–16 UTC")
        return {"s": s_, "Q": Q, "lim": ob_h, "sl": sl, "ob_l": ob_l, "het": i + ob_han, "grade": 1 + len(diem),
                "diem": diem}

    phi = phi_pct / 100
    cash, pos, cho, lenh = von, None, None, []
    chi_so_lon = _theo_nen(n, lon[0], list(range(len(lon[0]["cuoi"]))))   # nến lớn đã đóng gần nhất tại từng nến

    def muc_tp(s, B_, z, vao, stop):
        """TP (giá thật) tính bằng dữ liệu tới nến tín hiệu z; None nếu không có."""
        if tp not in ("fibo", "ict"):
            return None, None
        rui = abs(vao - stop)
        if khung_tp == "lon":
            zl = chi_so_lon[z]
            if zl is None:
                return None, None
            Q, k, zz = B_["lon0"], 2, zl
        else:
            Q, k, zz = B_["Q"], 3, z
        if tp == "fibo":
            f, loai = _tp_fibo(Q, zz, k, s * vao, rui, muc_fibo, tp_min_r), "Fibo"
        else:
            f, loai = _tp_ict2(Q, zz, k, s * vao, rui, ict_tim, tp_min_r, ict_sd,
                               tf if khung_tp != "lon" else THANG[k0 + 1] if THANG[k0 + 1] != "M" else 2592000)
        return (None, None) if f is None else (s * f, loai)

    def dong(i, px, why, phan=1.0):
        nonlocal cash, pos
        q = pos["q"] * phan
        phan_goc = q / pos.get("q0", pos["q"])                 # phần so với khối lượng ban đầu
        pnl = pos["s"] * (px - pos["ep"]) * q - (pos["ep"] + px) * q * phi
        cash += pnl
        lenh.append({"lenh": "BUY" if pos["s"] > 0 else "SELL", "vao_luc": pd.to_datetime(D["t"][pos["ei"]], unit="s"),
                     "ra_luc": pd.to_datetime(D["t"][i], unit="s"), "gia_vao": pos["ep"], "gia_ra": px,
                     "cat_lo": pos.get("sl0", pos["stop"]), "chot_loi": pos.get("tp"), "pct": pos["s"] * (px / pos["ep"] - 1) * 100 - 2 * phi * 100,
                     "pnl": pnl, "ly_do": why, "ei": pos["ei"], "xi": i, "phan": round(phan_goc, 6),
                     "grade": pos.get("grade"), "diem": ", ".join(pos.get("diem") or [])})
        if phan >= 1.0:
            pos = None
        else:
            pos["q"] -= q

    cho_ob = None                                           # lệnh chờ ở Order Block
    for i in range(n):
        o = D["o"][i]
        if cho_ob and not pos:
            sg, Qo = cho_ob["s"], cho_ob["Q"]
            t1 = i - 1
            if i > cho_ob["het"] or Qo["c"][t1] < cho_ob["ob_l"] or not cong_ob(t1, sg):
                cho_ob = None                                   # hết hạn / giá đóng cửa xuyên OB / khung lớn hết đồng pha
            elif Qo["l"][i] <= cho_ob["lim"]:
                vaoQ = min(Qo["o"][i], cho_ob["lim"])
                if vaoQ > cho_ob["sl"]:
                    ruiQ = vaoQ - cho_ob["sl"]
                    ep, stp = sg * vaoQ, sg * cho_ob["sl"]
                    q0 = cash * rui_ro_pct / 100 / ruiQ
                    pos = {"s": sg, "ep": ep, "q": q0, "q0": q0, "stop": stp, "sl0": stp, "ei": i,
                           "tp": sg * (vaoQ + ob_tp2_r * ruiQ), "ten_tp": f"Chốt {ob_tp2_r:g}R",
                           "tp1": sg * (vaoQ + ob_tp1_r * ruiQ) if ob_phan > 0 else None, "phan1": ob_phan,
                           "grade": cho_ob["grade"], "diem": cho_ob["diem"]}
                cho_ob = None
        if cho and cho["k"] == "dong" and pos:
            dong(i, o, cho["why"])
        elif cho and cho["k"] == "mo" and not pos and (o > cho["stop"] if cho["s"] > 0 else o < cho["stop"]):
            t_, loai_ = muc_tp(cho["s"], L if cho["s"] > 0 else Sh, i - 1, o, cho["stop"])
            q0 = cash * rui_ro_pct / 100 / abs(o - cho["stop"])
            pos = {"s": cho["s"], "ep": o, "q": q0, "q0": q0, "stop": cho["stop"], "ei": i,
                   "tp": t_, "loai_tp": loai_, "sl0": cho["stop"],
                   "tp1": (o + cho["s"] * tp1_r * abs(o - cho["stop"])) if chot_phan > 0 else None}
        cho = None
        if pos and (D["l"][i] < pos["stop"] if pos["s"] > 0 else D["h"][i] > pos["stop"]):
            dong(i, min(o, pos["stop"]) if pos["s"] > 0 else max(o, pos["stop"]), "Cắt lỗ")
        if pos and pos.get("tp1") and (D["h"][i] >= pos["tp1"] if pos["s"] > 0 else D["l"][i] <= pos["tp1"]):
            if pos.get("tp") and (pos["tp"] - pos["tp1"]) * pos["s"] <= 0:
                pos["tp1"] = None                      # TP cuối gần hơn TP1 → bỏ chốt từng phần
            else:
                f1 = pos.get("phan1", chot_phan)
                dong(i, max(o, pos["tp1"]) if pos["s"] > 0 else min(o, pos["tp1"]), f"Chốt {f1:.0%} (TP1)",
                     phan=f1)
                pos["tp1"] = None
                pos["stop"] = max(pos["stop"], pos["ep"]) if pos["s"] > 0 else min(pos["stop"], pos["ep"])   # hoà vốn
        if pos and pos.get("tp") and (D["h"][i] >= pos["tp"] if pos["s"] > 0 else D["l"][i] <= pos["tp"]):
            dong(i, max(o, pos["tp"]) if pos["s"] > 0 else min(o, pos["tp"]),
                 pos.get("ten_tp") or ("Chốt lời " + ("Fibo" if tp == "fibo" else f"ICT ({pos.get('loai_tp')})")))
        if i < n - 1 and i > 30:
            if pos:
                if vao_kieu == "ob" and not ob_thoat_tin_hieu:
                    pass                                        # Order Block: chỉ thoát bằng SL / TP1 / TP2
                elif (L if pos["s"] > 0 else Sh)["ban"][i]:
                    cho = {"k": "dong", "why": "Tín hiệu ngược khung lớn"}
                elif not chung(i, pos["s"]):
                    cho = {"k": "dong", "why": "Xu hướng chung đảo"}
            elif vao_kieu == "ob":
                for s_, B_ in ((1, L), (-1, Sh)):
                    if (s_ > 0 and huong == "sell") or (s_ < 0 and huong == "buy"):
                        continue
                    if not cong_ob(i, s_):
                        continue
                    st = setup_ob(B_, i, s_)
                    if st and st["grade"] >= ob_grade_min:
                        cho_ob = st
                        break
            else:
                for s, B_ in ((1, L), (-1, Sh)):
                    if (s > 0 and huong == "sell") or (s < 0 and huong == "buy"):
                        continue
                    if not (B_["vao"](i) and adx_ok(i, s) and chung(i, s)):
                        continue
                    st = diem_dung(B_, i, s)
                    if st is not None:
                        cho = {"k": "mo", "s": s, "stop": st}
                        break
    mo = None
    if pos:
        mo = dict(pos)
        dong(n - 1, D["c"][n - 1], "Đang mở")

    # ---- HÔM NAY (nến cuối đã đóng) ----
    z = n - 1
    kh = [TEN_NGAN[k0]] + TEN_NGAN[k0 + 1:k0 + 3]
    kh = kh[:2] if hai_khung else kh

    def dieu_kien(s, B_):
        tt = [B_["up"][z]] + [u[z] is True for u in B_["up_lon"]]
        dk = {kh[q]: bool(v) for q, v in enumerate(tt)}
        dk["ADX"] = adx_ok(z, s)
        if loc_ma200:
            dk["MA200"] = chung(z, s)
        dk["Tín hiệu"] = bool(B_["tin"](z))
        return dk

    hn = {"khung": khung, "luc": pd.to_datetime(D["t"][z], unit="s"), "gia": float(D["c"][z]),
          "dk_buy": dieu_kien(1, L), "dk_sell": dieu_kien(-1, Sh), "adx": adx[z], "trang_thai": "ĐỨNG NGOÀI",
          "lenh": None, "vao": None, "cat_lo": None}
    if mo:
        hn.update(trang_thai=f"ĐANG {'BUY' if mo['s'] > 0 else 'SELL'}", lenh="BUY" if mo["s"] > 0 else "SELL",
                  vao=float(mo["ep"]), cat_lo=float(mo["stop"]), vao_luc=pd.to_datetime(D["t"][mo["ei"]], unit="s"))
    else:
        for s, B_ in ((1, L), (-1, Sh)):
            if (s > 0 and huong == "sell") or (s < 0 and huong == "buy"):
                continue
            if B_["vao"](z) and adx_ok(z, s) and chung(z, s):
                st = diem_dung(B_, z, s)
                if st is not None:
                    hn.update(trang_thai=f"VÀO {'BUY' if s > 0 else 'SELL'}", lenh="BUY" if s > 0 else "SELL",
                              vao=float(D["c"][z]), cat_lo=float(st))
                    break
    return {"lenh": lenh, "hom_nay": hn, "lai_pct": (cash / von - 1) * 100, "so_nen": n}


def _la_dinh(Q, p, k, z):
    if p - k < 0 or p + k > z:
        return False
    return all(not (Q["h"][q] > Q["h"][p]) for q in range(p - k, p + k + 1) if q != p)


def _la_day(Q, p, k, z):
    if p - k < 0 or p + k > z:
        return False
    return all(not (Q["l"][q] < Q["l"][p]) for q in range(p - k, p + k + 1) if q != p)


def _tp_fibo(Q, z, k, vao, rui, muc=None, min_r=1.0):
    """Fibonacci (không gian giá của phía lệnh – luôn mục tiêu phía trên): A đáy → B đỉnh đã xác nhận → C đáy hồi.
    Tự động: hồi < 0,441 → 1.618 · < 0,691 → 1.272 · còn lại 1.0 (nâng mức nếu TP < vào + min_r × R)."""
    ib = next((p for p in range(z - k, k - 1, -1) if _la_dinh(Q, p, k, z)), None)
    if ib is None:
        return None
    ia = next((p for p in range(ib - 1, k - 1, -1) if _la_day(Q, p, k, z)), None)
    if ia is None:
        return None
    A, B = Q["l"][ia], Q["h"][ib]
    C = float(np.min(Q["l"][ib + 1:z + 1])) if z > ib else Q["l"][ib]
    if not (B > A and C >= A):
        return None
    if muc:
        tp = C + muc * (B - A)
        return tp if tp >= vao + min_r * rui else None
    sau = (B - C) / (B - A)
    tl0 = 1.618 if sau < 0.441 else (1.272 if sau < 0.691 else 1.0)
    for x in (1.0, 1.272, 1.618, 2.0, 2.618):
        if x >= tl0 and C + x * (B - A) >= vao + min_r * rui:
            return C + x * (B - A)
    return None


def _tp_ict(Q, z, k, vao, rui, tim=300, min_r=1.0):
    """ICT: thanh khoản phía trên = đỉnh (pivot) gần nhất CHƯA bị quét, cao hơn giá vào ≥ min_r × R."""
    tot = None
    for p in range(z - k, max(k, z - tim) - 1, -1):
        if not _la_dinh(Q, p, k, z):
            continue
        m = Q["h"][p]
        if m < vao + min_r * rui or (z > p and np.max(Q["h"][p + 1:z + 1]) > m):
            continue
        tot = m if tot is None or m < tot else tot
    return tot


def _tp_ict2(Q, z, k, vao, rui, tim=300, min_r=1.0, sd_muc=1.0, tf=86400):
    """ICT nâng cấp (không gian giá của phía lệnh – mục tiêu phía trên). Trả về (TP, loại) hoặc (None, None).

    (a) Thanh khoản: ưu tiên thanh khoản "mạnh" – đỉnh bằng nhau (EQH) chưa bị quét, đỉnh ngày/tuần/tháng trước chưa bị
        quét – lấy mức gần nhất ≥ giá vào + min_r × R; không có thì đỉnh (pivot) gần nhất chưa bị quét.
    (b) Không còn thanh khoản phía trên → chiếu "độ lệch chuẩn" của con sóng tạo điểm vào (A = đáy gần nhất đã xác nhận,
        B = đỉnh cao nhất từ A tới nay): TP = B + x × (B − A), x = sd_muc rồi 2 / 2,5 / 4 nếu chưa đủ xa.
    """
    can = vao + min_r * rui
    h, l = Q["h"], Q["l"]
    # đỉnh (pivot) chưa bị quét
    dinh = []
    for p in range(z - k, max(k, z - tim) - 1, -1):
        if _la_dinh(Q, p, k, z) and not (z > p and np.max(h[p + 1:z + 1]) > h[p]):
            dinh.append((p, float(h[p])))
    manh = []
    lo = z - 13 if z >= 13 else 0
    tol = 0.1 * float(np.mean(h[lo:z + 1] - l[lo:z + 1]))
    for a in range(len(dinh)):                         # đỉnh bằng nhau
        for b in range(a + 1, len(dinh)):
            if abs(dinh[a][1] - dinh[b][1]) <= tol:
                manh.append((max(dinh[a][1], dinh[b][1]), "EQH"))
    ky = [(86400, "đỉnh ngày trước")] if tf < 86400 else ([(604800, "đỉnh tuần trước"), ("M", "đỉnh tháng trước")]
                                                           if tf == 86400 else [("M", "đỉnh tháng trước")])
    cat = {x: Q[x][:z + 1] for x in ("t", "o", "h", "l", "c")}
    for buoc, ten in ky:                               # đỉnh kỳ trước chưa bị quét
        G = _gop(cat, buoc)
        if len(G["h"]) >= 2:
            muc, bat_dau = float(G["h"][-2]), G["t"][-1]
            sau = h[:z + 1][cat["t"] >= bat_dau]
            if not len(sau) or np.max(sau) <= muc:
                manh.append((muc, ten))
    for ds in ([m for m in manh if m[0] >= can], [(m, "đỉnh chưa bị quét") for _, m in dinh if m >= can]):
        if ds:
            return min(ds, key=lambda x: x[0])
    # (b) chiếu độ lệch chuẩn
    ia = next((p for p in range(z - k, k - 1, -1) if _la_day(Q, p, k, z)), None)
    if ia is None or not sd_muc:
        return None, None
    A, B = float(l[ia]), float(np.max(h[ia:z + 1]))
    if B <= A:
        return None, None
    for x in sorted({sd_muc, 2.0, 2.5, 4.0}):
        if x >= sd_muc and B + x * (B - A) >= can:
            return B + x * (B - A), f"SD −{x:g}"
    return None, None


def bo_nen_chua_xong(df: pd.DataFrame, khung: str, bay_gio: float | None = None) -> pd.DataFrame:
    """Bỏ nến cuối nếu nến đó chưa đóng (giá đang chạy) – chỉ ra quyết định khi nến đã đóng cửa."""
    if df is None or not len(df):
        return df
    bay_gio = bay_gio if bay_gio is not None else time.time()
    t = pd.Timestamp(df.index[-1]).timestamp()
    return df.iloc[:-1] if t + KHUNG_GIAY[khung] > bay_gio else df


def lot_va_tien(ma: str, gia: float, cat_lo: float, von: float = 10_000, rui_ro_pct: float = 1.0) -> dict | None:
    """Số lot theo công thức cBot (dudoan/forex.khoi_luong); None nếu không tính được."""
    from . import forex as FX
    try:
        return FX.khoi_luong(ma, gia, abs(gia - cat_lo), von, rui_ro_pct)
    except Exception:
        return None


def tin_hieu(ma: str, khung: str, df: pd.DataFrame | None = None, **kw) -> dict:
    """Trạng thái hôm nay của 1 mã ở 1 khung (tự tải dữ liệu, bỏ nến chưa đóng)."""
    from . import du_lieu
    if df is None:
        df = du_lieu.tai(ma, khung)
    df = bo_nen_chua_xong(df, khung)
    kq = mo_phong(df, khung, **kw)
    hn = kq["hom_nay"]
    hn["ma"] = ma
    if hn.get("vao") and hn.get("cat_lo"):
        hn["lot"] = lot_va_tien(ma, hn["vao"], hn["cat_lo"], kw.get("von", 10_000), kw.get("rui_ro_pct", 1.0))
    kq["hom_nay"] = hn
    return kq
