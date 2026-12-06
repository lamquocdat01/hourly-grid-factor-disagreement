# DESIGN P1 — O15 Level or timing? (ghi 04-12-2026, trước khi chạy Việc 3–7)
**KHÁM PHÁ — tập 10 BA của S0 × năm lịch địa phương 2019–2022. Không có kết quả nào ở đây là xác nhận.**
Trạng thái lúc ghi: đã tải EIA-930 BALANCE 2019–2021, eGRID2019/2020/2021 (chỉ kiểm tên sheet và cột); OGE `results_2019/2020/2021.zip` đang tải, chưa mở. Chưa tính số nào trên 2019–2021. Số 2022 đã biết từ S0/P0 (tập đã nhìn).

## 0. Phạm vi cứng
- BA = {CISO, ERCO, PJM, MISO, NYIS, ISNE, SWPP, BPAT, LDWP, PACE}; năm = năm lịch địa phương 2019, 2020, 2021, 2022 (múi giờ như PREREG S0 §1). Mã kiểm `set(local_year) == {Y}` và `set(BA) ⊆ S0` ở mọi bước (như `p0_pilot.py`). Không 2023, không BA khác, không EU.
- Seed 20261203 (không có bước ngẫu nhiên mới trong P1; chọn 50 hồ sơ BDG2 giữ nguyên S0).
- Mọi bảng báo **có và không có BPAT, LDWP** (CP0 Q5).

## 1. Định nghĩa (chép PLAN v1 §2)
- **Nguồn:** S1 OGE tiêu thụ; S2 OGE phát; S3r EIA-930 × hệ số nhiên liệu eGRID subregion; S3o EIA-930 × hệ số nhiên liệu suy từ OGE; S4 eGRID năm (baseline); S7 CO2 giờ của EIA. Electricity Maps chỉ thêm khi license đã xác nhận.
- **Chênh mức (L):** (max − min)/trung bình của hệ số trung bình năm giữa các nguồn giờ, cho một BA-năm. Bằng chênh Scope 2 năm của tải phẳng.
- **Chênh thời điểm:** tính trên hệ số đã chia cho trung bình năm của chính nó.
- **Phương án dời tải:** dời một phần năng lượng ngày từ khối a sang khối b; cỡ khối 2, 4, 6 giờ; cộng 3 hồ sơ mẫu ghi trước ở P1.
- **Độ phân tán tuyên bố (CS):** với một phương án, (max − min)/|trung bình| của mức giảm ΔE giữa các nguồn. Chỉ tính cho phương án vượt ngưỡng trọng yếu.
- **Tỉ số lợi ích / bất đồng:** |trung bình ΔE| / (max − min) của ΔE.
- Phụ: hối tiếc tương đối và tuyệt đối, Kendall τ, tỉ lệ đổi dấu.

## 2. Dựng hệ số từng năm Y (Việc 2)
- Đúng quy tắc PREREG S0 §2 (cột `_for_electricity_adjusted`, CO2e, kg/MWh, giờ UTC bắt đầu giờ), thay "2022" bằng Y: eGRID năm Y cho S3r (subregion, trọng số PLNT Y), S4 (BA `BAC2ERTA` năm Y; subregion `SRC2ERTA`); OGE `results_Y.zip` cho S1, S2, S3o. eGRID không có hệ số mức BA năm nào → ghi rõ, dùng subregion.
- Thêm cho E2 (cùng quy ước nhiên liệu của `b2_oge.py`): **S2e** = phát theo nhiên liệu giờ của OGE (`power_sector_data` hourly, gộp về 9 nhóm EIA-930, cắt âm về 0) × hệ số nhiên liệu eGRID subregion (như S3r); **S2a** = cùng phát OGE × hệ số nhiên liệu năm suy từ OGE (như S3o).
- Tên cột OGE từng năm → `P1\sources_by_year.csv`; khác 2022 → bảng ánh xạ, không đoán.
- **Cổng tái lập từng năm:** trung bình năm có trọng số phát của S2 so với eGRID BA cùng năm, |lệch| ≤ 10 %. Năm 2022 phải ra đúng `s0\gate_reproducibility.csv` và hệ số giờ trùng `factors_2022.parquet` (sai lệch tuyệt đối lớn nhất ≤ 1e-9 trên S1, S2, S3r, S3o). BA-năm không đạt → đánh dấu `gate_fail` trong mọi bảng.
- **Hồ sơ tải năm Y:** 50 meter BDG2 của S0 (hình dạng 2017), ghép (tuần ISO ≤ 52, thứ ISO, giờ) như S0; năm 2022 phải trùng `profiles_2022.parquet`. Chuẩn hoá 1 MWh trên giờ giữ lại. Tải phẳng = 1/H.
- **Giờ giữ lại:** bỏ giờ thiếu ở bất kỳ nguồn nào trong {S1, S2, S3r, S3o} (bằng mặt nạ S0 cho 2022). S2a, S2e thiếu thêm giờ → chỉ bỏ trong E2, đếm và báo.

