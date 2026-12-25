# Công cụ dự đoán xu hướng giá (cổ phiếu VN, quốc tế, forex)

Dự đoán **Tăng / Giảm / Đi ngang** cho từng mã. Công cụ kết hợp:

| Nhóm | Dùng gì |
|---|---|
| Chỉ báo | **Stochastic**, **MACD**, **MFI** (dòng tiền), **ADX** (độ mạnh xu hướng) |
| SMC | Cấu trúc thị trường (BOS, CHoCH), Order Block, Fair Value Gap, quét thanh khoản |
| ICT | Vùng Premium/Discount, vùng OTE (hồi 62–79%), killzone London/New York (khung 15m, 1H) |
| LEVEL 1 | Xu hướng theo đỉnh/đáy, vị thế giá so với MA20 (80%), MACD, nến Heikin Ashi, đếm nhịp |
| Fibonacci | Hồi 23,6–78,6% và mở rộng 1–2. Chốt lời theo quy tắc "hồi ít thì lên nhiều" |

Mỗi yếu tố bỏ phiếu tăng hoặc giảm kèm trọng số. Kết quả là điểm từ **-100 đến +100**:
- trên +20 là Tăng;
- dưới -20 là Giảm;
- còn lại là Đi ngang.

Công cụ chấm trên nhiều khung thời gian rồi gộp lại:
- Chứng khoán: tháng (M), tuần (W), ngày (D).
- Forex: W, D, 4H, 1H, 15m.

> ⚠ Đây là công cụ hỗ trợ phân tích kỹ thuật, **không phải lời khuyên đầu tư**. Mục "Thử lại trên
> quá khứ" trong báo cáo cho biết tỉ lệ đúng trước đây của từng mã. Nên xem con số này trước khi tin vào tín hiệu.

## Chạy trên máy Windows
1. Bấm đúp `run.bat`. Lần đầu máy sẽ tự cài thư viện.
2. Gõ mã cần phân tích, ví dụ `FPT EURUSD XAUUSD`, rồi bấm Enter. Kết quả hiện ngay trên màn hình.
3. Nếu để trống rồi bấm Enter, công cụ phân tích mọi mã trong `ma.txt` và mở báo cáo `bao_cao/index.html`.

Chạy bằng lệnh:
```
py du_doan.py FPT HPG EURUSD --thu-lai     # phân tích, kèm thử lại trên quá khứ
py du_doan.py --tat-ca --bao-cao           # mọi mã trong ma.txt → bao_cao/
py du_doan.py --file gia.csv --ten ABC     # dùng file giá tự tải (CSV/Excel)
```

## Mã được hỗ trợ
- **Cổ phiếu VN**: `FPT`, `HPG`, `VNINDEX`… Công cụ lấy giá từ Vietcap. Nếu không lấy được thì dùng vnstock, sau đó đến Yahoo (`FPT.VN`).
- **Forex, vàng**: `EURUSD`, `GBPUSD`, `USDJPY`, `XAUUSD` (vàng, lấy theo hợp đồng tương lai GC=F).
- **Cổ phiếu quốc tế**: `AAPL`, `MSFT`… Nếu công cụ đoán sai loại mã, ghi rõ tiền tố: `vn:ABC`, `fx:EURUSD`, `us:IBM`.
- **File tự tải**: cần các cột Ngày, Mở, Cao, Thấp, Đóng, KL (tên tiếng Anh cũng được).

Giá Yahoo trễ khoảng 15 phút với cổ phiếu và vài phút với forex.

## Khuyến nghị mua toàn thị trường (HOSE, HNX, UPCoM)
```
py du_doan.py --quet-thi-truong              # quét ~1.500 mã (3–7 phút) → bao_cao/khuyen_nghi.xlsx, khuyen_nghi.md
py du_doan.py --quet-thi-truong --san HSX --gtgd 5 --von 200000000
```
- **Nguồn giá**: Vietcap (giá đã điều chỉnh cổ tức). Công cụ bỏ qua mã có giá trị giao dịch thấp hơn `--gtgd` tỷ đồng mỗi phiên (mặc định 1 tỷ).
- **Vùng mua đẹp** là nơi nhiều mức hỗ trợ trùng nhau (hợp lưu): Fibonacci hồi 0.5 / 0.618 / 0.705 (OTE) / 0.786,
  Order Block, FVG, MA20/MA50, đáy gần nhất.
  Vùng này dùng để đặt **cắt lỗ** (dưới vùng 0,5 ATR), không còn chờ giá về vùng mới mua.
