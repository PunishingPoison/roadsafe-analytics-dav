# B.M.S. COLLEGE OF ENGINEERING
*(An Autonomous Institution Affiliated to VTU, Belagavi)*  
**Post Box No.: 1908, Bull Temple Road, Bengaluru – 560 019**  
**DEPARTMENT OF MACHINE LEARNING**  
**Academic Year: 2026–2027 (Session: Sep 2026 – Jan 2027)**  

## DATA ANALYSIS AND VISUALIZATION (24AM5PCDAV)
### ALTERNATIVE ASSESSMENT TOOL (AAT) – LAB

# "RoadSafe Analytics: Data-Driven Road Accident Analysis and Risk Intelligence Platform"

**Submitted by:**

| Field | Details |
| :--- | :--- |
| **Student Name** | Team Member 1: `[Enter Name]` <br> Team Member 2: `[Enter Name]` |
| **USN** | Team Member 1: `[Enter USN]` <br> Team Member 2: `[Enter USN]` |
| **Semester & Section** | `[Enter Semester & Section]` |
| **Student Signature** | Team Member 1: `__________________` <br> Team Member 2: `__________________` |

**Valuation Report (to be filled by the faculty):**
- **Faculty In-charge:** Prof. Renuka Devi K
- **Faculty Signature with date:** `__________________` | **Score:** `______ / 30`

---

## Table of Contents

| Ch. No. | Title |
| :---: | :--- |
| 1 | Introduction |
| 2 | Objectives |
| 3 | Dataset Overview |
| 4 | Methodology (Data Preprocessing) |
| 5 | Data Cleaning and Preparation |
| 6 | Impact of Data Cleaning |
| 7 | Code & Power BI Dashboard Construction |
| 8 | Output & Visual Analysis |
| 9 | Summary, Conclusion & References |

---

## Chapter 1: Introduction

Road traffic collisions remain one of the most persistent public-safety and urban-planning challenges worldwide, generating severe human loss, medical burden, and economic disruption. Understanding how collision severity varies across time of day, weather, road geometry, vehicle types, and geographic regions requires systematic analysis of multi-table incident records rather than isolated summary counts.

National road safety repositories such as the UK Department for Transport (DfT) **STATS19** open dataset record rich, police-reported detail across three linked tables—collisions, casualties, and vehicles—spanning over two million rows across a five-year window (`2021–2025`). However, exploring such large relational datasets directly in flat spreadsheets or static notebooks creates critical analytical pitfalls:
1. **One-to-Many Join Inflation:** Joining collisions directly to casualties or vehicles duplicates parent collision rows whenever multiple people or vehicles are involved, inflating incident totals.
2. **Hidden Sentinel Missingness:** Official STATS19 files encode missing or unknown attributes as `-1` rather than blank cells, distorting averages, correlations, and category distributions if left untreated.
3. **Browser & Memory Scale Limits:** Loading 255+ MB of raw CSV files directly into client memory degrades interactive filtering and geographic mapping.

To address these challenges, the project **"RoadSafe Analytics: Data-Driven Road Accident Analysis and Risk Intelligence Platform"** implements an end-to-end local analytics workflow: raw ingestion and auditing with Python and DuckDB, structured cleaning and feature engineering into Parquet/CSV deliverables, a 10-stage interactive web dashboard (Next.js, TypeScript, Apache ECharts, and Leaflet), and a dedicated **7-page interactive Power BI Desktop dashboard** built from the cleaned star-schema CSV exports.

---

## Chapter 2: Objectives

- To ingest, validate, and audit the official 5-year (`2021–2025`) UK DfT STATS19 collision, casualty, and vehicle CSV datasets.
- To prevent one-to-many (`1:N`) join inflation by preserving normalized table grains and constructing a verified `1:1` collision-level summary table (`collision_agg` / `collision_analysis`).
- To perform systematic data cleaning—handling `-1` sentinel codes, corrupted numeric entries, date/time parsing, and Great Britain WGS84 coordinate bounds—while retaining genuine statistical outliers.
- To engineer derived analytical features (year, month, season, weekend indicator, time-of-day band, age groups, age bins, and Great Britain police-force regions).
- To apply statistical analysis covering estimates of location and variability (mean, median, mode, standard deviation, variance, quartiles, IQR, skewness), Pearson and Spearman correlations, and Chi-square tests with Cramér's *V*.
- To design and build both a local analytical web platform and a **7-page Power BI Desktop dashboard** adhering to the five **Gestalt principles** (Proximity, Similarity, Continuity, Closure, Figure-Ground) and the DAV (`24AM5PCDAV`) Units 1–5 syllabus.