## 3. E1 — mức / thời điểm (Việc 3)
- μ_s = trung bình hệ số giờ trên giờ giữ lại (= E tải phẳng). **L** = (max − min)/mean của μ trên lõi {S1, S2, S3r}. Từng cặp: |μ_a − μ_b|/((μ_a + μ_b)/2). So S4: μ_s / S4_BA − 1.
- Chuẩn hoá: fn_s(t) = f_s(t)/μ_s. Hồ sơ tháng × giờ: P_s(m, h) = trung bình fn_s trên giờ có tháng địa phương m, giờ địa phương h (288 ô).
- **Chỉ số thời điểm chính T** (dùng cho G1, E2, M1): T = max trên 3 cặp lõi của sqrt(mean_{m,h} (P_a − P_b)²). Không phụ thuộc thiết kế dời tải.
- Phụ: tương quan Pearson giờ nhỏ nhất giữa cặp lõi (hệ số gốc); RMS chênh chuẩn hoá giờ lớn nhất (định nghĩa P0); 1 − τ_min (khối 4 h, 10 %, BDG2, trung vị hồ sơ).
- **Ổn định:** Spearman thứ hạng 10 BA giữa các năm kề (2019–20, 2020–21, 2021–22), riêng cho L và cho T; Spearman(L, T) từng năm. Báo thêm n = 8 (bỏ BPAT, LDWP).
- **G1 (CP0):** thứ hạng 10 BA trên trục mức và trên trục thời điểm giữ qua các năm (Spearman giữa hai năm kề ≥ 0,7 ở ≥ 2 trong 3 cặp năm, cho mỗi trục); tương quan giữa hai trục |ρ| < 0,5 ở ≥ 3 trong 4 năm. Không đạt → bản đồ là đặc điểm của một năm, bài phải báo theo dải năm.
- Kiểm: 2022 khớp `P0\pilot_level_timing.csv` ở `level_gap_D1flat`, `hourly_corr_min`, `timing_rms_norm_max`, `timing_gap_1_minus_tau` (≤ 1e-9).
- Hình: bản đồ (L log, T) có đường nối 4 năm từng BA; nhiệt đồ tháng × giờ của P_S2 − P_S3r cho PJM, ISNE, CISO (năm 2022 và trung bình 4 năm).