- **Khuyến nghị** (theo bộ tham số đã kiểm định, xem mục "Kết quả kiểm định"):
  - **Mua**: điểm động lượng ≥ 50 và khung tuần tăng. Mua phiên sau, chốt lời = 3 × rủi ro, giữ tối đa 60 phiên.
  - **Gần đủ điều kiện**: điểm 35–50, hoặc đủ điểm nhưng khung tuần chưa tăng.
  - **Theo dõi**: động lượng chưa đủ mạnh.
  - **Không mua**: xu hướng giảm.
  Các giá đều được làm tròn theo bước giá của sàn.
- **Tầm giữ**:
  - Ngắn hạn: khung ngày, giữ 1–3 tháng, có xét thêm khung tuần.
  - Trung hạn: khung tuần, giữ 3–9 tháng, có xét thêm khung tháng.
- **Tín hiệu bán ở đỉnh** (chốt lời/thoát hàng, vì cổ phiếu VN không bán khống được). Công cụ đếm các dấu hiệu:
  - chạm Fibonacci mở rộng 1.272/1.618;
  - Stoch/MFI quá mua;
  - phân kỳ giảm MACD;
  - quét thanh khoản đỉnh cũ;
  - chạm Order Block/FVG giảm;
  - CHoCH giảm;
  - nến đảo chiều (râu trên dài, nhấn chìm giảm, mây đen);
  - đã chạy từ 3 nhịp tăng.

  Kết luận theo số dấu hiệu:
  - từ 3 dấu hiệu: **Chốt lời dần**;
  - từ 5 dấu hiệu, hoặc từ 3 dấu hiệu kèm CHoCH giảm: **Bán mạnh**;
  - 2 dấu hiệu: **Theo dõi đỉnh**.

  Kèm theo **vùng bán đẹp**: nơi hợp lưu kháng cự (Fibo mở rộng, đỉnh cũ, vùng cung).
- **Phân ngành** (19 ngành ICB cấp 2): lọc theo ngành, bảng **sức mạnh ngành** (điểm TB, % mã tăng/giảm, hiệu suất 20 phiên).
  Mã thuộc ngành Mạnh được +10 điểm khi xếp hạng, ngành Yếu bị −10 điểm (chỉ ảnh hưởng thứ tự xếp hạng).
- **Timing – dự kiến ngày chốt lời**:
  - **Theo tốc độ**: đo các nhịp tăng trước của chính mã đó (mỗi phiên đi được bao nhiêu ATR), từ đó suy ra số phiên
    để đi từ giá mua tới chốt lời. Kết quả là khoảng **sớm – thường – muộn**.
  - **Theo Fibonacci thời gian**: đáy hồi cộng 0.618 / 1 / 1.618 lần độ dài nhịp tăng trước.
  - Ngày tính theo phiên giao dịch: bỏ thứ 7, chủ nhật, chưa trừ ngày lễ.
  - **Kiểm định** trên 170 lệnh Mua chạm chốt lời:
    - Bản đầu đoán **nhanh hơn thực tế khoảng 2,7 lần** (dự kiến 5 phiên, thực tế trung vị 16 phiên).
    - Đã hiệu chỉnh: sớm ×1,45 / thường ×2,68 / muộn ×4,61. Kiểm tra trên nửa dữ liệu còn lại: khoảng 53% lệnh nằm trong
      khoảng dự kiến, sai số trung vị 7,5 phiên. Đoán cố định "16 phiên" cho mọi lệnh sai 9 phiên, nên mức cải thiện là nhỏ.
    - Fibonacci thời gian lệch xa hơn: thực tế dài gấp khoảng 6 lần. Công cụ chỉ hiện để tham khảo.
  - Hiện ở: thẻ khuyến nghị, bảng Nên mua (cột "Dự kiến chốt lời"), tab Danh mục (số phiên còn lại), TradingView
    (đường dọc kèm nhãn số phiên).