---

## Chapter 3: Dataset Overview

The project uses the official **UK Department for Transport (DfT) – Road Safety Open Data (STATS19)** five-year release covering **2021–2025**:

- **Source:** https://www.gov.uk/government/statistical-data-sets/road-safety-open-data
- **Geographic Scope:** Great Britain (England, Scotland, and Wales across 44 police forces and 370 ONS local authority district codes). *(Note: STATS19 is Great Britain incident-level data rather than country-level global WHO data, and no synthetic or incompatible global observations were joined.)*

| Dataset File | Raw Dimensions | Unique `collision_index` | Table Grain & Role |
| :--- | :---: | :---: | :--- |
| `dft-road-casualty-statistics-collision-last-5-years.csv` | **513,801 × 44** | 513,801 | **Parent Fact/Dimension (`1`)**: 1 row per reported road collision |
| `dft-road-casualty-statistics-casualty-last-5-years.csv` | **652,821 × 24** | 513,801 | **Child Table (`N`)**: 1 row per injured person |
| `dft-road-casualty-statistics-vehicle-last-5-years.csv` | **937,265 × 32** | 513,801 | **Child Table (`N`)**: 1 row per involved vehicle |

**Key Features Analyzed:**
- **Identifiers & Temporal:** `collision_index` (primary/foreign key), `collision_year`, `date`, `time`, `day_of_week`.
- **Severity & Impact:** `collision_severity` (1 = Fatal, 2 = Serious, 3 = Slight), `casualty_severity`, `number_of_vehicles`, `number_of_casualties`.
- **Environment & Road Geometry:** `weather_conditions`, `road_surface_conditions`, `light_conditions`, `road_type`, `speed_limit`, `junction_detail`, `urban_or_rural_area`.
- **Demographics & Vehicles:** `casualty_class`, `casualty_type`, `sex_of_casualty`, `age_of_casualty`, `vehicle_type`, `vehicle_manoeuvre`, `age_of_vehicle`, `age_of_driver`.
- **Geospatial:** `latitude`, `longitude`, `police_force`, `local_authority_ons_district`.

---

## Chapter 4: Methodology (Data Preprocessing)

The preprocessing pipeline follows a modular, reproducible 7-stage workflow executed via **Python, DuckDB, Pandas, and PyArrow**:

1. **Data Ingestion & Schema Inspection:** All three CSVs are loaded via DuckDB `read_csv_auto` (`sample_size=50000`) while verifying headers, data types, and the presence of `collision_index`.
2. **Relational Integrity Verification:** Foreign-key integrity checks confirmed **0 orphan casualties** and **0 orphan vehicles** against the parent `collisions` table, plus **0 duplicate `collision_index`** keys.
3. **Temporal Standardization & Feature Extraction:** `DD/MM/YYYY` date strings were parsed into ISO `DATE` (`collision_date`) and `HH:MM` strings into integer `hour` (`0–23`), deriving `year`, `month`, `month_name`, `quarter`, `day_of_week_num` (1 = Monday .. 7 = Sunday), `day_of_week_name`, `is_weekend`, `season` (Spring, Summer, Autumn, Winter), and `time_category` (Late Night `00–05`, Morning Rush `06–09`, Midday `10–15`, Evening Rush `16–19`, Night `20–23`).
4. **Domain Lookup Mapping:** Numeric DfT STATS19 codes were mapped to human-readable labels (`severity_label`, `weather_label`, `road_surface_label`, `light_label`, `road_type_label`, `urban_rural_label`, `junction_label`, `police_force_name`, `region`, `casualty_type_label`, `casualty_class_label`, `casualty_sex_label`, `vehicle_type_label`, `vehicle_manoeuvre_label`).
5. **Age Cohort & Histogram Binning:** `age_clean` was grouped into standard cohorts (`0–15`, `16–24`, `25–34`, `35–49`, `50–64`, `65+`, `Unknown`) and 5-year histogram bins (`00–04` through `95+`).
6. **One-to-Many Grain Aggregation:** A `1:1` collision-grain summary table (`collision_agg`, `513,801` rows) was built computing `cas_count`, `cas_count_bucket` (`1`, `2`, `3`, `4`, `5+`), `cas_fatal`, `cas_serious`, `cas_slight`, `veh_count`, `avg_vehicle_age`, and `avg_driver_age`.
7. **Analytical & Power BI Storage:** Cleaned tables were persisted to compressed ZSTD Parquet files, `roadsafe.duckdb`, and Power BI-ready star-schema CSV exports (`data/exports/`).