## 4. E2 — phân rã theo phương pháp (Việc 4)
Mạng tổ hợp (cơ sở, hệ số nhiên liệu, số phát/gán nhà máy):
| Ô | (a) cơ sở | (b) hệ số nhiên liệu | (c) số phát & gán nhà máy | Nguồn |
|---|---|---|---|---|
| 1 | phát | eGRID subregion | EIA-930 | S3r |
| 2 | phát | OGE (năm, BA) | EIA-930 | S3o |
| 3 | phát | eGRID subregion | OGE theo nhiên liệu | S2e |
| 4 | phát | OGE (năm, BA) | OGE theo nhiên liệu | S2a |
| 5 | phát | OGE giờ, mức nhà máy | OGE | S2 |
| 6 | tiêu thụ | OGE | OGE | S1 |
| — | tiêu thụ | eGRID / OGE năm | EIA-930 | **trống** (không có MRIO cho tổ hợp này) |
- Bước: **b** (eGRID → OGE) và **c** (EIA-930 → OGE) dựng được theo hai thứ tự (1→2→4 và 1→3→4) → phần Shapley b = ½[(2−1) + (4−3)], c = ½[(3−1) + (4−2)]; **tương tác** = (4−3) − (2−1). **r** (dư) = 5 − 4: biến thiên giờ của suất phát thải trong cùng nhiên liệu và gộp nhóm nhiên liệu của OGE. **a** = 6 − 5 (một thứ tự; tổ hợp trung gian trống).
- **Mức:** x_s = μ_s / μ̄, μ̄ = trung bình μ trên lõi {S1, S2, S3r}. Chênh hai đầu mút Δ = x_S1 − x_S3r = a + b + c + r (đúng hằng đẳng, telescoping; không dùng max − min). Báo thêm đường thứ tự của prompt S3r → S3o → S2 → S1 (b; c + r; a).
- **G3 (CP0):** ba trục phương pháp giải thích ≥ 80 % chênh mức ở ≥ 7/10 BA (theo trung vị các năm). **Đo bằng** ES = (|a| + |b| + |c|)/(|a| + |b| + |c| + |r|) mỗi BA-năm; trung vị 4 năm ≥ 0,80. Phụ: |r|/L; ES trên cặp xác định L (cặp max–min, phân rã theo các bước nằm giữa hai nguồn đó).
- **Thời điểm:** vector V = P_S1 − P_S3r (288 ô); vector bước v_k (Shapley cho b, c như trên). Đóng góp c_k = mean(v_k · V)/‖V‖, ‖x‖ = sqrt(mean x²); Σ c_k = ‖V‖ đúng. ES_T như ES. Báo thêm ‖v_k‖ từng bước.
- **Ca nhà máy:** Centralia (BPAT), Intermountain (LDWP): mã BA trong `plant_static_attributes` của OGE từng năm (`ba_code`, `ba_code_physical`; OGE dựng từ EIA-860 — EIA-860 gốc bị robots chặn, xem log) + câu nguồn ≤ 2 dòng (EIA-930 about: pseudo-tie / dynamic schedule; tài liệu OGE); không có câu → `UNVERIFIED`. **Tính lại L sau khi chuyển riêng nhà máy:** bỏ nhà máy khỏi OGE (S2) và bỏ lượng than tương ứng khỏi EIA-930 của BA nếu nhà máy là nhà máy than duy nhất của BA trong OGE (S3r) → L_gen' = chênh {S2', S3r'}; S1 không tính lại được (cần MRIO) → báo L_core' với S1 giữ nguyên và ghi giới hạn. Dùng dữ liệu giờ mức nhà máy nếu zip có; không có → làm trên trung bình năm có trọng số phát cho cả trước và sau (so cùng định nghĩa).
- **PJM:** mỗi năm: phân rã phương sai phần thời điểm của S2 − S3r theo nhiên liệu (phương pháp `p0_diag.py`), hồ sơ giờ trong ngày P_S2 − P_S3r (chuẩn hoá); ổn định = tương quan Pearson hồ sơ giờ giữa các năm kề và thứ hạng phần nhiên liệu.

