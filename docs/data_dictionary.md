# Data Dictionary (Core Analytical & Derived Fields)

- `collisions.collision_index` (VARCHAR, PK): Unique DfT incident key.
- `collisions.collision_severity` / `severity_label`: 1=Fatal, 2=Serious, 3=Slight (worst injury in collision).
- `collisions.has_valid_coords` (BOOLEAN): Valid GB WGS84 coordinate flag.
- `collisions.speed_limit_clean` (INTEGER): Posted speed limit in mph (`-1` -> NULL).
- `collisions.time_category`, `season`, `is_weekend`, `region`, `police_force_name`: Derived analytical attributes.
- `casualties.age_clean` / `age_group`: Cleaned casualty age (`-1` -> NULL) and cohort.
- `vehicles.vehicle_age_clean` / `driver_age_clean`: Cleaned ages (`-1` and vehicle age `>125` -> NULL).
- `collision_agg` (1:1 PK `collision_index`): `cas_count`, `cas_fatal`, `cas_serious`, `cas_slight`, `veh_count`, `avg_vehicle_age`, `avg_driver_age`.
