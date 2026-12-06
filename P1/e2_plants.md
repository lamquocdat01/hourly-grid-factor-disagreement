# E2.3 — Ca nhà máy: Centralia (BPAT), Intermountain (LDWP) · KHÁM PHÁ (10 BA × 2019–2022)
Số liệu: `e2_plants.csv`, `plant_ba_codes.csv`, `gate_by_year.csv`. Mã: `code\p1_build.py`, `code\p1_analysis.py`.

## 1. Mã BA của nhà máy từng năm
EIA-860 gốc (`eia.gov/electricity/data/eia860/archive/xls/…`) bị robots.txt chặn (`Disallow: /*archive/`) → **việc tay**. Dùng `plant_static_attributes.csv` của OGE từng năm (OGE dựng từ EIA-860; là nguồn thứ cấp).
| Nhà máy | 2019 | 2020 | 2021 | 2022 | Bang | data_availability |
|---|---|---|---|---|---|---|
| Transalta Centralia (3845), than | ba_code BPAT / physical BPAT | BPAT / BPAT | BPAT / BPAT | BPAT / BPAT | WA | cems_and_eia |
| Intermountain Power Project (6481), than | LDWP / LDWP | LDWP / LDWP | LDWP / LDWP | LDWP / LDWP | UT | cems_and_eia |

## 2. Lý do có nguồn
| Lý do | Đoạn gốc (≤ 2 câu) | URL | Áp cho |
|---|---|---|---|
| EIA-930 cho phép BA báo phát điện khác ranh giới vật lý | "Net generation might include the output of generating units outside the BA's tie line boundaries or might exclude the output of internal units dispatched by other systems." | https://www.eia.gov/electricity/930-content/about.html (đọc 04-12-2026, mục Pseudo-ties and dynamic scheduling) | Cả hai (cơ chế khả dĩ) |
| OGE gán nhà máy theo BA **thương mại** (EIA-860), EIA-930 theo **vật lý** | "Thus, in the OGE dataset, all references to `ba_code` represent commercial balancing authorities. However, … `ba_code_physical` is not yet used in the data pipeline until we can better understand how it relates to the EIA-930 data." | OGE docs, `Aggregating Data to Balancing Authority.md` (bản lưu `_data\O15\oge_docs\`, repo singularity-energy/open-grid-emissions) | Cả hai |
| Danh mục tổ máy mà mỗi BA gộp vào EIA-930 (Form EIA-930A, Schedule 2/4: pseudo-tie, dynamic import) | "Since 2023, each BA that reports to EIA-930 also files Form EIA-930A, an annual inventory of the generators reflected in its EIA-930 data" | cùng file OGE docs | **Chỉ có từ 2023 → không mở ở P1** (cấm năm 2023); việc cho P2/việc tay |
| Vì sao EIA-930 BPAT báo 0 MWh than dù Centralia có ba_code_physical = BPAT | — | — | **UNVERIFIED** (cần EIA-930A Schedule 2/4 của BPAT hoặc ghi chú BA) |
| Vì sao than IPP trong EIA-930 LDWP thấp hơn OGE năm 2022 (4,04 so với 5,51 TWh) trong khi 2019–2021 khớp (7,57/7,56; 6,78/6,76; 7,42/7,58) | — | — | **UNVERIFIED** |

## 3. Một nhà máy giải thích bao nhiêu (chuyển riêng nhà máy ra khỏi BA)
Bỏ nhà máy khỏi OGE (S2, theo giờ, CO2e = CO2 giờ × tỉ số CO2e/CO2 năm của nhà máy) và bỏ cột than EIA-930 của BA (nhà máy chiếm 100 % than OGE của BA ở cả 8 BA-năm). L_gen = |S2 − S3r|/trung bình; S1 không tính lại được (cần MRIO).
| BA-năm | Phần CO2e OGE của nhà máy | L_gen trước | L_gen sau | Phần L_gen giải thích |
|---|---|---|---|---|
| BPAT 2019 | 65,1 % | 1,097 | 0,269 | **75 %** |
| BPAT 2020 | 61,3 % | 1,208 | 0,510 | 58 % |
| BPAT 2021 (gate_fail) | 53,1 % | 0,986 | 0,357 | 64 % |
| BPAT 2022 | 49,7 % | 0,967 | 0,415 | 57 % |
| LDWP 2019 | 63,9 % | 0,123 | 0,238 | −93 % (tăng) |
| LDWP 2020 | 63,2 % | 0,124 | 0,160 | −29 % |
| LDWP 2021 | 67,5 % | 0,120 | 0,131 | −9 % |
| LDWP 2022 | 58,0 % | 0,205 | 0,144 | 30 % |

**Đọc:** BPAT — Centralia giải thích 57–75 % chênh mức phía phát; phần còn lại là khí (Coyote Springs II có `ba_code_physical` = AVA, xem `P0\pilot_diagnosis.md`). LDWP — **Intermountain không phải nguyên nhân chính**: 2019–2021 than EIA-930 khớp OGE, chuyển nhà máy ra còn làm chênh tăng; chênh mức LDWP chủ yếu là **trục cơ sở** (tiêu thụ thấp hơn phát: a = −19 đến −38 % của trung bình lõi, `e2_decomp_level.csv`), tức LDWP nhập điện sạch hơn phần phát của mình. Kết luận P0 "Intermountain = 58 % CO2e" đúng về tỉ phần nhưng không giải thích L.

## 4. Cổng tái lập BPAT 2021 (không đạt)
S2 BPAT 2021 có trọng số phát = 87,5 kg/MWh so với eGRID2021 75,2 (+16,4 %). Phát điện OGE = eGRID (101,563 TWh, khớp tới 0,001) và đủ 8.760 giờ → **không phải lỗi đơn vị hay múi giờ**. Chênh nằm ở Centralia 2021: OGE 4,72 Mt CO2e trên 3,11 TWh (1.517 kg/MWh), eGRID2021 `PLCO2EQA` 3.837.606 short ton = 3,48 Mt (≈ 1.118 kg/MWh) → +1,24 Mt ≈ toàn bộ chênh BA (12,3 kg/MWh × 101,6 TWh = 1,25 Mt). Vì sao OGE cao hơn (CEMS giờ so với EIA-923): `UNVERIFIED`. BPAT-2021 gắn `gate_fail` trong mọi bảng.