## 5. E3 — tuyên bố dời tải (Việc 5)
- Khối 2 / 4 / 6 h trên lưới giờ địa phương bắt đầu 00:00; mọi cặp có thứ tự (132 / 30 / 12 phương án). Dời 10 % năng lượng ngày (độ nhạy 20 %), giới hạn 90 % khối a, công thức `p0_pilot.gshift` (= `b3_compute.shift_delta`).
- Hồ sơ mẫu (giờ địa phương, cố định): (i) 18–22 → 00–04; (ii) 18–22 → 10–14; (iii) 14–18 → 06–10; dời 10 % (20 % độ nhạy), cùng công thức.
- Tải: 50 hồ sơ BDG2 (chính) và tải phẳng (cùng bảng).
- **Ngưỡng trọng yếu:** với mỗi hồ sơ, m_j = trung bình trên nguồn lõi của |ΔE_j|; giữ phương án có m_j ≥ 0,10 · max_j m_j (độ nhạy 0,25).
- CS_j = (max_s ΔE_js − min_s ΔE_js)/|mean_s ΔE_js|, s ∈ {S1, S2, S3r}. Mỗi hồ sơ: CS_p = trung vị CS_j trên phương án giữ. **CS_med(BA, năm, khối)** = trung vị CS_p trên 50 hồ sơ. Tỉ lệ CS ≥ 25 %, ≥ 50 % gộp trên (hồ sơ, phương án giữ).
- **Lợi ích / bất đồng:** ở mức phương án BD_j = 1/CS_j (hằng đẳng). Báo BD tại phương án tốt nhất đồng thuận j* = argmax_j mean_s ΔE_js của từng hồ sơ; trung vị trên hồ sơ. Hình: lợi ích tốt nhất đồng thuận (kg/MWh-năm) so với bất đồng (max − min ΔE tại j*), mỗi BA-năm một điểm (khối 4 h).
- Phụ: hối tiếc tương đối/tuyệt đối (định nghĩa P0: lớn nhất trên 6 cặp có thứ tự), tuyệt đối còn tính theo % E năm (trung bình E lõi); τ_min; tỉ lệ đổi dấu; lợi ích tốt nhất theo từng nguồn max_j ΔE_js (kg/MWh-năm và % E_s).
- **G2 (CP0):** số BA có độ phân tán tuyên bố trung vị ≥ 25 % trên ≥ 2 trong 3 cỡ khối và ≥ 3 trong 4 năm. ≥ 3 BA → trục thời điểm vào thông điệp chính; 1–2 BA → viết có điều kiện, nêu tên BA; 0 BA → luật xét lại Q7. Tính trên BDG2, 10 %, ngưỡng 10 % (chính); báo cùng bảng tải phẳng, 20 %, ngưỡng 25 %.
- **Luật xét lại Q7:** đọc là **cả bốn** PJM, MISO, ERCO, ISNE có CS_med < 25 % trên ≥ 2/3 cỡ khối ở ≥ 3/4 năm → bỏ trục thời điểm khỏi thông điệp chính.
- Kiểm: 2022, khối 4 h, 10 %, ngưỡng 0 → trung vị τ_min và trung vị hối tiếc khớp `P0\pilot_regret.csv` (threshold 0) ≤ 1e-9.

## 6. M1 — luật báo cáo nháp (Việc 6)
- Mỗi BA-năm: mức cao ⇔ L ≥ 5 %; thời điểm cao ⇔ CS_med ≥ 25 % trên ≥ 2 cỡ khối (BDG2, 10 %, ngưỡng 10 %). Ô: một nguồn là đủ / báo dải cho tổng Scope 2 / báo dải cho tuyên bố dời tải / cả hai. Đếm BA giữ nguyên ô qua 4 năm.
- S4: E_S4 = S4_BA(Y) × 1 MWh; lệch E_S4/E_s − 1 với từng nguồn giờ, trung vị BDG2 và tải phẳng; S4 nằm trong [min, max] của E lõi hay không.

## 7. S7 (Việc 7)
So trên CO2 (S1, S2, S3r bản CO2 cùng quy ước) với S7 phát và tiêu thụ: vị trí so với dải lõi theo μ và theo T; nguồn lõi gần nhất; L và CS khi thêm S7. Không có S7 → G4 "chưa đo".
- **G4 (CP0):** S7 nằm trong hay ngoài dải của S1–S3, theo mức và theo thời điểm. Không có ngưỡng đạt/trượt.

## 8. Cổng tổng (CP0)
G1 và G3 đạt, G2 không rơi nhánh "0 BA" → Q1, đi P2. Còn lại → vòng mở lối trước mọi đề xuất khác.

## 9. Tái lập
Chạy lại Việc 3–7 với tag `_rerun`, so sha256 từng file kết quả. File này băm sha256 vào `DESIGN_P1_O15.sha256` trước khi chạy Việc 3.