- **Tính lãi**: nhập số vốn → số cổ phiếu (lô 100), tiền và % lãi khi chạm chốt lời, tiền lỗ khi chạm cắt lỗ.
  Đã trừ phí mua 0,15%, phí bán 0,15% và thuế bán 0,1%.

## Thông tin doanh nghiệp & báo cáo tài chính (nguồn: Vietcap)
```
py du_doan.py --doanh-nghiep FPT HPG     # hồ sơ, sức khỏe tài chính, xuất BCTC ra bao_cao/<MÃ>_tai_chinh.xlsx
```
- **Hồ sơ**: tên, ngành, vốn hóa, số cổ phiếu, ngày niêm yết, giới thiệu, % sở hữu nước ngoài/nhà nước,
  cao/thấp 52 tuần, **cổ đông lớn & ban lãnh đạo**.
- **Khuyến nghị của CTCK** (Vietcap Securities): MUA/NẮM GIỮ/BÁN, giá mục tiêu, ngày. Đây là ý kiến của bên thứ ba.
- **Báo cáo tài chính**: Kết quả kinh doanh, Cân đối kế toán, Lưu chuyển tiền tệ. Lấy 5 năm và 8 quý gần nhất,
  đơn vị tỷ đồng. Hỗ trợ đủ doanh nghiệp thường, ngân hàng, chứng khoán và bảo hiểm.
- **Chỉ số**: P/E, P/B, P/S, EV/EBITDA, ROE, ROA, biên lợi nhuận, nợ vay/vốn chủ, cổ tức. Ngân hàng có thêm NIM, nợ xấu, CASA.
- **Sức khỏe tài chính 1–5★** = trung bình 4 mục:
  - Tăng trưởng: lợi nhuận và doanh thu 4 quý so với 4 quý trước.
  - Sinh lời: ROE. Đang lỗ thì 1★.
  - An toàn: nợ vay/vốn chủ. Ngân hàng tính vốn chủ/tổng tài sản.
  - Định giá: P/E hiện tại so với chính mã đó trong 3 năm.

  Điểm chỉ dùng các báo cáo **đã công bố** tính đến thời điểm chấm (theo ngày công bố), nên dùng được cho backtest.
- **Ảnh hưởng tới khuyến nghị mua**: sức khỏe từ 4 trở lên được +10 điểm; từ 2 trở xuống bị −10 điểm;
  doanh nghiệp đang lỗ bị −15 điểm. Các điểm này chỉ ảnh hưởng thứ tự xếp hạng.
- **Hồ sơ mở rộng**: ban lãnh đạo, công ty con & liên kết (nguồn CafeF), lịch sử trả cổ tức (tiền mặt / cổ phiếu),
  sự kiện (ĐHCĐ, phát hành, niêm yết bổ sung), giao dịch nội bộ. **Công ty kiểm toán**: chưa có nguồn lấy tự động
  (TCBS chặn truy cập tự động).
- **Web app**:
  - Tab Tra cứu có 5 mục: Kỹ thuật / Doanh nghiệp / Tài chính / Chỉ số / **Tin tức**, kèm nút tải Excel.
  - Tab **Bộ lọc** lọc theo P/E, ROE, tăng trưởng lợi nhuận, nợ, sức khỏe, CTCK, cùng khuyến nghị kỹ thuật.

