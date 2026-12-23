//+------------------------------------------------------------------+
//| DongPhaADX.mq5 – StockPredict                                     |
//| Chiến lược Coin/Forex "Đồng pha + ADX, BUY & SELL" (giống         |
//| GreenView st_fx_ls và co_phieu/dudoan/fx_ls.py) để BACKTEST trong |
//| MT5 Strategy Tester và chạy thử trên tài khoản DEMO.             |
//|                                                                    |
//| BUY khi: khung biểu đồ + 2 khung lớn kế tiếp cùng TĂNG            |
//|   (≥ 2/3: đỉnh/đáy cao dần · MACD 12-26-9 > tín hiệu ·            |
//|    Sto 13-13-5 %K > %D); ADX(14) khung lớn kế tiếp ≥ 25 và         |
//|   DI+ > DI−; giá đóng cửa ngày trên MA200 ngày; nến tăng +         |
//|   MACD+Sto Mua1/Mua2 hoặc MA5 cắt lên MA10.                        |
//| SELL = đúng luật đó áp lên giá ĐẢO DẤU (đối xứng tuyệt đối).       |
//| SL: đáy/đỉnh gần nhất (tối đa 3 ATR). Thoát: tín hiệu MACD+Sto     |
//|   ngược chiều ở khung lớn kế tiếp, hoặc giá cắt MA200 ngày ngược.  |
//| TP: Fibonacci (sóng gần nhất) hoặc ICT (thanh khoản gần nhất).     |
//| Lot: % rủi ro như cBot (bỏ lệnh nếu rủi ro thực vượt mức).         |
//|                                                                    |
//| Khung biểu đồ dùng được: M15, H1, H4, D1, W1.                     |
//| ⚠ Kiểm định (StockPredict): chưa có lợi thế – chỉ để thử nghiệm.  |
//+------------------------------------------------------------------+
#property copyright "StockPredict"
#property version   "1.00"
#property description "Đồng pha + ADX, BUY & SELL – backtest / demo. Mặc định KHÔNG đặt lệnh trên tài khoản thật."

#include <Trade\Trade.mqh>

enum ENUM_HUONG { HUONG_CA_HAI = 0, HUONG_CHI_BUY = 1, HUONG_CHI_SELL = 2 };
enum ENUM_TP    { TP_KHONG = 0, TP_FIBO = 1, TP_ICT = 2 };
enum ENUM_FIBO  { FIBO_TU_DONG = 0, FIBO_100 = 1, FIBO_1272 = 2, FIBO_1618 = 3, FIBO_2000 = 4 };
enum ENUM_KHUNG_TP { KHUNG_LENH = 0, KHUNG_LON = 1 };

input group "Chiến lược"
input ENUM_HUONG InpHuong      = HUONG_CA_HAI; // Hướng giao dịch
input bool       InpHaiKhung   = false;        // Đồng pha 2 khung (bỏ khung lớn nhất)
input double     InpAdxMin     = 25;           // ADX khung lớn kế tiếp tối thiểu (0 = tắt)
input bool       InpLocMA200   = true;         // Lọc MA200 ngày
input bool       InpHaiSto     = false;        // Xu hướng: cần cả Sto 8-5-3 và 13-13-5
input bool       InpChiMacdSto = false;        // Chỉ vào theo MACD+Sto (bỏ MA5/10)

input group "Khối lượng (công thức cBot)"
input double     InpRuiRo      = 1.0;          // Rủi ro mỗi lệnh (% số dư)
input double     InpRuiRoMax   = 0;            // Rủi ro tối đa ($, 0 = không giới hạn)
input bool       InpBoNeuVuot  = true;         // Bỏ lệnh nếu rủi ro thực vượt max(rủi ro %, 1%)

input group "Chốt lời (TP)"
input ENUM_TP       InpTP       = TP_FIBO;     // Cách chốt lời
input ENUM_FIBO     InpFibo     = FIBO_TU_DONG;// Mức Fibo (Tự động = hồi ít thì lên nhiều)
input ENUM_KHUNG_TP InpKhungTP  = KHUNG_LENH;  // Đo sóng / thanh khoản ở khung
input double        InpTpMinR   = 1.0;         // TP phải xa ít nhất k × rủi ro (R)
input int           InpIctTim   = 300;         // ICT: số nến tìm đỉnh/đáy chưa bị quét
input double        InpIctSD    = 1.0;         // ICT: hết thanh khoản → chiếu SD −x của con sóng (0 = tắt)
input double        InpChotPhan = 0;           // Chốt từng phần ở TP1 (% khối lượng, 0 = tắt)
input double        InpTp1R     = 1.0;         // TP1 = giá vào + k × R; chốt xong dời SL về hoà vốn

input group "Khác"
input bool       InpChoPhepThat = false;       // Cho phép đặt lệnh trên tài khoản THẬT
input long       InpMagic       = 261226;      // Magic number
input int        InpSoNen       = 700;         // Số nến khung biểu đồ dùng để tính
input int        InpSoNenLon    = 400;         // Số nến khung lớn dùng để tính