---

## Chapter 5: Data Cleaning and Preparation

Detailed auditing revealed specific real-world anomalies in the raw STATS19 files, each handled conservatively without discarding valid incidents:

- **Handling SQL Nulls & `-1` Sentinel Codes:**
  - Standard `IS NULL` checks only flagged **53** missing coordinate rows in `collisions`, whereas STATS19 uses `-1` extensively for `"Data missing or out of range"` (e.g., `14,106` casualty ages, `218,244` vehicle ages, `142,240` driver ages, `3,527` road surface conditions, `3` speed limits).
  - *Strategy:* Categorical `-1` and `9` codes were preserved transparently as `"Unknown"` labels; numeric `-1` sentinels (`speed_limit`, `age_of_casualty`, `age_of_vehicle`, `age_of_driver`) were converted to `NULL` in dedicated `*_clean` columns (`232,350` age sentinels cleaned across casualties and vehicles) so they never bias means, medians, or correlations.
- **Corrupted Vehicle Age Correction:**
  - Raw `age_of_vehicle` contained **26** records coded as `2023` (a clear data-entry error where the calendar year was entered instead of vehicle age) alongside `age > 125` anomalies.
  - *Strategy:* Entries outside `0–125` years were mapped to `NULL` in `vehicle_age_clean` while keeping the collision and vehicle rows intact.
- **Duplicate Record Checks:**
  - Exact-duplicate checks and `ROW_NUMBER() OVER (PARTITION BY collision_index)` deduplication verified **0** exact duplicates across all three raw files.
- **Geographic Coordinate Validation:**
  - WGS84 coordinates were validated against the Great Britain bounding box (`49.0°–61.5° N`, `-8.7°–2.5° E`): **513,748** collisions passed validation, **53** null-coordinate collisions were flagged `has_valid_coords = FALSE`, and **0** fell outside bounds.
- **Outlier Retention Policy:**
  - Genuine high-casualty and multi-vehicle pileups (e.g., max `26` vehicles, max `142` casualties in a single incident) were explicitly **retained** rather than trimmed so total severity counts remain faithful to official records.

---

## Chapter 6: Impact of Data Cleaning

| Dataset Table | Raw Shape | Cleaned Shape | Key Transformation & Impact |
| :--- | :---: | :---: | :--- |
| `collisions` | `513,801 × 44` | `513,801 × 67` (`+23` cols) | `100%` row retention; dates/hours parsed; 53 null coordinates flagged; speed `-1` -> `NULL` |
| `casualties` | `652,821 × 24` | `652,821 × 30` (`+6` cols) | `100%` row retention; `14,106` `-1` ages -> `NULL`; `age_group` & `age_bin_5yr` added |
| `vehicles` | `937,265 × 32` | `937,265 × 37` (`+5` cols) | `100%` row retention; `218,244` `-1` + `26` year-`2023` vehicle ages -> `NULL` |

- **Elimination of `1:N` Join Bias:** Without cleaning and grain separation, joining `collisions` to `casualties` inflates collision counts from `513,801` to `652,821` (`+27.1%`), and joining to `vehicles` inflates them to `937,265` (`+82.4%`). Maintaining separate tables linked by `collision_index` plus `collision_analysis` preserved exact totals.
- **Accurate Numerical Distributions:** Cleaning `-1` and `2023` values transformed distorted raw vehicle ages into a realistic fleet profile (Mean `8.69` years, Median `8.0` years, StdDev `5.95` years, IQR `9.0` years).
- **Clean GIS Mapping:** Flagging the `53` null-coordinate rows prevented blank or off-map markers in both Leaflet and Power BI GIS visuals.

---

## Chapter 7: Code & Power BI Dashboard Construction