## Tin tức
- **Tin theo mã**: lấy từ Google News, tổng hợp nhiều báo, kèm tin và công bố của doanh nghiệp (nguồn Vietcap).
- **Tab "Tin thị trường"** có 4 nhóm, tự làm mới mỗi 15 phút, lọc được theo nguồn, đánh giá và từ khóa/mã:
  - **Chứng khoán**: CafeF, Vietstock, VnExpress Kinh doanh.
  - **Kinh tế trong nước**: CafeF Vĩ mô và Ngân hàng, Vietstock Vĩ mô và Kinh tế.
  - **Kinh tế thế giới**: CafeF và Vietstock Quốc tế, BBC Business và MarketWatch (tiếng Anh).
  - **Chủ đề vĩ mô** (theo Google News): lãi suất, tỷ giá USD, Fed, giá vàng, giá dầu, xuất nhập khẩu, lạm phát, đầu tư công.
- **Tự gắn mã** khi tiêu đề nhắc tới mã (HPG) hoặc tên công ty (Hòa Phát, Techcombank…).
- **Nhãn Tích cực / Tiêu cực**: gắn theo từ khóa, ví dụ "lãi kỷ lục", "trúng thầu" / "thua lỗ", "bị phạt", "thủng đáy".
  Đây chỉ là gợi ý, có thể sai.
- **Tab Danh mục**: hiện tin mới của các mã đang giữ và cảnh báo khi có tin tiêu cực.

## Kết quả kiểm định & tham số đang dùng (cập nhật 19/11/2026)
**Backtest 20 năm**: 1.517 mã đang niêm yết, bỏ mã đã hủy niêm yết. Chỉ xét những thời điểm mã đủ thanh khoản
(GTGD ≥ 1 tỷ/phiên **tại lúc đó**). Kết quả: 891 mã, 82.870 điểm tín hiệu, 04/2006 – 11/2026.
- **Chỉnh tham số** trên giai đoạn 2006–2019, thử 1.200 bộ tham số.
- **Kiểm tra** trên giai đoạn 2020–2026, là dữ liệu không dùng để chỉnh.
- Lãi đã trừ phí mua/bán 0,15% và thuế 0,1%.

| Mỗi lệnh (trung bình) | 2006–2019 (chỉnh) | **2020–2026 (kiểm tra)** |
|---|---:|---:|
| Mua ngẫu nhiên, giữ 60 phiên | −1,7% | +2,3% |
| Tham số cũ | −0,4% | −0,1% |
| **Tham số mới (đang dùng)** | **+1,6%** | **+3,6%** (2.245 lệnh, thắng 44%, giữ TB 42 phiên) |

Quy tắc **Mua** hiện tại (`dudoan/khuyen_nghi.py`):
- Điểm tính theo trọng số "động lượng": MACD 2,5; Stoch 1,5; MFI 1,5; ADX 1,5; Heikin Ashi 1; Đỉnh/đáy 1; SMC 1.
- Điểm tổng = (2 × điểm khung ngày + điểm khung tuần) / 3, phải **≥ 50**, và **khung tuần đang tăng**.
- **Mua ngay phiên sau**, không chờ giá về vùng mua.
- **Cắt lỗ** dưới vùng hỗ trợ 0,5 ATR (không có vùng hỗ trợ thì lấy giá − 1 ATR). **Chốt lời = 3 × rủi ro**.
  **Giữ tối đa 60 phiên.**
- Mức "Gần đủ điều kiện": điểm 35–50, hoặc đủ điểm nhưng khung tuần chưa tăng.
- Sức khỏe tài chính và ngành mạnh/yếu **chỉ ảnh hưởng thứ tự xếp hạng**, vì lọc theo hai yếu tố này không cải thiện kết quả.
- Khung tuần (trung hạn) dùng cùng quy tắc nhưng **chưa được kiểm định riêng**.

**Tín hiệu bán ở đỉnh**: không dấu hiệu nào dự báo giá giảm ổn định qua cả hai giai đoạn. Ví dụ: có từ 4 dấu hiệu,
giá 20 phiên sau giảm 53% số lần ở giai đoạn 2006–2019, nhưng chỉ 50% ở giai đoạn 2020–2026. Công cụ chỉ giữ tín hiệu
này làm **cảnh báo tham khảo**.

> Kết quả quá khứ không đảm bảo tương lai. Công cụ chỉ hỗ trợ phân tích, không phải lời khuyên đầu tư.