#define NA EMPTY_VALUE

struct Bars
  {
   double            o[];
   double            h[];
   double            l[];
   double            c[];
   datetime          t[];
   int               n;
  };

CTrade trade;
ENUM_TIMEFRAMES THANG[6] = {PERIOD_M15, PERIOD_H1, PERIOD_H4, PERIOD_D1, PERIOD_W1, PERIOD_MN1};
string          TEN[6]   = {"M15", "H1", "H4", "D1", "W1", "MN1"};
int             g_k0     = -1;
datetime        g_nenCuoi = 0;
double          g_tp1     = 0;      // giá TP1 của lệnh đang mở (0 = không chốt từng phần)
ulong           g_tp1Ve   = 0;      // vé lệnh đã chốt TP1

//+------------------------------------------------------------------+
bool ok(const double x)                    { return x != NA; }
bool gt(const double a, const double b)    { return ok(a) && ok(b) && a > b; }

//+------------------------------------------------------------------+
//| Nến ĐÃ ĐÓNG (bỏ nến đang chạy), cũ → mới                          |
//+------------------------------------------------------------------+
bool LayNen(const ENUM_TIMEFRAMES tf, const int dem, Bars &B)
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int got = CopyRates(_Symbol, tf, 1, dem, r);
   B.n = MathMax(got, 0);
   ArrayResize(B.o, B.n); ArrayResize(B.h, B.n); ArrayResize(B.l, B.n); ArrayResize(B.c, B.n); ArrayResize(B.t, B.n);
   for(int i = 0; i < B.n; i++)
     {
      B.o[i] = r[i].open; B.h[i] = r[i].high; B.l[i] = r[i].low; B.c[i] = r[i].close; B.t[i] = r[i].time;
     }
   return B.n > 0;
  }

void DaoDau(const Bars &S, Bars &D)
  {
   D.n = S.n;
   ArrayResize(D.o, D.n); ArrayResize(D.h, D.n); ArrayResize(D.l, D.n); ArrayResize(D.c, D.n); ArrayResize(D.t, D.n);
   for(int i = 0; i < S.n; i++)
     {
      D.o[i] = -S.o[i]; D.h[i] = -S.l[i]; D.l[i] = -S.h[i]; D.c[i] = -S.c[i]; D.t[i] = S.t[i];
     }
  }

//+------------------------------------------------------------------+
//| Chỉ báo (giống ta.js của GreenView)                               |
//+------------------------------------------------------------------+
void Sma(const double &s[], const int n, const int len, double &out[])
  {
   ArrayResize(out, n);
   double tong = 0; int dem = 0;
   for(int i = 0; i < n; i++)
     {
      out[i] = NA;
      if(ok(s[i])) { tong += s[i]; dem++; }
      if(i >= len && ok(s[i - len])) { tong -= s[i - len]; dem--; }
      if(i >= len - 1 && dem == len) out[i] = tong / len;
     }
  }

void Ema(const double &s[], const int n, const int len, const double alpha, double &out[])
  {
   ArrayResize(out, n);
   double a = alpha > 0 ? alpha : 2.0 / (len + 1), prev = NA, seed = 0; int dem = 0;
   for(int i = 0; i < n; i++)
     {
      double x = s[i];
      if(!ok(x)) { out[i] = prev; continue; }
      if(ok(prev)) { prev = a * x + (1 - a) * prev; out[i] = prev; continue; }
      out[i] = NA; seed += x; dem++;
      if(dem == len) { prev = seed / len; out[i] = prev; }
     }
  }

void Stoch(const Bars &B, const int len, double &out[])
  {
   ArrayResize(out, B.n);
   for(int i = 0; i < B.n; i++)
     {
      out[i] = NA;
      if(i < len - 1) continue;
      double hh = -DBL_MAX, ll = DBL_MAX;
      for(int j = i - len + 1; j <= i; j++) { hh = MathMax(hh, B.h[j]); ll = MathMin(ll, B.l[j]); }
      if(hh - ll != 0) out[i] = 100.0 * (B.c[i] - ll) / (hh - ll);
     }
  }

void StoKD(const Bars &B, const int len, const int k, const int d, double &K[], double &D[])
  {
   double raw[];
   Stoch(B, len, raw);
   Sma(raw, B.n, k, K);
   Sma(K, B.n, d, D);
  }

void Macd(const Bars &B, double &m[], double &sg[])
  {
   double e12[], e26[];
   Ema(B.c, B.n, 12, 0, e12);
   Ema(B.c, B.n, 26, 0, e26);
   ArrayResize(m, B.n);
   for(int i = 0; i < B.n; i++) m[i] = (ok(e12[i]) && ok(e26[i])) ? e12[i] - e26[i] : NA;
   Ema(m, B.n, 9, 0, sg);
  }

