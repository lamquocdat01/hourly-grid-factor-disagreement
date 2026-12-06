# DESIGN P1b — O15 pilot mở lối (ghi 04-12-2026, trước khi chạy Việc 2–3)
**KHÁM PHÁ — 10 BA của S0 × năm lịch địa phương 2019–2022.** Không 2023, không 43 BA chưa nhìn, không EU, không S7. Mã kiểm năm/BA như P1. Seed 20261203 (không có bước ngẫu nhiên).
Dữ liệu dùng (đã có từ P1, không tải thêm): `_data\O15\factors_2019_2022.parquet`, `profiles_2019_2022.parquet`, `s3_eia_2019_2022.parquet` (EIA-930 phát theo nhiên liệu), **`oge_fuel_hourly_2019_2022.parquet`** (OGE phát và CO2e theo giờ, gộp về 9 nhóm nhiên liệu EIA-930). Không dùng dữ liệu nhà máy giờ.

## 1. Nguồn mới
Suất nhiên liệu của OGE cho BA-năm, nhóm f (9 nhóm EIA-930; "Other" = gộp biomass/geothermal/waste/other như S3o; "Unknown" = gộp than + khí + dầu), r = Σ CO2e_f / Σ phát_f (phát OGE không cắt, như S3o):
- **S3o** (như P1): r_f năm. Tái lập từ hai file trên; phải khớp cột S3o của P1 (sai lệch tuyệt đối ≤ 1e-12 kg/MWh, nếu không: báo số).
- **S3h:** r_f(m, h) theo **tháng địa phương × giờ địa phương** (288 ô). Ô thiếu (Σ phát_f ≤ 0 hoặc không hữu hạn trong ô) → dùng r_f năm. Nhóm có r_f năm không hữu hạn → quy tắc S3o (fossil gộp cho than/khí/dầu, 0 cho còn lại).
- **S3d:** r_f(t) theo **từng giờ** (trần). Giờ có phát_f(t) ≤ 0 hoặc không hữu hạn → dùng r_f(m, h) của S3h.
- Cả ba: hệ số giờ = Σ_f G^EIA_f(t) · r_f / Σ_f G^EIA_f(t) (G cắt âm về 0, như S3r/S3o); giờ S3r thiếu → thiếu.
- **S2h, S2a** (cho trục (d) của phân rã): phát OGE theo nhóm (cắt âm) × r_f(m, h) / × r_f năm (S2a của P1).
- Theo nhiên liệu: **S3h_gas** (chỉ khí theo r(m, h), còn lại r năm), **S3h_coal** (chỉ than).

## 2. Kiểm "chỉ đổi thời điểm"
Trung bình năm có trọng số phát EIA-930 của S3h và S3d so với S3o: |lệch| ≤ 1 % ở mỗi BA-năm. Không đạt → báo, BA-năm đó **không dùng cho A1** (cờ `level_check_fail`).

## 3. Phần CS được khép (Việc 2)
- Giờ giữ lại = mặt nạ P1 ({S1, S2, S3r, S3o} đủ) và S3h, S3d đủ. Tải BDG2 (50), dời 10 %, khối 2/4/6 h, công thức `p0_pilot.gshift` (như P1).
- Phương án giữ (ngưỡng trọng yếu 10 %) xác định **theo S2** (nguồn tham chiếu, chung cho mọi cặp): m_j = |ΔE_S2,j| ≥ 0,10 · max_j m_j, theo từng hồ sơ.
- CS của cặp (S2, X) cho phương án j: |ΔE_S2 − ΔE_X| / |(ΔE_S2 + ΔE_X)/2| (= (max − min)/|mean| với hai nguồn). CS_p = trung vị trên phương án giữ; **CS_med** = trung vị CS_p trên 50 hồ sơ.
- **Phần khép** của X ∈ {S3h, S3d, S3h_gas, S3h_coal}: K_X = 1 − CS_med(S2, X)/CS_med(S2, S3o), mỗi BA-năm-khối. Báo trung vị 4 năm (bỏ BA-năm `level_check_fail`, `gate_fail` của P1 báo kèm).
- Phụ: cùng phép trên hệ số chuẩn hoá (chia trung bình năm của chính nó).
- **A1 (CP1):** thay hệ số nhiên liệu năm (S3o) bằng hệ số nhiên liệu theo tháng × giờ (S3h) khép ≥ 50 % CS giữa S2 và S3o ở ≥ 3 BA (trung vị 4 năm, khối 4 h). Đạt → vế "hệ số nhiên liệu cố định" vào thông điệp chính. Trượt → bỏ vế đó; bài đi theo B + C, xét lại bậc ở CP2.

## 4. Trục (d) trong phân rã thời điểm
Giữ phân rã P1 (a, b, c Shapley, chiếu lên V = P_S1 − P_S3r trên hồ sơ tháng × giờ chuẩn hoá) và tách phần dư r của P1 (S2a → S2) thành **d = S2h − S2a** (suất năm → suất tháng × giờ) và **r' = S2 − S2h**. Tổng a + b + c + d + r' = ‖V‖ (hằng đẳng). Báo thêm d trên số phát EIA-930: S3h − S3o. Ghi chú: chỉ số T và S3h cùng thang tháng × giờ nên d đo đúng phần mà suất tháng × giờ giải thích; phần trong ô nằm ở r'.

## 5. B1 — luật phân giải (Việc 3)
- BA-năm-khối (2/4/6 h), nguồn lõi {S1, S2, S3r}, BDG2, dời 10 %, phương án giữ theo ngưỡng 10 % của P1 (m_j = trung bình lõi |ΔE|). Cho mỗi phương án: lợi ích b_j = trung bình lõi ΔE_j / E_p (% E năm của hồ sơ, E_p = trung bình lõi), BD_j = |trung bình ΔE_j| / (max − min) ΔE_j.
- **Ngưỡng của hồ sơ:** θ_p = lợi ích lớn nhất trong các phương án giữ có b_j > 0 và BD_j < 1 (tức mọi phương án có lợi ích > θ_p đều BD ≥ 1 — xử lý được trường hợp không đơn điệu); không có phương án như vậy → θ_p = 0. **Ngưỡng BA-năm-khối** θ = trung vị θ_p trên 50 hồ sơ. Báo thêm tải phẳng.
- **Ổn định:** CV = độ lệch chuẩn (ddof 0)/trung bình của θ (khối 4 h) qua 4 năm; trung bình = 0 → ổn định. CV ≤ 0,5 → ổn định.
- **B1 (CP1):** với mỗi BA, mức giảm tối thiểu (% E năm) để tuyên bố dời tải phân giải được (BD ≥ 1) giữa các nguồn lõi; ổn định qua 4 năm ở ≥ 7/10 BA.
- Hồ sơ mẫu (i)–(iii) của P1: trung vị lợi ích (% E, `e3_archetypes.csv` cột `dE_mean_pct_E_med`) > θ (4 h) của BA-năm? → cột `archetype_above_threshold`.

## 6. Tái lập
Chạy lại Việc 2–3 với tag `_rerun`, so sha256. File này băm vào `DESIGN_P1b_O15.sha256` trước khi chạy.