## Web app trên điện thoại
`web_app.py` là web app có 4 tab:
- **Khuyến nghị**: gồm 3 chế độ xem:
  - **Nên mua**: bảng xếp hạng mua, có thể nhập số vốn để tính lãi/lỗ;
  - **Bán ở đỉnh**: các mã đang ở vùng đỉnh, kèm vùng bán đẹp;
  - **Sức mạnh ngành**.

  Có thể lọc theo sàn, ngành, mức tín hiệu và thanh khoản.
- **Tra cứu**: gõ mã bất kỳ để xem khuyến nghị, vùng mua và máy tính lãi/lỗ, có biểu đồ vuốt và phóng to được.
- **Danh mục**: nhập mã, giá mua và số lượng. App tính lãi/lỗ hiện tại (sau phí, thuế) và gợi ý
  Giữ / Chốt lời / **Bán ở đỉnh** / Cắt lỗ. Kèm theo giá bán đề xuất, tiền lãi nếu bán ở giá đó và mức cắt lỗ động.
- **Theo dõi**: các mã trong `ma.txt`, tự làm mới mỗi giờ.

Ở mục "⚙ Cài đặt chung" có thể chọn tầm giữ (ngắn hạn/trung hạn) và số vốn mỗi lệnh.

**Cách 1 – chạy trên máy tính, xem bằng điện thoại cùng Wi-Fi:**
1. Bấm đúp `run_web.bat`.
2. Trên điện thoại, mở địa chỉ *Network URL* hiện trong cửa sổ đen (dạng `http://192.168.x.x:8501`).

**Cách 2 – đưa lên mạng miễn phí (Streamlit Community Cloud), mở được ở bất cứ đâu:**
1. Vào https://share.streamlit.io và đăng nhập bằng tài khoản GitHub.
2. Bấm **Create app**, chọn **Deploy a public app from GitHub**, rồi điền:
   - Repository: `AIVIETNAM-AIO-Hoanganhpv/stockpredict`
   - Branch: `main`
   - Main file path: `co_phieu/web_app.py`
3. Mở **Advanced settings** và chọn Python **3.12**.
4. Bấm **Deploy**. Đợi vài phút là có đường link dạng `https://....streamlit.app`.
5. Mở link trên điện thoại. Nếu muốn có biểu tượng trên màn hình chính: trên iPhone bấm *Chia sẻ → Thêm vào MH chính*, trên Android bấm *⋮ → Thêm vào màn hình chính*.

Mẹo:
- Nếu repo để Private, trong phần **Settings → Sharing** của app có thể chỉ cho phép một số email được xem.
- App miễn phí sẽ "ngủ" nếu vài ngày không ai mở. Khi đó chỉ cần bấm nút đánh thức trên trang.

## Backtest trên TradingView
Xem `tradingview/HUONG_DAN.md`. Bạn dán file `tradingview/du_doan_xu_huong.pine` vào Pine Editor, rồi xem kết quả ở tab Strategy Tester.

## Tự động trên GitHub
Tệp `.github/workflows/du_doan_co_phieu.yml` cho GitHub tự chạy **mỗi giờ, từ thứ 2 đến thứ 6**. Mỗi lần chạy, GitHub phân tích các
mã trong `ma.txt` rồi lưu báo cáo vào thư mục `co_phieu/bao_cao/`. Muốn đổi danh sách mã thì sửa `ma.txt`.
Xem bảng tóm tắt tại `co_phieu/bao_cao/README.md`. Muốn xem biểu đồ, tải các tệp HTML về rồi mở bằng trình duyệt.