void Atr(const Bars &B, const int len, double &out[])
  {
   double tr[];
   ArrayResize(tr, B.n);
   for(int i = 0; i < B.n; i++)
      tr[i] = (i == 0) ? B.h[i] - B.l[i]
              : MathMax(B.h[i] - B.l[i], MathMax(MathAbs(B.h[i] - B.c[i - 1]), MathAbs(B.l[i] - B.c[i - 1])));
   Ema(tr, B.n, len, 1.0 / len, out);
  }

// ADX(14,14) Wilder – giá trị ở nến cuối
void Dmi(const Bars &B, double &adx, double &pdi, double &mdi)
  {
   adx = NA; pdi = NA; mdi = NA;
   int n = B.n;
   if(n < 30) return;
   double pdm[], mdm[], tr[], sp[], sm[], st[], plus[], minus[], dx[], ax[];
   ArrayResize(pdm, n); ArrayResize(mdm, n); ArrayResize(tr, n);
   for(int i = 0; i < n; i++)
     {
      if(i == 0) { pdm[i] = NA; mdm[i] = NA; tr[i] = NA; continue; }
      double up = B.h[i] - B.h[i - 1], dn = B.l[i - 1] - B.l[i];
      pdm[i] = (up > dn && up > 0) ? up : 0;
      mdm[i] = (dn > up && dn > 0) ? dn : 0;
      tr[i] = MathMax(B.h[i] - B.l[i], MathMax(MathAbs(B.h[i] - B.c[i - 1]), MathAbs(B.l[i] - B.c[i - 1])));
     }
   Ema(tr, n, 14, 1.0 / 14, st); Ema(pdm, n, 14, 1.0 / 14, sp); Ema(mdm, n, 14, 1.0 / 14, sm);
   ArrayResize(plus, n); ArrayResize(minus, n); ArrayResize(dx, n);
   for(int i = 0; i < n; i++)
     {
      if(ok(st[i]) && ok(sp[i]) && ok(sm[i]) && st[i] != 0)
        {
         plus[i] = 100 * sp[i] / st[i]; minus[i] = 100 * sm[i] / st[i];
         double s = plus[i] + minus[i];
         dx[i] = (s == 0) ? 0 : 100 * MathAbs(plus[i] - minus[i]) / s;
        }
      else { plus[i] = NA; minus[i] = NA; dx[i] = NA; }
     }
   Ema(dx, n, 14, 1.0 / 14, ax);
   adx = ax[n - 1]; pdi = plus[n - 1]; mdi = minus[n - 1];
  }

//+------------------------------------------------------------------+
//| Khung TĂNG ở nến cuối: đủ ≥ 2/3                                    |
//+------------------------------------------------------------------+
bool XuHuongTang(const Bars &B, const int k, const bool haiSto)
  {
   int n = B.n;
   if(n < 2 * k + 40) return false;
   double m[], sg[], K[], D[], Kn[], Dn[];
   Macd(B, m, sg);
   StoKD(B, 13, 13, 5, K, D);
   StoKD(B, 8, 5, 3, Kn, Dn);
   double h1 = NA, h2 = NA, l1 = NA, l2 = NA;
   for(int i = 0; i < n; i++)
     {
      int p = i - k;
      if(p >= k)
        {
         bool isH = true, isL = true;
         for(int q = p - k; q <= p + k; q++)
           {
            if(q == p) continue;
            if(B.h[q] > B.h[p]) isH = false;
            if(B.l[q] < B.l[p]) isL = false;
           }
         if(isH) { h2 = h1; h1 = B.h[p]; }
         if(isL) { l2 = l1; l1 = B.l[p]; }
        }
     }
   int z = n - 1;
   bool caoDan = ok(h2) && ok(l2) && h1 > h2 && l1 > l2;
   bool sto = gt(K[z], D[z]) && (!haiSto || gt(Kn[z], Dn[z]));
   return ((caoDan ? 1 : 0) + (gt(m[z], sg[z]) ? 1 : 0) + (sto ? 1 : 0)) >= 2;
  }

//+------------------------------------------------------------------+
//| Tín hiệu MACD + Sto (Sto ngắn 8-5-3, dài 13-13-5) ở nến i          |
//+------------------------------------------------------------------+
bool Cu(const double &a[], const double &b[], const int i)
  {
   return i > 0 && gt(a[i], b[i]) && ok(a[i - 1]) && ok(b[i - 1]) && a[i - 1] <= b[i - 1];
  }
bool Cd(const double &a[], const double &b[], const int i) { return Cu(b, a, i); }
bool GanCu(const double &a[], const double &b[], const int i, const int k)
  {
   for(int q = 0; q < k; q++) if(i - q >= 0 && Cu(a, b, i - q)) return true;
   return false;
  }
bool GanCd(const double &a[], const double &b[], const int i, const int k)
  {
   for(int q = 0; q < k; q++) if(i - q >= 0 && Cd(a, b, i - q)) return true;
   return false;
  }