### 7.1 Analytical Pipeline & Statistical Code Snippets (Python, DuckDB, SciPy)

**1. Grain-Safe Cleaning & Aggregation in DuckDB (`backend/app/processing/pipeline.py`):**
```python
con.execute("""
CREATE TABLE collision_agg AS
WITH cas_agg AS (
    SELECT collision_index, COUNT(*) AS cas_count,
           COUNT(*) FILTER (WHERE casualty_severity = 1) AS cas_fatal,
           COUNT(*) FILTER (WHERE casualty_severity = 2) AS cas_serious,
           COUNT(*) FILTER (WHERE casualty_severity = 3) AS cas_slight,
           AVG(age_clean) AS avg_casualty_age
    FROM casualties GROUP BY collision_index
),
veh_agg AS (
    SELECT collision_index, COUNT(*) AS veh_count,
           AVG(vehicle_age_clean) AS avg_vehicle_age,
           AVG(driver_age_clean) AS avg_driver_age
    FROM vehicles GROUP BY collision_index
)
SELECT c.collision_index, COALESCE(ca.cas_count, 0) AS cas_count,
       COALESCE(ca.cas_fatal, 0) AS cas_fatal, COALESCE(ca.cas_serious, 0) AS cas_serious,
       COALESCE(ca.cas_slight, 0) AS cas_slight, COALESCE(va.veh_count, 0) AS veh_count,
       va.avg_vehicle_age, va.avg_driver_age
FROM collisions c
LEFT JOIN cas_agg ca ON c.collision_index = ca.collision_index
LEFT JOIN veh_agg va ON c.collision_index = va.collision_index;
""")
```

**2. Statistical Testing — Chi-Square & Cramér's *V* (`backend/app/analytics/statistics.py`):**
```python
ct = pd.crosstab(sub[col_a], sub[col_b])
chi2, p_val, dof, expected = stats.chi2_contingency(ct)
n = float(ct.values.sum())
min_dim = min(ct.shape[0] - 1, ct.shape[1] - 1)
cramers_v = math.sqrt(chi2 / (n * min_dim))
```

### 7.2 How the Power BI Desktop Dashboard Was Built Manually from Cleaned CSVs

To fulfill the interactive Business Intelligence deliverable, the cleaned and pre-aggregated CSV files exported from the Python/DuckDB pipeline (`data/exports/`) were imported into **Power BI Desktop** to build a 7-page interactive dashboard (**`RoadSafe_Analytics`**).

#### Step 1: Importing Cleaned CSVs via Power Query (`Get Data → Text/CSV`)
Eight cleaned CSV tables were loaded from `data/exports/` using **Home → Get Data → Text/CSV** (`UTF-8` encoding, comma delimiter):
1. `cleaned_collisions.csv` (`513,801` rows × `29` cols) — core incident table
2. `cleaned_casualties.csv` (`652,821` rows × `11` cols) — individual casualty demographics & 5-year age bins
3. `cleaned_vehicles.csv` (`937,265` rows × `8` cols) — involved vehicle categories, manoeuvres, and cleaned ages
4. `collision_analysis.csv` (`513,801` rows × `19` cols) — 1:1 pre-aggregated casualty/vehicle counts & `cas_count_bucket`
5. `data_dictionary.csv` (`29` rows) — field-level metadata
6. `relationship_documentation.csv` (`3` rows) — star-schema key documentation
7. `data_quality_summary.csv` (`12` rows) — raw vs. cleaned audit metrics
8. `academic_aat_matrix.csv` (`11` rows) — rubric & syllabus compliance tracker

In **Power Query Editor**, headers were promoted (`Table.PromoteHeaders`) and column types were explicitly cast using US/ISO-safe culture (`"en-US"`) so ISO `YYYY-MM-DD` dates, decimal coordinates, and lowercase booleans (`true`/`false`) parsed consistently. In **Data View**, geographic columns were assigned Data Categories (`latitude` → *Latitude*, `longitude` → *Longitude*, `region` → *State or Province*), and chronological sort orders were configured via **Column tools → Sort by column** (`month_name` sorted by `month`; `day_of_week_name` sorted by `day_of_week_num`).