## Cấu trúc
```
du_doan.py           chạy bằng lệnh
web_app.py           web app (Streamlit) cho điện thoại; run_web.bat để chạy trên máy
tradingview/         bản Pine Script để backtest trên TradingView
ma.txt               danh sách mã chạy tự động
dudoan/chi_bao.py    MA, MACD, Stoch, MFI, ADX, ATR, Heikin Ashi
dudoan/cau_truc.py   đỉnh/đáy, SMC (BOS/CHoCH/OB/FVG/thanh khoản), ICT (killzone), đếm nhịp
dudoan/fibo.py       Fibonacci hồi / mở rộng, chọn điểm chốt lời
dudoan/phan_tich.py  chấm điểm từng khung, gộp đa khung, thử lại quá khứ
dudoan/du_lieu.py    tải dữ liệu (Yahoo, vnstock, CSV/Excel)
dudoan/bao_cao.py    báo cáo HTML + biểu đồ, Markdown, Excel
dudoan/khuyen_nghi.py vùng mua đẹp, khuyến nghị, tính lãi/lỗ, đánh giá danh mục
dudoan/quet.py       quét toàn thị trường VN, xếp hạng
dudoan/co_ban.py     hồ sơ doanh nghiệp, BCTC, chỉ số, sức khỏe tài chính, cổ tức, sự kiện, nội bộ, công ty con
dudoan/tin_tuc.py    tin tức (Google News, CafeF, Vietstock, VnExpress), gắn mã, nhãn tích cực/tiêu cực
dudoan/kiem_dinh.py  backtest tín hiệu
du_lieu_ma/ma_vn.csv danh sách mã HOSE/HNX/UPCoM (tự cập nhật)
tests/               kiểm tra bằng dữ liệu giả lập
```