void MacdSto(const Bars &B, const int i, bool &mua1, bool &mua2, bool &ban)
  {
   mua1 = false; mua2 = false; ban = false;
   if(i < 2 || i >= B.n) return;
   double sk[], sd[], lk[], ld[], m[], sg[], hi[];
   StoKD(B, 8, 5, 3, sk, sd);
   StoKD(B, 13, 13, 5, lk, ld);
   Macd(B, m, sg);
   ArrayResize(hi, B.n);
   for(int q = 0; q < B.n; q++) hi[q] = (ok(m[q]) && ok(sg[q])) ? m[q] - sg[q] : NA;
   bool bull = B.c[i] > B.o[i], bear = B.c[i] < B.o[i];
   bool sXU = Cu(sk, sd, i), sXD = Cd(sk, sd, i), lXU = Cu(lk, ld, i), lXD = Cd(lk, ld, i);
   bool somMua = gt(0, hi[i]) && gt(hi[i], hi[i - 1]) && gt(hi[i - 1], hi[i - 2]);
   bool somBan = gt(hi[i], 0) && gt(hi[i - 1], hi[i]) && gt(hi[i - 2], hi[i - 1]);
   double gap = (ok(lk[i]) && ok(ld[i])) ? MathAbs(lk[i] - ld[i]) : NA;
   bool chamBan = (ok(gap) && gap <= 2) || GanCd(lk, ld, i, 2);
   bool haiLen = (sXU && (lXU || Cu(lk, ld, i - 1))) || (lXU && Cu(sk, sd, i - 1));
   bool haiXuong = (sXD && (lXD || Cd(lk, ld, i - 1))) || (lXD && Cd(sk, sd, i - 1));
   bool macdXuong = gt(sg[i], m[i]) && GanCd(m, sg, i, 10);
   mua1 = bull && sXU && somMua;
   mua2 = bull && haiLen;
   ban = bear && ((sXD && somBan) || haiXuong || (sXD && somBan && chamBan) || (sXD && chamBan && macdXuong));
  }

// MA5 cắt lên MA10 trong ≤ 3 nến gần nhất, giá trên cả hai
bool CatMA(const Bars &Q, const int j)
  {
   double m5[], m10[];
   Sma(Q.c, Q.n, 5, m5);
   Sma(Q.c, Q.n, 10, m10);
   bool okc = false;
   for(int x = MathMax(1, j - 2); x <= j; x++)
     {
      bool deu = true;
      for(int q = x; q <= j; q++) if(!gt(m5[q], m10[q])) deu = false;
      if(deu && !gt(m5[x - 1], m10[x - 1])) okc = true;
     }
   return okc && gt(Q.c[j], m5[j]) && gt(Q.c[j], m10[j]);
  }

// đáy gần nhất đã xác nhận (pivot k mỗi bên, trong xa nến) thấp hơn giá; không có → đáy thấp nhất 10 nến
bool DayGanNhat(const Bars &B, const int j, const int k, const int xa, double &out)
  {
   for(int i = j - k; i > MathMax(k - 1, j - xa); i--)
     {
      bool okp = true;
      for(int q = i - k; q <= i + k; q++) if(q != i && B.l[q] < B.l[i]) { okp = false; break; }
      if(okp && B.l[i] < B.c[j]) { out = B.l[i]; return true; }
     }
   double mn = DBL_MAX;
   for(int q = MathMax(0, j - 9); q <= j; q++) mn = MathMin(mn, B.l[q]);
   if(mn < B.c[j]) { out = mn; return true; }
   return false;
  }

//+------------------------------------------------------------------+
//| Chốt lời – tính trong "không gian giá" của phía lệnh               |
//| (BUY: giá thật; SELL: giá đảo dấu) → luôn là mục tiêu PHÍA TRÊN    |
//+------------------------------------------------------------------+
bool LaDinh(const Bars &B, const int p, const int k, const int z)
  {
   if(p - k < 0 || p + k > z) return false;
   for(int q = p - k; q <= p + k; q++) if(q != p && B.h[q] > B.h[p]) return false;
   return true;
  }
bool LaDay(const Bars &B, const int p, const int k, const int z)
  {
   if(p - k < 0 || p + k > z) return false;
   for(int q = p - k; q <= p + k; q++) if(q != p && B.l[q] < B.l[p]) return false;
   return true;
  }