#### Step 2: Designing the Star Schema in Model View
In **Model View**, `cleaned_collisions` was placed at the center of the star schema linked via `collision_index`:
- `cleaned_collisions[collision_index]` (`1`) $\rightarrow$ `cleaned_casualties[collision_index]` (`*`, single-direction filter)
- `cleaned_collisions[collision_index]` (`1`) $\rightarrow$ `cleaned_vehicles[collision_index]` (`*`, single-direction filter)
- `cleaned_collisions[collision_index]` (`1`) $\leftrightarrow$ `collision_analysis[collision_index]` (`1`, both-direction cross-filter)

#### Step 3: Writing Grain-Safe DAX Measures
Twenty-five explicit DAX measures were authored across the four analytical tables:
- **Collision Grain (`cleaned_collisions`):**
  - `Total Collisions = DISTINCTCOUNT(cleaned_collisions[collision_index])` *(guarantees zero `1:N` duplication)*
  - `Fatal Collisions = CALCULATE([Total Collisions], cleaned_collisions[collision_severity] = 1)`
  - `Serious Collisions = CALCULATE([Total Collisions], cleaned_collisions[collision_severity] = 2)`
  - `Slight Collisions = CALCULATE([Total Collisions], cleaned_collisions[collision_severity] = 3)`
  - `Fatal Collision % = DIVIDE([Fatal Collisions], [Total Collisions], 0)`
  - `KSI Collision % = DIVIDE([Fatal Collisions] + [Serious Collisions], [Total Collisions], 0)`
  - `Avg Casualties per Collision = DIVIDE([Total Casualties], [Total Collisions], 0)`
  - `Weekend Collision % = DIVIDE(CALCULATE([Total Collisions], cleaned_collisions[is_weekend] = TRUE()), [Total Collisions], 0)`
  - `YoY Collision Change %` (compares current selected `year` against `year - 1` via `REMOVEFILTERS`)
- **Casualty Grain (`cleaned_casualties`):**
  - `Total Casualties = COUNTROWS(cleaned_casualties)`, `Fatal Casualties`, `Serious Casualties`, `Slight Casualties`
  - Location & Variability measures: `Mean Casualty Age` (`AVERAGE`), `Casualty Median Age` (`MEDIAN`), `Casualty Age StdDev` (`STDEV.S`), `Casualty Age IQR` (`PERCENTILE.INC(..., 0.75) - PERCENTILE.INC(..., 0.25)`)
- **Vehicle & Aggregated Correlation (`cleaned_vehicles`, `collision_analysis`):**
  - `Total Vehicles Involved = COUNTROWS(cleaned_vehicles)`, `Mean Vehicle Age`, `Vehicle Age Median`, `Vehicle Age StdDev`, `Mean Driver Age`
  - `Pearson r (Force Driver vs Vehicle Age)` computed dynamically across the `44` UK police forces using `VALUES(cleaned_collisions[police_force_name])`, `AVERAGEX`, and `SUMX`.

#### Step 4: Applying the Gestalt Theme & Building All 7 Dashboard Pages
A clean light theme (`RoadSafeLight.json`: `#F8FAFC` page canvas, `#FFFFFF` cards with `1px #E2E8F0` borders, `#0F172A` primary text, and semantic severity palette `#DC2626` Fatal / `#D97706` Serious / `#0284C7` Slight alongside `#1D4ED8` Cobalt primary bars) was applied globally:
1. **Page 1 — Executive Overview:** Top header + 4 dropdown slicers (`Year`, `Collision Severity`, `GB Region`, `Urban / Rural`), 5 KPI cards, Annual Collisions & YoY Change % combo chart, Collision Severity Donut, GB Region horizontal bar chart, and Weather × Severity stacked bar chart.
2. **Page 2 — Trend Analysis:** Slicers + Weekend Collision % KPI card, Monthly Collision & Casualty Area chart (`Jan–Dec`), Hour-of-Day diurnal line chart by severity (`0–23`), Day-of-Week stacked bar chart (`Mon–Sun`), and Seasonal column chart.
3. **Page 3 — Distribution Analysis:** Slicers (`Year`, `Casualty Severity`, `Sex`, `Class`), Casualty Severity Donut, 5-year Age Histogram (`age_bin_5yr`), Casualties per Collision column chart (`1`, `2`, `3`, `4`, `5+`), Road-User stacked bar chart, and Casualty Age Location & Variability table (`Mean`, `Median`, `StdDev`, `IQR`).
4. **Page 4 — Environment & GIS Map:** Slicers (`Year`, `Urban/Rural`, `Road Surface`, `Lighting`), Speed Limit Collisions vs. Fatal % combo chart, Vehicles Involved by Category bar chart, Great Britain WGS84 Map visual, and Police Force Jurisdictional Density table.
5. **Page 5 — Correlation & Heatmaps:** Year & Urban/Rural slicers, Pearson *r* (`0.484`), Vehicle Age Median (`8.0`) & StdDev (`5.9`) KPI cards, two 44-Police-Force Scatter Plots (Driver vs. Vehicle Age; Collision Volume vs. Fatal %), Day-of-Week × Hour matrix, and Weather × Road Surface matrix.
6. **Page 6 — Data Quality & Grain:** Data Quality Audit & Cleaning Impact table, Star-Schema Relationship table, and Data Dictionary table.
7. **Page 7 — Conclusion & AAT:** BMSCE cover banner, Problem Statement / Empirical Findings / Conclusion card, and Academic Compliance Matrix covering Lab AAT (`30M`), Lab CIE (`30M`), DAV Units 1–5, and Simplilearn certification status.

