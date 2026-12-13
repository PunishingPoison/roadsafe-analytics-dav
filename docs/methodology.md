# Methodology & Preprocessing Pipeline

1. **Ingestion (`read_csv_auto`)**: Loads `collisions` (513,801 × 44), `casualties` (652,821 × 24), and `vehicles` (937,265 × 32) via DuckDB.
2. **Quality Audit**: Inspects nulls, STATS19 `-1` sentinels, exact duplicates, `collision_index` uniqueness, orphan foreign keys, and WGS84 coordinate bounds (`49.0..61.5N`, `-8.7..2.5E`).
3. **Cleaning**: Preserves `-1` categorical codes as `Unknown`; maps numeric `-1` sentinels and corrupted vehicle ages (`> 125`, e.g. `2023`) to `NULL` in `*_clean` columns; keeps valid extreme casualty/vehicle counts intact.
4. **Feature Engineering**: Extracts ISO `collision_date`, `year`, `month`, `quarter`, `season`, `is_weekend`, `hour`, `time_category`, `age_group`, `region`, `police_force_name`, and `has_valid_coords`.
5. **Relational Integrity**: Materializes `collision_agg` (1:1 per `collision_index`) so collision counts never inflate under 1:N joins.
6. **Statistical Methods**: Computes descriptive statistics, Tukey IQR outlier flags, Pearson $r$ & Spearman $\rho$ correlations on continuous/count fields, and Chi-square tests with Cramér's $V$ on categorical variables.