// Fibonacci: sóng A (đáy) → B (đỉnh đã xác nhận) → C (đáy hồi sau B). Hồi = (B−C)/(B−A).
// Tự động: hồi < 0,441 → 1.618 · < 0,691 → 1.272 · còn lại 1.0; TP = C + tỉ lệ × (B − A).
bool TpFibo(const Bars &Q, const int k, const double vao, const double rui, double &tp)
  {
   int z = Q.n - 1, ib = -1, ia = -1;
   for(int p = z - k; p >= k; p--) if(LaDinh(Q, p, k, z)) { ib = p; break; }
   if(ib < 0) return false;
   for(int p = ib - 1; p >= k; p--) if(LaDay(Q, p, k, z)) { ia = p; break; }
   if(ia < 0) return false;
   double A = Q.l[ia], B = Q.h[ib], C = DBL_MAX;
   for(int q = ib + 1; q <= z; q++) C = MathMin(C, Q.l[q]);
   if(C == DBL_MAX) C = Q.l[ib];
   if(!(B > A && C >= A)) return false;
   double sau = (B - C) / (B - A);
   double muc[5] = {1.0, 1.272, 1.618, 2.0, 2.618};
   double tl0 = sau < 0.441 ? 1.618 : (sau < 0.691 ? 1.272 : 1.0);
   if(InpFibo != FIBO_TU_DONG)
     {
      double co[5] = {0, 1.0, 1.272, 1.618, 2.0};
      double x = co[(int)InpFibo];
      tp = C + x * (B - A);
      return tp >= vao + InpTpMinR * rui;
     }
   for(int q = 0; q < 5; q++)
     {
      if(muc[q] < tl0) continue;
      tp = C + muc[q] * (B - A);
      if(tp >= vao + InpTpMinR * rui) return true;
     }
   return false;
  }

// ICT nâng cấp (không gian giá của phía lệnh – mục tiêu phía trên):
// (a) thanh khoản mạnh: đỉnh bằng nhau (EQH) chưa bị quét, đỉnh ngày/tuần/tháng trước chưa bị quét → mức gần nhất
//     ≥ giá vào + InpTpMinR × R; không có thì đỉnh (pivot) gần nhất chưa bị quét;
// (b) không còn thanh khoản phía trên → chiếu SD: TP = B + x × (B − A) (A = đáy gần nhất, B = đỉnh cao nhất từ A).
// s = +1 (BUY) hoặc −1 (SELL, Q là giá đảo dấu); tfQ = khung của Q (để lấy đỉnh/đáy kỳ trước).
bool TpIct(const Bars &Q, const int k, const double vao, const double rui, const int s, const ENUM_TIMEFRAMES tfQ,
           double &tp, string &loai)
  {
   int z = Q.n - 1;
   double can = vao + InpTpMinR * rui;
   double dm[]; int ds = 0;
   ArrayResize(dm, 0);
   for(int p = z - k; p >= MathMax(k, z - InpIctTim); p--)
     {
      if(!LaDinh(Q, p, k, z)) continue;
      bool quet = false;
      for(int q = p + 1; q <= z; q++) if(Q.h[q] > Q.h[p]) { quet = true; break; }
      if(!quet) { ArrayResize(dm, ds + 1); dm[ds++] = Q.h[p]; }
     }
   double tb = 0; int lo = MathMax(0, z - 13);
   for(int q = lo; q <= z; q++) tb += Q.h[q] - Q.l[q];
   double tol = 0.1 * tb / (z - lo + 1);
   double tot = DBL_MAX; loai = "";
   for(int a = 0; a < ds; a++)
      for(int b2 = a + 1; b2 < ds; b2++)
         if(MathAbs(dm[a] - dm[b2]) <= tol) { double m = MathMax(dm[a], dm[b2]); if(m >= can && m < tot) { tot = m; loai = "EQH"; } }
   ENUM_TIMEFRAMES ky[2]; string ten[2]; int nk = 0;
   if(tfQ < PERIOD_D1) { ky[0] = PERIOD_D1; ten[0] = "đỉnh ngày trước"; nk = 1; }
   else if(tfQ == PERIOD_D1) { ky[0] = PERIOD_W1; ten[0] = "đỉnh tuần trước"; ky[1] = PERIOD_MN1; ten[1] = "đỉnh tháng trước"; nk = 2; }
   else { ky[0] = PERIOD_MN1; ten[0] = "đỉnh tháng trước"; nk = 1; }
   for(int q = 0; q < nk; q++)
     {
      double m, nay;
      if(s > 0) { m = iHigh(_Symbol, ky[q], 1); nay = iHigh(_Symbol, ky[q], 0); }
      else      { m = -iLow(_Symbol, ky[q], 1); nay = -iLow(_Symbol, ky[q], 0); }
      if(m != 0 && nay <= m && m >= can && m < tot) { tot = m; loai = ten[q]; }
     }
   if(tot == DBL_MAX)
      for(int a = 0; a < ds; a++) if(dm[a] >= can && dm[a] < tot) { tot = dm[a]; loai = "đỉnh chưa bị quét"; }
   if(tot != DBL_MAX) { tp = tot; return true; }
   if(InpIctSD <= 0) return false;
   int ia = -1;
   for(int p = z - k; p >= k; p--) if(LaDay(Q, p, k, z)) { ia = p; break; }
   if(ia < 0) return false;
   double A = Q.l[ia], B = -DBL_MAX;
   for(int q = ia; q <= z; q++) B = MathMax(B, Q.h[q]);
   if(B <= A) return false;
   double xs[4] = {0, 2.0, 2.5, 4.0};
   xs[0] = InpIctSD;
   for(int q = 0; q < 4; q++)
     {
      if(xs[q] < InpIctSD) continue;
      tp = B + xs[q] * (B - A);
      if(tp >= can) { loai = StringFormat("SD -%.1f", xs[q]); return true; }
     }
   return false;
  }