---

## Chapter 8: Output & Visual Analysis

### 8.1 Core Quantitative Results (Verified Across 2021–2025)

- **Overall Scale (Collision, Casualty & Vehicle Grains):**
  - **513,801** unique collisions (`7,553` Fatal [`1.47%`], `116,813` Serious [`22.74%`], `389,435` Slight [`75.79%`]; **24.21% KSI**).
  - **652,821** total casualties (`8,033` Fatal [`1.23%`], `129,011` Serious [`19.76%`], `515,777` Slight [`79.01%`]; **1.27** casualties/collision).
  - **937,265** vehicles involved (`1.824` mean vehicles/collision).
- **Yearly & Temporal Trends:**
  - Annual collisions: **2021:** `101,087` | **2022:** `106,004` (`+4.86%`) | **2023:** `104,258` (`-1.65%`) | **2024:** `100,927` (`-3.19%`) | **2025:** `101,525` (`+0.59%`).
  - Monthly collisions span from a low of **35,179** in **February** to a peak of **46,835** in **November**, with **24.98%** of collisions occurring on weekends.
  - Diurnal curves reveal sharp weekday commuter peaks at **08:00** and **16:00–17:00** (`mode = 17:00`).
- **Descriptive Statistics & Dispersion:**

| Variable | Grain | $N$ | Mean | Median | Mode | Std Dev | IQR ($Q_1$–$Q_3$) | Min / Max | Skewness |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Vehicles per collision | Collision | 513,801 | 1.824 | 2.0 | 2.0 | 0.688 | 1.0 (1–2) | 1 / 26 | 1.812 |
| Casualties per collision | Collision | 513,801 | 1.271 | 1.0 | 1.0 | 0.726 | 0.0 (1–1) | 1 / 142 | 19.679 |
| Posted speed limit (mph) | Collision | 513,798 | 35.90 | 30.0 | 30.0 | 14.371 | 10.0 (30–40) | 20 / 70 | 1.086 |
| Casualty age (years) | Casualty | 638,715 | 38.00 | 35.0 | 18.0 | 19.237 | 28.0 (23–51) | 0 / 105 | 0.522 |
| Vehicle age (years) | Vehicle | 718,995 | 8.69 | 8.0 | 6.0 | 5.946 | 9.0 (4–13) | 0 / 123 | 1.174 |
| Mean driver age / crash | Collision | 485,918 | 40.985 | 39.5 | 30.0 | 14.470 | 20.0 (30–50) | 10 / 100 | 0.604 |

- **Environmental Frequency vs. Severity Risk:**
  - Most incidents occur in `Fine no high winds` (`413,632`), on `Dry` roads (`374,268`), in `Daylight` (`368,193`), and in `30 mph` zones (`267,325`) due to high traffic exposure.
  - Conversely, fatal collision share rises sharply with speed limit: **0.47%** at `20 mph` and **0.87%** at `30 mph`, climbing to **2.89%** at `50 mph`, **3.84%** at `60 mph`, and **3.37%** at `70 mph`.
