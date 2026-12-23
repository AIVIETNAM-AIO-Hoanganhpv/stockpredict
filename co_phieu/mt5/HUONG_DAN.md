# Bot MT5 `DongPhaADX` – backtest chiến lược Đồng pha + ADX (BUY & SELL)

Cùng luật với GreenView "Coin/Forex — Đồng pha + ADX, BUY & SELL" và bảng BUY/SELL trong web app.

## Cài
1. MT5 → **File → Open Data Folder** → mở `MQL5\Experts` → chép file `DongPhaADX.mq5` vào.
2. Mở **MetaEditor** (F4 trong MT5) → mở `DongPhaADX.mq5` → bấm **Compile** (F7). Phải ra `0 errors`.
   Nếu có lỗi, chụp màn hình tab *Errors* gửi lại để sửa.
3. Trong MT5, cửa sổ *Navigator* → *Expert Advisors* → thấy `DongPhaADX`.

## Backtest
1. **View → Strategy Tester** (Ctrl+R).
2. Expert: `DongPhaADX` · Symbol: EURUSD / XAUUSD / BTCUSD… · **Timeframe: M15, H1, H4, D1 hoặc W1**
   (khung lệnh; bot tự đọc 2 khung lớn hơn: H4 → D1 + W1, D1 → W1 + MN1…).
3. Date: chọn khoảng dài (VD 2015 → nay). Modelling: **"1 minute OHLC"** (nhanh) hoặc
   **"Every tick based on real ticks"** (sát thực tế). Deposit: 10000 USD.
4. Tab **Inputs** chỉnh tham số (bảng dưới) → **Start**. Xem tab *Backtest*, *Graph*, và biểu đồ lệnh.
5. Lần đầu MT5 có thể phải tải lịch sử khung lớn (W1, MN1). Nếu báo "chưa đủ dữ liệu khung …", mở biểu đồ
   khung đó và kéo lùi về quá khứ cho MT5 tải, rồi chạy lại.

## Tham số chính
| Tham số | Ý nghĩa | Mặc định |
|---|---|---|
| Hướng giao dịch | Cả hai / Chỉ BUY / Chỉ SELL | Cả hai |
| Đồng pha 2 khung | Chỉ cần khung lệnh + khung lớn kế tiếp | Tắt |
| ADX tối thiểu | ADX(14) khung lớn kế tiếp; 0 = tắt | 25 |
| Lọc MA200 ngày | BUY khi giá trên MA200 ngày, SELL khi dưới | Bật |
| Cần cả 2 Sto | Xu hướng cần cả Sto 8-5-3 và 13-13-5 | Tắt |
| Chỉ MACD+Sto | Bỏ tín hiệu MA5/10 | Tắt |
| Rủi ro mỗi lệnh (%) | Lot = rủi ro $ ÷ (khoảng SL × giá trị tick), như cBot | 1 |
| Bỏ lệnh nếu vượt | Lot tối thiểu mà rủi ro thực > max(rủi ro %, 1%) thì bỏ | Bật |
| **Cách chốt lời** | Không / **Fibonacci** / **ICT** | Fibonacci |
| Mức Fibo | Tự động ("hồi ít thì lên nhiều": hồi < 44% → 1.618, < 69% → 1.272, còn lại 1.0) hoặc cố định 1.0 / 1.272 / 1.618 / 2.0 | Tự động |
| Đo ở khung | Khung lệnh hoặc khung lớn kế tiếp | Khung lệnh |
| TP tối thiểu (R) | TP phải xa ít nhất k × rủi ro, không đủ thì không đặt TP | 1 |
| ICT: số nến tìm | Tìm đỉnh (BUY) / đáy (SELL) gần nhất **chưa bị quét** (thanh khoản) trong N nến | 300 |
| ICT: SD khi hết thanh khoản | Không còn thanh khoản phía trên → chiếu "độ lệch chuẩn" −x của con sóng tạo điểm vào; 0 = tắt | 1 |
| Chốt từng phần (%) | Chốt phần này ở TP1 rồi dời SL về hoà vốn, phần còn lại tới TP cuối; 0 = tắt | 0 |
| TP1 (R) | TP1 = giá vào + k × rủi ro | 1 |
| Cho phép tài khoản THẬT | Tắt = trên tài khoản thật chỉ hiện tín hiệu, không đặt lệnh | Tắt |

- **Fibonacci:** sóng A (đáy) → B (đỉnh đã xác nhận) → C (đáy hồi sau B); TP = C + tỉ lệ × (B − A). SELL đối xứng.
- **ICT** (theo "draw on liquidity"):
  (a) ưu tiên thanh khoản mạnh – **đỉnh bằng nhau (EQH)** chưa bị quét, **đỉnh ngày / tuần / tháng trước** chưa bị quét
  (khung lệnh dưới D1: đỉnh ngày trước; D1: tuần & tháng trước; W1: tháng trước) – lấy mức gần nhất ≥ 1R; không có thì
  đỉnh (pivot) gần nhất chưa bị quét; SELL đối xứng (đáy, sell-side liquidity).
  (b) giá đã ở trên mọi đỉnh → **chiếu SD −1** (hoặc −2, −2,5, −4 nếu chưa đủ 1R): TP = B + x × (B − A), A = đáy gần
  nhất đã xác nhận, B = đỉnh cao nhất từ A tới lúc vào lệnh.
  (c) tuỳ chọn **chốt từng phần**: chốt X% ở TP1 (1R), dời SL về hoà vốn, phần còn lại chạy tới TP cuối.
- Không có TP thì lệnh thoát khi: tín hiệu MACD+Sto ngược chiều ở khung lớn kế tiếp, giá cắt MA200 ngày ngược hướng,
  hoặc chạm SL.

## Lưu ý
- Bot chỉ ra quyết định khi nến khung lệnh **đã đóng**; vào lệnh ở giá mở nến mới.
- Giá MT5 (giờ máy chủ, nến tuần/ngày theo sàn) khác Yahoo một chút → lệnh có thể lệch vài nến so với web app.
- Kiểm định của StockPredict (Yahoo, 2014–2026): chiến lược này **chưa có lợi thế** so với vào lệnh ngẫu nhiên.
  Hãy backtest trên dữ liệu sàn của bạn, so cả khoảng dài, và chỉ chạy demo trước.