bool TinhTp(const int s, const bool khungLenh, const Bars &X, const Bars &Xn, const Bars &B1, const Bars &B1n,
            const double vaoQ, const double ruiQ, double &tpQ, string &loai)
  {
   bool fibo = (InpTP == TP_FIBO);
   loai = fibo ? "Fibo" : "";
   ENUM_TIMEFRAMES tf0 = (ENUM_TIMEFRAMES)_Period, tf1 = THANG[g_k0 + 1];
   if(khungLenh)
     {
      if(s > 0) return fibo ? TpFibo(X, 3, vaoQ, ruiQ, tpQ) : TpIct(X, 3, vaoQ, ruiQ, s, tf0, tpQ, loai);
      return fibo ? TpFibo(Xn, 3, vaoQ, ruiQ, tpQ) : TpIct(Xn, 3, vaoQ, ruiQ, s, tf0, tpQ, loai);
     }
   if(s > 0) return fibo ? TpFibo(B1, 2, vaoQ, ruiQ, tpQ) : TpIct(B1, 2, vaoQ, ruiQ, s, tf1, tpQ, loai);
   return fibo ? TpFibo(B1n, 2, vaoQ, ruiQ, tpQ) : TpIct(B1n, 2, vaoQ, ruiQ, s, tf1, tpQ, loai);
  }

//+------------------------------------------------------------------+
//| Lot theo % rủi ro (giống cBot): rủi ro $ ÷ (khoảng SL × giá trị)  |
//+------------------------------------------------------------------+
double TinhLot(const double vao, const double sl, string &ghiChu)
  {
   double du = AccountInfoDouble(ACCOUNT_BALANCE);
   double rui = du * InpRuiRo / 100.0;
   if(InpRuiRoMax > 0) rui = MathMin(rui, InpRuiRoMax);
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tv <= 0) tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   if(ts <= 0 || tv <= 0) { ghiChu = "Không lấy được giá trị tick"; return 0; }
   double loMotLot = MathAbs(vao - sl) / ts * tv;
   if(loMotLot <= 0) { ghiChu = "SL = giá vào"; return 0; }
   double buoc = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double lmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), lmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lot = MathFloor(rui / loMotLot / buoc + 1e-9) * buoc;
   if(lot < lmin) lot = lmin;
   if(lot > lmax) lot = lmax;
   double thuc = lot * loMotLot;
   if(InpBoNeuVuot && thuc > du * MathMax(InpRuiRo, 1.0) / 100.0 + 1e-9)
     {
      ghiChu = StringFormat("Bỏ lệnh: rủi ro thực %.2f$ (%.2f%%) vượt mức", thuc, 100 * thuc / du);
      return 0;
     }
   ghiChu = StringFormat("%.2f lot, rủi ro %.2f$", lot, thuc);
   return lot;
  }

//+------------------------------------------------------------------+
bool ViThe(ulong &ve, int &phia)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      ve = t;
      phia = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
      return true;
     }
   return false;
  }

bool DuocDatLenh()
  {
   if(MQLInfoInteger(MQL_TESTER)) return true;
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_REAL && !InpChoPhepThat) return false;
   return true;
  }

string Dau(const bool v) { return v ? "✔" : "✖"; }

//+------------------------------------------------------------------+
int OnInit()
  {
   g_k0 = -1;
   for(int i = 0; i < 5; i++) if(THANG[i] == (ENUM_TIMEFRAMES)_Period) g_k0 = i;
   if(g_k0 < 0)
     {
      Alert("DongPhaADX: hãy chọn khung M15, H1, H4, D1 hoặc W1");
      return INIT_PARAMETERS_INCORRECT;
     }
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(30);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason) { Comment(""); }

// Chốt từng phần ở TP1 rồi dời SL về hoà vốn (kiểm tra mỗi tick)
void KiemTp1()
  {
   if(g_tp1 == 0) return;
   ulong ve; int phia;
   if(!ViThe(ve, phia)) { g_tp1 = 0; return; }
   if(g_tp1Ve == ve) return;
   double gia = phia > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(phia > 0 ? gia < g_tp1 : gia > g_tp1) return;
   if(!PositionSelectByTicket(ve)) return;
   double vol = PositionGetDouble(POSITION_VOLUME), buoc = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double lmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double phan = MathFloor(vol * InpChotPhan / 100.0 / buoc + 1e-9) * buoc;
   double ep = PositionGetDouble(POSITION_PRICE_OPEN), tp = PositionGetDouble(POSITION_TP);
   g_tp1Ve = ve;
   if(phan >= lmin && vol - phan >= lmin) trade.PositionClosePartial(ve, phan);
   trade.PositionModify(ve, NormalizeDouble(ep, _Digits), tp);
   Print("Chốt ", DoubleToString(phan, 2), " lot ở TP1, dời SL về hoà vốn");
  }

