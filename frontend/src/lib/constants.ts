export const SEVERITY_COLORS = {
  Fatal: "#DC2626",
  Serious: "#D97706",
  Slight: "#0284C7",
  Unknown: "#64748B",
} as const;

export const CHART_PALETTE = [
  "#1D4ED8",
  "#0284C7",
  "#0D9488",
  "#D97706",
  "#DC2626",
  "#6366F1",
  "#475569",
] as const;

export interface NavItem {
  href: string;
  label: string;
  stage: string;
  description: string;
}

export interface NavGroup {
  group: string;
  items: NavItem[];
}

export const WORKFLOW_NAV: NavGroup[] = [
  {
    group: "1. Data Fetching & Preparation",
    items: [
      {
        href: "/data-quality",
        label: "Data Fetching & Quality",
        stage: "Stage 01",
        description: "Source ingestion, schema audit, missing & -1 sentinel check",
      },
      {
        href: "/preprocessing",
        label: "Preprocessing & Cleaning",
        stage: "Stage 02",
        description: "Cleaning rules, feature engineering, 1:N grain integrity",
      },
    ],
  },
  {
    group: "2. Analysis & Visualization",
    items: [
      {
        href: "/overview",
        label: "Executive Overview",
        stage: "Stage 03",
        description: "KPI summary, YoY trends, hotspot preview & key observations",
      },
      {
        href: "/temporal",
        label: "Temporal Trends",
        stage: "Stage 04",
        description: "Yearly, monthly, weekday/weekend, hourly & time heatmaps",
      },
      {
        href: "/severity",
        label: "Severity & Casualties",
        stage: "Stage 05",
        description: "Histograms, frequency polygons, box plots & road-user risk",
      },
      {
        href: "/environmental",
        label: "Environment & Vehicles",
        stage: "Stage 06",
        description: "Weather, road surface, lighting, speed limits & vehicle factors",
      },
      {
        href: "/geography",
        label: "Geographic Intelligence",
        stage: "Stage 07",
        description: "Interactive Leaflet map, clustering, heatmap & regional density",
      },
    ],
  },
  {
    group: "3. Statistical Testing & Data",
    items: [
      {
        href: "/statistics",
        label: "Statistical Analysis",
        stage: "Stage 08",
        description: "Descriptive stats, Pearson/Spearman, Chi-square & Cramér's V",
      },
      {
        href: "/explorer",
        label: "Data Explorer & Exports",
        stage: "Stage 09",
        description: "Server-side record search & Power BI CSV/Parquet/ZIP exports",
      },
    ],
  },
  {
    group: "4. Conclusion & Academic AAT",
    items: [
      {
        href: "/documentation",
        label: "Conclusion & AAT Rubric",
        stage: "Stage 10",
        description: "Findings, Gestalt principles, DAV syllabus, CIE/AAT & Viva prep",
      },
    ],
  },
];

export const GESTALT_PRINCIPLES = [
  {
    principle: "Proximity",
    implementation:
      "KPI cards are grouped into a unified top summary strip, and each chart sits adjacent to its filter strip and plain-language analytical takeaway inside a single card.",
  },
  {
    principle: "Similarity",
    implementation:
      "Semantic severity colors remain strictly invariant across all 10 stages: Fatal (#DC2626 red), Serious (#D97706 amber), and Slight (#0284C7 blue).",
  },
  {
    principle: "Continuity",
    implementation:
      "The left navigation enforces the exact analytical workflow (Fetch -> Clean -> Overview -> Temporal -> Severity -> Environment -> Map -> Statistics -> Explorer -> Conclusion), and time-series axes progress chronologically left-to-right.",
  },
  {
    principle: "Closure",
    implementation:
      "Clean 1px hairline borders (#E2E8F0) on paper-white cards (#FFFFFF) over the cool alabaster canvas (#F8FAFC) visually bind related data panels without decorative clutter.",
  },
  {
    principle: "Figure-Ground",
    implementation:
      "High-contrast slate ink (#0F172A) and saturated data marks stand forward against white chart surfaces and subtle #F1F5F9 reference gridlines.",
  },
];

export const DAV_SYLLABUS_UNITS = [
  {
    unit: "Unit 1 — Introduction & Data Types",
    topics: "Data analysis steps, challenges, collection methods, structured vs unstructured, quantitative vs qualitative, univariate vs multivariate.",
    demonstration: "Stages 01–02 inspect structured rectangular STATS19 tables, classifying numeric counts/ages vs nominal/ordinal codes.",
  },
  {
    unit: "Unit 2 — Data Processing & EDA",
    topics: "Error types, missing data (-1 sentinels & nulls), transformations, wrangling, estimates of location/variability, distributions, correlation.",
    demonstration: "Stage 02 documents 7 cleaning rules & impact; Stage 08 computes mean, median, mode, variance, IQR, skewness, and correlation.",
  },
  {
    unit: "Unit 3 — Visual Perception & Charts",
    topics: "Gestalt principles, avoiding overload, Bar, Stacked Bar, Line, Histogram, Pie/Donut, Frequency Polygon, Box Plot, Scatter Plot.",
    demonstration: "Stages 03–08 implement every required chart type with consistent severity encoding, unit labels, and interpretation callouts.",
  },
  {
    unit: "Unit 4 — Multivariate & Interactive Systems",
    topics: "Groups, clusters, interactive & multi-dimensional visualization, avoiding misleading charts (1:N join inflation & exposure bias).",
    demonstration: "Global reactive filter bar, grain badges, multi-variable heatmaps, and explicit frequency-vs-risk methodology notes.",
  },
  {
    unit: "Unit 5 — Geographic & GIS Visualization",
    topics: "Spatial maps, geographic coordinates, clustering, heatmaps, and visualization evaluation.",
    demonstration: "Stage 07 renders bounding-box bounded Leaflet maps with zoom-adaptive spatial clustering, heatmap overlay, and clickable popups.",
  },
];