- **Correlation & Hypothesis Testing (SciPy & DAX):**
  - At individual collision grain (`N = 439,436`), `Mean Driver Age` vs. `Mean Vehicle Age` shows negligible linear correlation ($r = 0.0097$), whereas aggregated across the **44 UK police forces**, regional fleet and driver demographics show moderate positive correlation ($r = 0.484$).
  - `Speed Limit` vs. `Casualties per Collision` (`N = 513,798`) shows a weak positive monotonic correlation ($r = 0.1729$, Spearman $\rho = 0.1963$).
  - Chi-square tests of independence confirm statistically significant associations ($p < 0.0001$) between Collision Severity and **Speed Limit** ($\chi^2 = 8409.10, df = 10, V = 0.0905$), **Urban/Rural Area** ($\chi^2 = 5640.14, df = 4, V = 0.0741$), **Lighting Condition** ($\chi^2 = 3696.01, df = 8, V = 0.0600$), **Weekday/Weekend** ($\chi^2 = 639.72, df = 2, V = 0.0353$), **Weather** ($\chi^2 = 395.73, df = 14, V = 0.0199$), and **Road Surface** ($\chi^2 = 127.23, df = 8, V = 0.0112$).

### 8.2 Dashboard Screenshots Checklist (For Final Report Submission)
- `[Insert Screenshot 1: RoadSafe Web App — Stage 01 Data Quality & Stage 03 Executive Overview]`
- `[Insert Screenshot 2: RoadSafe Web App — Stage 07 Interactive Leaflet GIS Map & Stage 08 Statistical Tests]`
- `[Insert Screenshot 3: Power BI Page 1 — Executive Overview]`
- `[Insert Screenshot 4: Power BI Page 2 — Trend Analysis & Page 3 — Distribution Analysis]`
- `[Insert Screenshot 5: Power BI Page 4 — Environment & GIS Map & Page 5 — Correlation & Heatmaps]`
- `[Insert Screenshot 6: Power BI Page 6 — Data Quality & Grain & Page 7 — Conclusion & AAT]`

---

## Chapter 9: Summary, Conclusion & References

### Summary & Conclusion
RoadSafe Analytics demonstrates the complete Data Analysis and Visualization (`24AM5PCDAV`) lifecycle on over **2.1 million** official UK DfT STATS19 records (`2021–2025`). By isolating `collisions`, `casualties`, and `vehicles` into a grain-safe relational star schema backed by DuckDB, Parquet, FastAPI, Next.js/ECharts/Leaflet, and a 7-page Power BI Desktop dashboard, the platform avoids `1:N` count inflation and `-1` sentinel distortion.

Empirical findings confirm that while high incident frequencies cluster in fine weather, daylight, and `20–30 mph` urban corridors due to traffic exposure, fatal severity concentrates disproportionately in high-speed (`60–70 mph`) rural environments and unlit darkness, and among older or vulnerable road users (fatal casualty mean age `47.8` years vs. slight casualty mean age `37.3` years). Combining statistical hypothesis testing with Gestalt-aligned interactive visuals translates raw national incident logs into transparent, actionable road-safety intelligence.

### Limitations & Academic Compliance Notes
- **Exposure Denominators:** STATS19 records crash counts without vehicle-kilometers traveled, so raw frequencies cannot be interpreted as per-trip causal risk rates.
- **Geographic Scope:** STATS19 covers Great Britain incident data rather than global WHO country totals.
- **Certification Evidence (5 Marks):** Simplilearn *Free Data Analyst Course* (`https://www.simplilearn.com/free-data-analyst-course-skillup`) remains tracked as **Pending Student Evidence** until the team attaches their completion certificate, quiz score, and learning reflection.

### References
1. UK Department for Transport (DfT). *Road Safety Open Data (STATS19)*. https://www.gov.uk/government/statistical-data-sets/road-safety-open-data
2. Bruce, P., Bruce, A., & Gedeck, P. (2020). *Practical Statistics for Data Scientists* (2nd ed.). O'Reilly Media.
3. Ward, M., Grinstein, G., & Keim, D. (2010). *Interactive Data Visualization: Foundations, Techniques, and Applications*. A K Peters.
4. Healy, K. (2018). *Data Visualization: A Practical Introduction*. Princeton University Press.
5. McKinney, W. (2022). *Python for Data Analysis: Data Wrangling with pandas, NumPy, and Jupyter* (3rd ed.). O'Reilly Media.