void OnTick()
  {
   KiemTp1();
   datetime t0 = iTime(_Symbol, _Period, 0);
   if(t0 == 0 || t0 == g_nenCuoi) return;
   g_nenCuoi = t0;
   XuLyNenMoi();
  }

//+------------------------------------------------------------------+
//| Mỗi khi 1 nến khung biểu đồ vừa đóng                              |
//+------------------------------------------------------------------+
void XuLyNenMoi()
  {
   Bars X, Xn, B1, B1n, B2, B2n, Dd;
   if(!LayNen(_Period, InpSoNen, X) || X.n < 120) { Comment("DongPhaADX: chưa đủ dữ liệu khung biểu đồ"); return; }
   DaoDau(X, Xn);
   ENUM_TIMEFRAMES tf1 = THANG[g_k0 + 1];
   if(!LayNen(tf1, InpSoNenLon, B1) || B1.n < 60) { Comment("DongPhaADX: chưa đủ dữ liệu khung ", TEN[g_k0 + 1]); return; }
   DaoDau(B1, B1n);
   bool coB2 = (!InpHaiKhung) && (g_k0 + 2 <= 5);
   if(coB2)
     {
      if(!LayNen(THANG[g_k0 + 2], InpSoNenLon, B2) || B2.n < 50)
        { Comment("DongPhaADX: chưa đủ dữ liệu khung ", TEN[g_k0 + 2], " (tải thêm lịch sử)"); return; }
      DaoDau(B2, B2n);
     }
   int j = X.n - 1;

   // xu hướng từng khung (khung lớn: nến đã đóng gần nhất)
   bool upL = XuHuongTang(X, 3, InpHaiSto), upS = XuHuongTang(Xn, 3, InpHaiSto);
   bool u1L = XuHuongTang(B1, 2, InpHaiSto), u1S = XuHuongTang(B1n, 2, InpHaiSto);
   bool u2L = true, u2S = true;
   if(coB2) { u2L = XuHuongTang(B2, 2, InpHaiSto); u2S = XuHuongTang(B2n, 2, InpHaiSto); }

   // ADX khung lớn kế tiếp
   double adx, pdi, mdi;
   Dmi(B1, adx, pdi, mdi);
   bool adxL = !(InpAdxMin > 0) || (ok(adx) && adx >= InpAdxMin && gt(pdi, mdi));
   bool adxS = !(InpAdxMin > 0) || (ok(adx) && adx >= InpAdxMin && gt(mdi, pdi));

   // MA200 ngày (khung W1: MA40 tuần)
   double lech = NA;
   if(InpLocMA200)
     {
      double ma[];
      if(_Period == PERIOD_D1 || _Period == PERIOD_W1)
        {
         Sma(X.c, X.n, _Period == PERIOD_D1 ? 200 : 40, ma);
         if(ok(ma[j])) lech = X.c[j] - ma[j];
        }
      else if(LayNen(PERIOD_D1, 260, Dd) && Dd.n >= 200)
        {
         Sma(Dd.c, Dd.n, 200, ma);
         if(ok(ma[Dd.n - 1])) lech = Dd.c[Dd.n - 1] - ma[Dd.n - 1];
        }
     }
   bool chungL = !ok(lech) || lech > 0, chungS = !ok(lech) || lech < 0;

   // tín hiệu khung biểu đồ
   bool m1, m2, bn, m1s, m2s, bns;
   MacdSto(X, j, m1, m2, bn);
   MacdSto(Xn, j, m1s, m2s, bns);
   bool tinL = X.c[j] > X.o[j] && (m1 || m2 || (!InpChiMacdSto && CatMA(X, j)));
   bool tinS = Xn.c[j] > Xn.o[j] && (m1s || m2s || (!InpChiMacdSto && CatMA(Xn, j)));
   bool vaoL = upL && u1L && u2L && tinL && adxL && chungL;
   bool vaoS = upS && u1S && u2S && tinS && adxS && chungS;

   // tín hiệu thoát: MACD+Sto ngược chiều ở nến khung lớn kế tiếp VỪA ĐÓNG
   bool banL = false, banS = false;
   if(iBarShift(_Symbol, tf1, X.t[j], false) == 1)
     {
      bool a1, a2, b1;
      MacdSto(B1, B1.n - 1, a1, a2, b1);  banL = b1;
      MacdSto(B1n, B1n.n - 1, a1, a2, b1); banS = b1;
     }

   double atr[];
   Atr(X, 14, atr);
   string trangThai = "ĐỨNG NGOÀI";
   ulong ve; int phia;
   bool dongVuaRoi = false;
   if(ViThe(ve, phia))
     {
      trangThai = phia > 0 ? "ĐANG BUY" : "ĐANG SELL";
      string lyDo = "";
      if(phia > 0 ? banL : banS) lyDo = "Tín hiệu ngược khung lớn";
      else if(!(phia > 0 ? chungL : chungS)) lyDo = "Xu hướng chung đảo";
      if(lyDo != "" && DuocDatLenh())
        {
         trade.PositionClose(ve);
         Print("Đóng ", (phia > 0 ? "BUY" : "SELL"), ": ", lyDo);
         trangThai = "ĐÓNG (" + lyDo + ")";
         dongVuaRoi = true;
        }
     }
   else
     {
      for(int s = 1; s >= -1; s -= 2)
        {
         if((s > 0 && InpHuong == HUONG_CHI_SELL) || (s < 0 && InpHuong == HUONG_CHI_BUY)) continue;
         if(!(s > 0 ? vaoL : vaoS)) continue;
         double stQ;
         bool coSt = (s > 0) ? DayGanNhat(X, j, 3, 60, stQ) : DayGanNhat(Xn, j, 3, 60, stQ);
         if(!coSt) continue;
         double st = s > 0 ? MathMax(stQ, X.c[j] - 3 * atr[j]) : MathMin(-stQ, X.c[j] + 3 * atr[j]);
         double vao = s > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
         if(s > 0 ? !(vao > st) : !(vao < st)) continue;           // giá mở đã vượt SL → bỏ
         // TP
         double tp = 0, tpQ; string loaiTp = "";
         if(InpTP != TP_KHONG)
           {
            bool coTp = false;
            double vaoQ = s * vao, ruiQ = MathAbs(vao - st);
            coTp = TinhTp(s, InpKhungTP == KHUNG_LENH, X, Xn, B1, B1n, vaoQ, ruiQ, tpQ, loaiTp);
            if(coTp) tp = s * tpQ;
           }
         double dung = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
         if(MathAbs(vao - st) <= dung) continue;
         if(tp != 0 && MathAbs(tp - vao) <= dung) tp = 0;
         string ghi;
         double lot = TinhLot(vao, st, ghi);
         trangThai = StringFormat("%s ~%s SL %s TP %s · %s", s > 0 ? "BUY" : "SELL", DoubleToString(vao, _Digits),
                                  DoubleToString(st, _Digits), tp != 0 ? DoubleToString(tp, _Digits) : "–", ghi);
         if(lot <= 0) break;
         if(!DuocDatLenh()) { trangThai = "TÍN HIỆU (không đặt – tài khoản thật): " + trangThai; break; }
         st = NormalizeDouble(st, _Digits); tp = tp != 0 ? NormalizeDouble(tp, _Digits) : 0;
         bool kq = s > 0 ? trade.Buy(lot, _Symbol, 0, st, tp, "DongPha BUY " + loaiTp) : trade.Sell(lot, _Symbol, 0, st, tp, "DongPha SELL " + loaiTp);
         if(!kq) Print("Lỗi đặt lệnh: ", trade.ResultRetcode(), " ", trade.ResultRetcodeDescription());
         else if(InpChotPhan > 0)
           {                                         // nhớ TP1 để chốt từng phần
            double ep = trade.ResultPrice() > 0 ? trade.ResultPrice() : vao;
            g_tp1 = ep + s * InpTp1R * MathAbs(ep - st);
            if(tp != 0 && (tp - g_tp1) * s <= 0) g_tp1 = 0;   // TP cuối gần hơn TP1 → không chốt từng phần
            g_tp1Ve = 0;
           }
         break;
        }
     }

   // bảng trạng thái trên biểu đồ
   string k1 = TEN[g_k0 + 1], k2 = coB2 ? TEN[g_k0 + 2] : "";
   string dk_buy = StringFormat("BUY : %s%s %s%s %s ADX%s MA200%s Tín hiệu%s", TEN[g_k0], Dau(upL), k1, Dau(u1L),
                                coB2 ? k2 + Dau(u2L) : "", Dau(adxL), Dau(chungL), Dau(tinL));
   string dk_sell = StringFormat("SELL: %s%s %s%s %s ADX%s MA200%s Tín hiệu%s", TEN[g_k0], Dau(upS), k1, Dau(u1S),
                                 coB2 ? k2 + Dau(u2S) : "", Dau(adxS), Dau(chungS), Dau(tinS));
   string canh = (!DuocDatLenh()) ? "\nTài khoản THẬT: chỉ báo tín hiệu, không đặt lệnh (bật InpChoPhepThat nếu muốn)." : "";
   Comment("DongPhaADX – ", trangThai, "\n", dk_buy, "\n", dk_sell,
           StringFormat("\nADX %s = %.1f (DI+ %.1f / DI− %.1f)", k1, ok(adx) ? adx : 0, ok(pdi) ? pdi : 0, ok(mdi) ? mdi : 0),
           canh, "\n⚠ Kiểm định chưa thấy lợi thế – chỉ để thử nghiệm.");
  }
//+------------------------------------------------------------------+
