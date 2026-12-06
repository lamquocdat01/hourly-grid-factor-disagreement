# PREREG P2 — O15 "Same method, different data" (băm 04-12-2026, trước khi mở dữ liệu xác nhận)
Nguồn:
- Bản nháp `P1b\PREREG_P2_DRAFT_O15.md`, sửa theo `CP1b_DECISION_O15_20261204.md` (Q1 có điều kiện; bỏ H4/H5; S7 là nguồn phụ).
- Định nghĩa: `P1\DESIGN_P1_O15.md` (CS, L, T, ES, ES_T, mặt nạ, khối, ngưỡng) và `P1b\DESIGN_P1b_O15.md` (S3h, S3d, phần khép K, θ, d + r').

Lúc băm, chưa tải, giải nén hay mở bất kỳ dữ liệu 2023, dữ liệu của 43 BA chưa nhìn, hay S7. Lần mở đầu tiên được ghi vào `P2\access_log.csv`.

## 0. Dữ liệu và tập
- **Bản OGE:** Zenodo record 22052851, "v0.8.0 (Versions 2005-2025 early release)". Cùng record với các zip 2019–2022 của P1; md5 khớp, kể cả `results_2022.zip` = 5954cf52….
- **Kiểm 2023 theo tên file** (Việc 1.1, `https://zenodo.org/api/records/22052851/files`, robots cho phép `/api/records/*/files`, đọc 04-12-2026 15:17): **có `results_2023.zip`** (1 192 063 512 byte, md5 `61874c65f71bfd3c4d63cbac7822fa82`). Chưa tải. Vậy tập (a) dùng đúng nguồn như P1; nhánh "(a) = CHƯA CHẠY" không cần.
  - Nếu tải thất bại sau 20 lần thử, hoặc md5 sai: (a) = CHƯA CHẠY. Khi đó H1 chỉ xét (b), và luật bậc đọc "đạt một trong hai" nếu H1(b) đạt, "trượt cả hai" nếu H1(b) trượt.
- **(a):** năm lịch địa phương 2023 × 10 BA của S0 (CISO, ERCO, PJM, MISO, NYIS, ISNE, SWPP, BPAT, LDWP, PACE).
- **(b):** 43 BA trong `P1\unseen_ba_metadata.csv` × năm lịch địa phương 2019–2023: AECI, AVA, AZPS, BANC, CHPD, CPLE, CPLW, DOPD, DUK, EPE, FMPP, FPC, FPL, GCPD, GVL, HST, IID, IPCO, JEA, LGEE, NEVP, NWMT, PACW, PGE, PNM, PSCO, PSEI, SC, SCEG, SCL, SEC, SOCO, SPA, SRP, TAL, TEC, TEPC, TIDC, TPWR, TVA, WACM, WALC, WAUW.
  - BA thiếu file OGE hoặc cột EIA-930 ở năm nào thì BA-năm đó "không có dữ liệu" (đếm như bị loại, lý do `no_data`).
- **Đầu vào khác:**
  - EIA-930 BALANCE 2023 (hai file sáu tháng).
  - eGRID2023 (bản đầu tiên trên trang EPA; ghi tên file vào `download_log.csv`).
  - S7: file BA của EIA Hourly Electric Grid Monitor.

## 1. Dựng nguồn (giống hệt P1/P1b)
- **Nguồn:** S1, S2, S3r, S3o, S2e, S2a, S4 theo `P1\DESIGN_P1_O15.md` §2. S3h, S3d, S2h theo `P1b\DESIGN_P1b_O15.md` §1. Năm Y dùng eGRID năm Y.
- **Mã:** P2 gọi đúng các hàm đã băm ở §8 (`p1_build.load_eia`, `egrid_rates`, `oge_year`, `map_year`; `b2_eia_egrid.build_s3`; `b3_profiles.shape2017`/`qualifying`; `p1_analysis.prep`, `mh_profile`, `rms`, `gshift_sets`, `cs_stats`; `p0_pilot.gshift`, `stats`; `p1b_analysis.annual_rates`, `cell_rates`, `hourly_rates`, `factor`, `cs_pair`).
  - Hằng phạm vi (`BAS`, `YEARS`, `EGRID`, `TZ`) được **gán lại lúc chạy** trong `code\p2_*.py`; không sửa file nào.
  - Phần thân vòng lặp của `p1_analysis.main` và `p1b_analysis.main` được chép sang `p2_analysis.py` để chạy theo BA-năm. **Kiểm tương đương:** chạy `p2_analysis` trên 10 BA × 2019–2022 (dữ liệu khám phá) phải ra đúng các cột tương ứng của `P1\e1_level_timing.csv`, `e2_decomp_level.csv`, `e2_decomp_timing.csv`, `e3_claim_spread.csv`, `P1b\a1_fixed_factor.csv`, `b1_resolution.csv` (≤ 1e-9).
- **Múi giờ BA chưa nhìn** (đọc từ EIA-930 khi dựng): tập độ lệch (giờ địa phương − giờ UTC) của BA trong BALANCE 2019. {−5, −4} → America/New_York; {−6, −5} → America/Chicago; {−7, −6} → America/Denver; {−8, −7} → America/Los_Angeles; {−7} → America/Phoenix. Khác các tập trên → BA bị loại (`tz_unknown`). 10 BA của S0 giữ `common.TZ`.
- **Tải:** cùng 50 hồ sơ BDG2 của S0 (hình dạng 2017), ghép theo (tuần ISO ≤ 52, thứ ISO, giờ địa phương của BA) bằng `map_year`; chuẩn hoá 1 MWh trên giờ giữ lại. Thêm tải phẳng.
- **Kiểm dựng:** đường ống P2 dựng lại 10 BA × 2022 phải khớp `factors_2019_2022.parquet` (S1, S2, S3r, S3o, S2e, S2a; sai lệch tuyệt đối ≤ 1e-12).

## 2. Luật loại BA-năm suy biến (áp như nhau cho mọi tập, kể cả (a))
Một BA-năm bị loại nếu **bất kỳ** điều kiện nào dưới đây đúng. Báo đủ mọi lý do áp dụng (một BA-năm có thể có nhiều lý do).
| Mã | Điều kiện |
|---|---|
| `low_mean` | trung bình năm (trên giờ có giá trị trong năm địa phương) của bất kỳ nguồn lõi S1, S2, S3r < 20 kgCO2e/MWh |
| `missing_hours` | > 5 % số giờ của năm lịch địa phương (8760/8784) thiếu (NaN hoặc không có dòng) ở bất kỳ nguồn lõi nào |
| `gate_fail` | cổng tái lập: \|trung bình năm có trọng số phát của S2 / eGRID `BAC2ERTA` cùng năm − 1\| > 10 %, hoặc eGRID không có hệ số mức BA cho BA-năm đó |
| `few_options` | trung vị (trên 50 hồ sơ BDG2) số phương án giữ ở khối 4 h (dời 10 %, ngưỡng trọng yếu 10 %) < 5 |
| `no_data` / `tz_unknown` | như §0, §1 |

- BA ở tập (b) còn < 3 năm hợp lệ trong 2019–2023 → **không vào mẫu số của H1(b)**.
- Báo số BA và BA-năm bị loại theo từng lý do (`P2\exclusions.csv`).
- Khác P1: P1 giữ BA-năm `gate_fail` có cờ, P2 loại. Tập khám phá không chạy lại.

## 3. Giả thuyết chính (ngưỡng nguyên văn)
Điều kiện chung: BDG2 50 hồ sơ, dời 10 %, ngưỡng trọng yếu 10 %, nguồn lõi {S1, S2, S3r}. CS_med theo `P1\DESIGN` §5. "BA-năm đạt" ⇔ CS_med ≥ 25 % trên ≥ 2/3 cỡ khối (2, 4, 6 h).
- **H1(a):** ≥ 5/10 BA của S0 là BA-năm đạt năm 2023.
  - BA-năm bị loại được tính là **không đạt**: mẫu số giữ 10. Báo kèm tỉ lệ trên mẫu số hợp lệ.
- **H1(b):** ≥ 40 % BA chưa nhìn đạt.
  - BA đạt ⇔ có ≥ 3 năm đạt trong số năm hợp lệ 2019–2023.
  - Mẫu số N = số BA còn ≥ 3 năm hợp lệ.
  - Quyết định theo tỉ lệ điểm; báo kèm khoảng tin cậy Wilson 95 %.
- **H2:** tỉ số R = CS_med(hệ số chuẩn hoá) / CS_med(hệ số gốc), khối 4 h, nằm trong [0,8; 1,25] ở ≥ 80 % BA-năm.
  - Tính trên BA-năm hợp lệ của (a) ∪ (b) có L < 50 %.
  - Quyết định trên tập gộp; báo riêng (a), (b).
- **H3:** hai vế, đều phải đạt. Đơn vị là BA, lấy trung vị trên các năm hợp lệ của tập xác nhận; (a) ∪ (b) gộp.
  - (i) ES (mức) ≥ 0,8 ở ≥ 80 % BA.
  - (ii) ES_T < 0,5 ở ≥ 80 % BA nhiệt điện.
  - "BA nhiệt điện" ⇔ trung vị qua năm hợp lệ của tỉ phần (BAGENACL + BAGENAOL + BAGENAGS)/BANGENAN trong eGRID cùng năm, mức BA, ≥ 60 %. Thiếu cột eGRID → không xếp loại, báo.
  - Mô tả kèm, không kiểm: ở BA nhiệt điện, tách r = d + r'.
- **Không có H4, H5** (P1b: A1 trượt 0/10, B1 trượt 6/10).
- **Mọi bảng:**
  - Báo có và không có BPAT, LDWP; quyết định theo bản đủ.
  - BA-năm `gate_fail` đã bị loại theo §2, nên trong bảng xác nhận cờ luôn bằng False. Cột vẫn giữ để đối chiếu với P1.

## 4. Luật bậc (CP1b, ghi trước)
| H1(a) | H1(b) | Nhánh |
|---|---|---|
| ĐẠT | ĐẠT | Giữ Q1, ES&T |
| ĐẠT | TRƯỢT | Vòng mở lối, rồi xét Q1 venue khác (JIE, E&B) |
| TRƯỢT | ĐẠT | Như trên |
| TRƯỢT | TRƯỢT | Vòng mở lối trước mọi đề xuất hạ bậc |
| CHƯA CHẠY | ĐẠT / TRƯỢT | Đọc như "đạt một trong hai" / "trượt cả hai" |

Luật xét lại theo nội dung:
- H1 trượt ở cả (a) và (b): bỏ trục thời điểm khỏi thông điệp chính.
- H1 chỉ đạt ở (a): viết có điều kiện, nêu tên BA.
- H2 trượt: không viết "bất đồng tuyên bố là hiệu ứng thời điểm".
- H3(ii) trượt: bỏ câu "trong nhóm nhiên liệu".
- Kết quả âm báo nguyên văn. Không đổi ngưỡng sau khi mở dữ liệu.

## 5. Phân tích phụ (mô tả, không quyết định)
- L và tổng Scope 2 (E tải phẳng) theo BA; S4 (eGRID năm) so với dải lõi.
- T, 1 − τ, hối tiếc, BD tại phương án tốt nhất, hồ sơ mẫu (i)–(iii).
- S3h/S3d: phần khép K (khối 4 h, quy tắc P1b gồm cả cờ `level_check_fail`). Kiểm xem phát hiện âm "K < 50 % ở mọi BA" có lặp lại không.
- θ (P1b §5) và tiêu chí ổn định tuyệt đối mới: khoảng θ qua năm hợp lệ ≤ 0,5 điểm % E. Tiêu chí này **đề xuất sau khi thấy dữ liệu khám phá**, chỉ mô tả.
- M1 cho mọi BA-năm (ô theo L ≥ 5 % và CS ≥ 25 % trên ≥ 2 khối); số BA giữ nguyên ô.
- S7 (§6).
- Hình:
  1. CS theo BA, có đường 25 %, tách khám phá và xác nhận.
  2. Bảng xếp ô M1 theo BA.
  3. S7 so với dải lõi.

## 6. S7 — CO2 giờ của EIA (phụ, G4 cũ)
- **Nguồn và phạm vi:**
  - Nguồn: file BA của EIA Hourly Electric Grid Monitor (sheet dữ liệu giờ đã công bố), cho 10 + 43 BA. Theo `P1b\a2_methods_survey.md`: tỉ trọng nhiên liệu × hệ số CO2 năm cố định, **CO2 trực tiếp** (không phải CO2e), có cả phát và tiêu thụ.
  - Mỗi file chứa toàn bộ lịch sử. Chỉ giữ năm lịch địa phương 2019–2023 trong bộ nhớ; không lưu năm khác.
- **Ghép thời gian:** "UTC Time at End of Hour" − 1 h = giờ UTC bắt đầu (như EIA-930), lọc năm địa phương.
- **Đại lượng:**
  - S7g = CO2 phát / phát ròng.
  - S7c = CO2 tiêu thụ / nhu cầu.
  - Đơn vị kg CO2/MWh. Nếu file có sẵn cột cường độ thì dùng cột đó, đổi đơn vị.
- **So sánh:**
  - S7g với S2 bản CO2 (`generated_co2_rate_lb_per_mwh_for_electricity_adjusted`); S7c với S1 bản CO2 (`consumed_co2_rate_…_adjusted`).
  - Vị trí của S7 trong dải lõi CO2e: so μ sau khi nhân tỉ số CO2e/CO2 năm của OGE cùng BA-năm, và so T.
  - L và CS khi thêm S7 vào lõi.
- Không có ngưỡng đạt/trượt.

## 7. Tái lập và tự kiểm
- Chạy lại Việc 3 với tag `_rerun`, so sha256.
- Băm PREREG không đổi và phải sớm hơn dòng đầu tiên của `access_log.csv`.
- Băm mã khoá (§8) phải khớp lúc kết thúc.
- 10 BA × 2022 khớp P1.
- Không có dữ liệu thô BDG2, khoá API hay email trong folder đề tài.
- Seed 20261203; không có bước ngẫu nhiên.

## 8. Mã khoá (sha256 lúc băm)
| File | sha256 |
|---|---|
| `code\p1_analysis.py` | caba91e5ed0cea20e8ef7994c5d0c220fe4a94de3eb45704a0c9df8c95fcf20b |
| `code\p1b_analysis.py` | 58fc32229a486559bb8fbaf00c1af561391d3cb59425f207e411f73120e5c70d |
| `code\common.py` | e71dbe3338b4f87e41ef2ec9c73830472ec86ec7fdd8ba0559410ae83a1d5d36 |
| `code\p0_pilot.py` | 928c2a85012e91664bf682ce3375c2a432fdcc5c8105491c3b43664d3d39647a |
| `code\p1_build.py` | 20d428e0f4355d13c8ddf1fd9f634c22a4a4f3c5f251becab1778b9deec11bb8 |
| `code\b2_eia_egrid.py` | 5d2a0355c6b51149f215df6e227cc44f69f3f9a159b330f636897a052dea7524 |
| `code\b3_profiles.py` | b6d80d498138f8b5f3b6bf7324da16c251e3d3901775665db2655a13cdce0721 |

## 9. Miller 2023 và tài liệu chưa đọc
- Miller 2023 đã đọc toàn văn (P1b Việc 1): K3 = CHẠM MỘT PHẦN.
- Sarhan 2023 và ACEEE 2026 `328_0959` chưa đọc. Theo CP1b, chúng **không chặn** băm: chúng ảnh hưởng phần novelty, không ảnh hưởng tính hợp lệ của phép xác nhận. Đọc trước P3.