## Biểu đồ GreenView có giá VN
- Bấm đúp `chay_greenview.bat`: mở GreenView (thư mục `greenview/`) với giá cổ phiếu VN thật và khuyến nghị của công cụ.
  Chương trình chạy một máy chủ nhỏ chỉ trong máy này (http://127.0.0.1:8765), lấy giá hộ trình duyệt.
- Trong web app: mục chi tiết một mã › bật **Xem bằng GreenView**.
- Giá VN: Vietcap, khi bị chặn (VD: Streamlit Cloud báo 403) tự chuyển sang VNDirect.

## Web app (bản gọn, 4 mục)
- **🏠 Hôm nay**: thị trường chung đang tăng/giảm + 5 mã điểm cao nhất, ghi rõ NÊN MUA / CHỜ / CHƯA NÊN MUA, kèm giá mua,
  cắt lỗ, chốt lời, ngày dự kiến; mã nên cân nhắc chốt lời nếu đang giữ.
- **🔍 Tra cứu mã**: thẻ kết luận 1 dòng + độ tin cậy (các lần công cụ báo Mua chính mã đó trước đây và kết quả,
  cùng kết quả kiểm định toàn thị trường); bên dưới là Biểu đồ (có GreenView), Doanh nghiệp, Tin tức, Chi tiết chỉ báo.
- **💼 Danh mục của tôi**: mã đang giữ + danh sách theo dõi.
- **🧰 Nâng cao**: bảng khuyến nghị đầy đủ, theo ngày, bộ lọc cơ bản, tin thị trường.
- Khi Vietcap chặn (bản online), giá lấy từ VNDirect; phần Doanh nghiệp hiện bản tóm tắt từ VNDirect.

## Kế hoạch rõ ràng cho từng mã (web app)
Mỗi mã có: **điểm mua** (giá mở cửa phiên sau + vùng mua đẹp), **cắt lỗ**, **chốt lời** (giá, %, số tiền theo vốn,
đã trừ phí/thuế), **ngày dự kiến chạm chốt lời**, **lãi kỳ vọng theo kiểm định** và **vì sao** (các chỉ báo ủng hộ ✔ /
phản đối ✖). Mã chưa đủ điều kiện vẫn có kế hoạch nhưng ghi "THAM KHẢO – CHƯA VÀO" và điều kiện còn thiếu.
Mã đang giữ (Danh mục): Giữ / Chốt lời / Cắt lỗ + mức cắt lỗ, chốt lời và lý do. Hàm: `khuyen_nghi.giai_thich`.

## Điểm mô hình học máy (thử nghiệm) 🤖
`dudoan/mo_hinh.py` + `mo_hinh_model.json` (cây quyết định LightGBM chuyển sang JSON, chạy bằng numpy/pandas).
Nghiên cứu 19/11/2026 (`nghien_cuu/mo_hinh_hoc_may_RESULT.md`), kiểm tra ngoài mẫu 2020–2026, mua 10 mã điểm cao nhất
mỗi 20 phiên so với mua đều mọi mã thanh khoản:
- Tín hiệu Mua hiện tại của công cụ: **−0,9%/20 phiên** so với mua ngẫu nhiên (chỉ hơn 1/7 năm).
- Quy tắc đơn giản (đà tăng, gần đỉnh 52 tuần): không hơn ngẫu nhiên.
- Mô hình học máy: **≈ +1%/20 phiên**, dương cả 7 năm nhưng bằng chứng YẾU (t ≈ 1,7–2,1; lợi thế chủ yếu ở mã nhỏ;
  từng mã riêng chỉ thắng ~50% – cần đa dạng ≥ 10 mã; đã thử ~30 biến thể nên có thể do may).
→ Chỉ hiện như một cột tham khảo, KHÔNG dùng để ra quyết định mua. Theo dõi thêm vài tháng để tự kiểm tra.

## Kết quả backtest 19/11/2026 (vốn 1 tỷ đồng / 10.000 USD, chọn tham số 2008–2019, kiểm tra 1 lần 2020–2026)
| Cách | Lãi/năm | Sụt giảm tối đa |
|---|---|---|
| **Lọc pha thị trường + mua đều mã thanh khoản** (đang dùng trong app) | **+16,0%** | **−22%** |
| Lọc pha + 2 ngành mạnh nhất | +19,5% (kém ổn định) | −23% |
| Dài hạn: 2 ngành mạnh khi pha tốt, bán khi giá tháng < MA10 tháng | +14,7% | −30% |
| Mua & giữ đều các mã thanh khoản | +9,9% | −60% |
| LEVEL 1 (D+W+M) | +6,7% | −35% |
| Tuần/tháng, cắt lỗ sát, R:R 1:10–1:30 | −1,3% | −43% |
| Quy tắc mua cũ (không lọc pha) | −3,0% | −58% |
| Forex kế hoạch app: 15m/1H | −98% (cháy tài khoản) | |
| Forex 4H/D/W/M | không hơn chọn chiều ngẫu nhiên | |

Chi tiết: thư mục `nghien_cuu/` (`*_RESULT.md`, `*_SPEC.md`). Không cách chốt lời nào (biên độ, Fibo, timing, Stoch, MACD,
bán dần) tốt hơn cách đơn giản; mọi cách đều bán thấp hơn đỉnh thật 10–25%. Dữ liệu thiếu mã đã huỷ niêm yết → mọi con số
đều đẹp hơn thực tế. Lãi suất VN chưa có dữ liệu lịch sử (dùng lãi suất Mỹ, tỷ giá thay thế).

- Pha thị trường: `dudoan/chu_ky.py` (tính trong bản quét hằng ngày → `bao_cao/chu_ky.json`); khi pha xấu mọi mã "Mua"
  chuyển thành "Theo dõi – chờ" (`khuyen_nghi.ap_pha`).
- LEVEL 1: `dudoan/level1.py` (D/W/M, lệnh vị thế 30% / xác nhận 70%, bán 50% khi đóng dưới MA điều kiện).
- Forex: `dudoan/forex.py` (lot theo công thức cBot, `KIEM_DINH` cho từng khung).

## Backtest từng mã (19/11/2026) – `bao_cao/ket_qua_tung_ma.json`, `nghien_cuu/backtest_tung_ma_RESULT.md`
~1.500 mã VN + vàng, BTC, 20 mã Mỹ; chứng khoán đánh khung TUẦN và THÁNG. Mã VN thanh khoản (trung vị mỗi mã):
MACD+Sto tuần +0,3%/năm, tháng +0,5%; 2MA tuần +1,6%, tháng +1,4% – mua & giữ +6,1–6,7%/năm (nhưng sụt giảm −82% so với −22…−58%).
Chỉ 27–33% số mã thắng mua & giữ. Vàng, BTC, cổ phiếu Mỹ: không công thức nào thắng mua & giữ.
Chọn mã theo kết quả nửa đầu lịch sử KHÔNG giúp nửa sau (tương quan −0,3…+0,1) → "mã hợp công thức" chỉ là may.
Trong app: tra cứu mã → "📊 Backtest các công thức trên chính mã này". GreenView: chiến lược "Khoá học — Công thức 2 đường MA"
và "Khoá học — MACD + Sto" (Chỉ báo › StockPredict) vẽ từng lệnh + bảng Kiểm tra chiến lược.

## Giá từ MT5 (forex / vàng / coin) – chỉ trên máy Windows

1. Mở MT5, đăng nhập tài khoản.
2. Bấm đúp `co_phieu/cai_mt5.bat`: cài thư viện `MetaTrader5` và kiểm tra kết nối, in ra tên mã tìm được
   (EURUSD → EURUSD.m, XAUUSD → GOLD…). Dò sai thì ghi tay vào `co_phieu/mt5_ma.json`, ví dụ `{"XAUUSD": "GOLD.i"}`.
3. Từ đó `run_web.bat`, `run.bat`, `chay_greenview.bat` tự lấy giá forex/vàng/coin từ MT5 (đủ khung 15m → tuần);
   MT5 tắt thì tự dùng Yahoo. Web app ghi rõ "Giá lấy từ MT5".

Bản web online (Streamlit Cloud) và GitHub Actions chạy trên Linux nên KHÔNG dùng được MT5 (vẫn dùng Yahoo).

## Báo tín hiệu về Discord

- **Trên GitHub (mỗi giờ, giá Yahoo):** Discord → Cài đặt kênh → Tích hợp → Webhook → Sao chép URL. GitHub repo →
  Settings → Secrets and variables → Actions → New repository secret: tên `DISCORD_WEBHOOK_URL`, giá trị là URL.
  Workflow `.github/workflows/bao_discord.yml` chạy phút 11 mỗi giờ (chạy tay: Actions → Báo tín hiệu Discord → Run workflow).
- **Trên máy Windows (giá MT5):** tạo file `co_phieu/discord_webhook.txt` chứa URL webhook, rồi bấm đúp
  `co_phieu/cai_lich_discord.bat` (tạo lịch Task Scheduler chạy mỗi giờ + gửi 1 tin thử). Máy phải bật và MT5 phải mở.
  Tin gửi từ máy ghi `[MT5]`, từ GitHub ghi `[GitHub · Yahoo]`; chạy cả hai có thể nhận tin trùng (giá 2 nguồn lệch nhỏ).
- Báo: lệnh BUY/SELL mới hoặc đóng lệnh (forex/vàng/coin, khung 1H/4H/D/W), pha thị trường VN đổi, tín hiệu LEVEL 1
  cổ phiếu VN (tuần/tháng), tóm tắt mỗi ngày sau 16h30. Không bao giờ đưa URL webhook lên GitHub (file đã nằm trong .gitignore).

## Giá cổ phiếu VN từ SSI FastConnect Data (trên máy của bạn)

1. Lấy **ConsumerID** và **ConsumerSecret** trên iBoard SSI (mục FastConnect Data / API).
2. Tạo file `co_phieu/ssi_key.txt`: dòng 1 là ConsumerID, dòng 2 là ConsumerSecret. File này nằm trong `.gitignore`,
   không bao giờ lên GitHub. Đừng gửi key qua chat.
3. Bấm đúp `co_phieu/thu_ssi.bat` để kiểm tra kết nối (in ra số phiên và giá cuối của FPT).
4. Từ đó `run_web.bat`, `run.bat`, `chay_greenview.bat` lấy giá cổ phiếu VN từ SSI trước (khung ngày, và 1H/15m dựng
   từ nến 1 phút ~3 tháng gần nhất); SSI lỗi thì tự dùng Vietcap → VNDirect như cũ (lỗi thì tạm bỏ qua SSI 10 phút).
   Tắt SSI: đặt biến môi trường `STOCKPREDICT_KHONG_SSI=1`.

Bản web online và GitHub Actions không có key nên vẫn dùng Vietcap/VNDirect.
