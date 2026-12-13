export interface GlobalFilters {
  year?: number;
  date_from?: string;
  date_to?: string;
  severity?: number;
  region?: string;
  police_force?: string;
  weather?: string;
  road_surface?: string;
  urban_rural?: string;
  vehicle_type?: string;
}

export interface DatasetFileStatus {
  key: string;
  filename: string;
  found: boolean;
  size_mb: number;
  raw_rows?: number | null;
  raw_cols?: number | null;
  clean_rows?: number | null;
  clean_cols?: number | null;
}

export interface DataStatusResponse {
  ready: boolean;
  processed: boolean;
  study_period: string;
  datasets: DatasetFileStatus[];
  last_processed_at?: string | null;
  pipeline_duration_sec?: number | null;
  filter_options: {
    years?: number[];
    regions?: string[];
    police_forces?: string[];
    weathers?: string[];
    road_surfaces?: string[];
    urban_rural?: string[];
    vehicle_types?: string[];
  };
}

export interface OverviewResponse {
  grain: string;
  kpis: {
    total_collisions: number;
    fatal_collisions: number;
    serious_collisions: number;
    slight_collisions: number;
    fatal_collision_pct: number;
    ksi_collision_pct: number;
    total_casualties: number;
    fatal_casualties: number;
    serious_casualties: number;
    slight_casualties: number;
    avg_casualties_per_collision: number;
    total_vehicles: number;
  };
  yearly_trend: Array<{
    year: number;
    collisions: number;
    fatal: number;
    serious: number;
    slight: number;
    casualties: number;
    yoy_change_pct: number | null;
  }>;
  monthly_distribution: Array<{
    month: number;
    month_name: string;
    collisions: number;
    fatal: number;
  }>;
  top_regions: Array<{
    region: string;
    collisions: number;
    fatal: number;
  }>;
  frequent_conditions: {
    weather: Array<{ label: string; count: number }>;
    road_surface: Array<{ label: string; count: number }>;
    lighting: Array<{ label: string; count: number }>;
  };
  hotspot_preview: Array<{
    lat: number;
    lng: number;
    collisions: number;
    fatal: number;
  }>;
  key_observations: string[];
}

export interface ColumnProfile {
  column: string;
  dtype: string;
  null_count: number;
  sentinel_neg1_count: number;
  effective_missing_count: number;
  effective_missing_pct: number;
  approx_distinct: number;
}

export interface TableProfile {
  table: string;
  row_count: number;
  column_count: number;
  exact_duplicate_rows: number;
  columns: ColumnProfile[];
}

export interface PipelineReport {
  status: string;
  processed_at: string;
  duration_sec: number;
  study_period: string;
  years: number[];
  source_files: Record<string, { filename: string; size_mb: number }>;
  integrity: {
    unique_collision_index: number;
    duplicate_collision_index: number;
    orphan_casualties: number;
    orphan_vehicles: number;
    collision_agg_rows: number;
    coordinates: {
      total: number;
      valid: number;
      null: number;
      out_of_bounds: number;
    };
  };
  raw_profiles: Record<string, TableProfile>;
  clean_profiles: Record<string, TableProfile>;
  cleaning_steps: Array<{
    step: string;
    target: string;
    rule: string;
    rows_affected: number;
    rationale: string;
  }>;
  data_dictionary: Array<{
    table: string;
    column: string;
    type: string;
    role: string;
    description: string;
  }>;
  warnings: string[];
}
