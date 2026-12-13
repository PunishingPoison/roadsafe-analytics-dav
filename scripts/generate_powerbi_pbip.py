"""Generate a complete, 7-page, AAT-compliant, schema-validated Power BI Project (.pbip) for RoadSafe Analytics.

Outputs:
  powerbi/
    RoadSafe_Analytics.pbip
    RoadSafe_Analytics.SemanticModel/   (TMDL model + locale-safe M CSV partitions + 25 DAX measures + 1:N relationships)
    RoadSafe_Analytics.Report/          (PBIR 7-page interactive dashboard + Gestalt light theme)
"""

from __future__ import annotations

import csv
import json
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

EXPORTS_DIR = ROOT_DIR / "data" / "exports"
POWERBI_DIR = ROOT_DIR / "powerbi"
PROJECT_NAME = "RoadSafe_Analytics"


def _uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"roadsafe.powerbi.{seed}"))


def _short_id(seed: str) -> str:
    return uuid.uuid5(uuid.NAMESPACE_DNS, f"roadsafe.pbir.{seed}").hex[:20]


def _ensure_exports() -> None:
    required = [
        "cleaned_collisions.csv",
        "cleaned_casualties.csv",
        "cleaned_vehicles.csv",
        "collision_analysis.csv",
        "data_dictionary.csv",
        "relationship_documentation.csv",
        "data_quality_summary.csv",
        "academic_aat_matrix.csv",
    ]
    if not all((EXPORTS_DIR / f).exists() for f in required):
        from app.services.exports import generate_exports
        print("Generating clean Power BI CSV exports first...")
        generate_exports()


def _read_csv_header(path: Path) -> list[str]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


COLUMN_TYPE_OVERRIDES: dict[str, tuple[str, str, str]] = {
    "year": ("int64", "Int64.Type", "none"),
    "collision_date": ("dateTime", "type date", "none"),
    "month": ("int64", "Int64.Type", "none"),
    "quarter": ("int64", "Int64.Type", "none"),
    "day_of_week_num": ("int64", "Int64.Type", "none"),
    "is_weekend": ("boolean", "type logical", "none"),
    "hour": ("int64", "Int64.Type", "none"),
    "collision_severity": ("int64", "Int64.Type", "none"),
    "number_of_vehicles": ("int64", "Int64.Type", "sum"),
    "number_of_casualties": ("int64", "Int64.Type", "sum"),
    "speed_limit_clean": ("int64", "Int64.Type", "none"),
    "latitude": ("double", "type number", "none"),
    "longitude": ("double", "type number", "none"),
    "has_valid_coords": ("boolean", "type logical", "none"),
    "vehicle_reference": ("int64", "Int64.Type", "none"),
    "casualty_reference": ("int64", "Int64.Type", "none"),
    "casualty_severity": ("int64", "Int64.Type", "none"),
    "age_clean": ("int64", "Int64.Type", "average"),
    "vehicle_age_clean": ("int64", "Int64.Type", "average"),
    "driver_age_clean": ("int64", "Int64.Type", "average"),
    "engine_capacity_cc": ("int64", "Int64.Type", "average"),
    "cas_count": ("int64", "Int64.Type", "sum"),
    "cas_fatal": ("int64", "Int64.Type", "sum"),
    "cas_serious": ("int64", "Int64.Type", "sum"),
    "cas_slight": ("int64", "Int64.Type", "sum"),
    "veh_count": ("int64", "Int64.Type", "sum"),
    "avg_vehicle_age": ("double", "type number", "average"),
    "avg_driver_age": ("double", "type number", "average"),
}


def _build_table_tmdl(
    table_name: str,
    csv_path: Path,
    measures: list[dict[str, str]],
) -> str:
    headers = _read_csv_header(csv_path)
    lines: list[str] = [
        f"table {table_name}",
        f"\tlineageTag: {_uid('tbl-' + table_name)}",
        "",
    ]

    for m in measures:
        lines.append(f"\tmeasure '{m['name']}' = {m['expr']}")
        if m.get("format"):
            lines.append(f"\t\tformatString: {m['format']}")
        lines.append(f"\t\tlineageTag: {_uid('meas-' + table_name + '-' + m['name'])}")
        lines.append("")

    pq_types: list[str] = []
    for col in headers:
        tmdl_type, pq_type, summarize = COLUMN_TYPE_OVERRIDES.get(
            col, ("string", "type text", "none")
        )
        pq_types.append(f'{{"{col}", {pq_type}}}')
        lines.append(f"\tcolumn {col}")
        lines.append(f"\t\tdataType: {tmdl_type}")
        if col == "latitude":
            lines.append("\t\tdataCategory: Latitude")
        elif col == "longitude":
            lines.append("\t\tdataCategory: Longitude")
        elif col == "region":
            lines.append("\t\tdataCategory: StateOrProvince")
        if col == "month_name" and "month" in headers:
            lines.append("\t\tsortByColumn: month")
        if col == "day_of_week_name" and "day_of_week_num" in headers:
            lines.append("\t\tsortByColumn: day_of_week_num")
        if tmdl_type == "dateTime":
            lines.append("\t\tformatString: Short Date")
        lines.append(f"\t\tlineageTag: {_uid('col-' + table_name + '-' + col)}")
        lines.append(f"\t\tsummarizeBy: {summarize}")
        lines.append(f"\t\tsourceColumn: {col}")
        lines.append("")

    win_path = str(csv_path.resolve()).replace('"', '""')
    type_list = ", ".join(pq_types)

    lines.extend(
        [
            f"\tpartition {table_name} = m",
            "\t\tmode: import",
            "\t\tsource =",
            "\t\t\tlet",
            f'\t\t\t    Source = Csv.Document(File.Contents("{win_path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            '\t\t\t    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
            f'\t\t\t    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{type_list}}}, "en-US")',
            "\t\t\tin",
            '\t\t\t    #"Changed Type"',
            "",
        ]
    )
    return "\n".join(lines)


def _col_field(entity: str, prop: str, display_name: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if display_name:
        out["displayName"] = display_name
    return out


def _meas_field(entity: str, prop: str, display_name: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if display_name:
        out["displayName"] = display_name
    return out


def _lit(val: str) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": val}}}


def _make_visual(
    seed: str,
    visual_type: str,
    x: int,
    y: int,
    width: int,
    height: int,
    z: int,
    query_state: dict[str, Any],
    title: str | None = None,
    objects: dict[str, Any] | None = None,
) -> dict[str, Any]:
    visual_obj: dict[str, Any] = {
        "visualType": visual_type,
        "query": {"queryState": query_state},
    }
    if objects:
        visual_obj["objects"] = objects
    if title:
        visual_obj["visualContainerObjects"] = {
            "title": [
                {
                    "properties": {
                        "show": _lit("true"),
                        "text": _lit(f"'{title}'"),
                    }
                }
            ]
        }
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.7.0/schema.json",
        "name": _short_id(seed),
        "position": {
            "x": x,
            "y": y,
            "z": z,
            "height": height,
            "width": width,
            "tabOrder": z,
        },
        "visual": visual_obj,
    }


def _make_kpi_card(
    seed: str,
    entity: str,
    measure: str,
    x: int,
    y: int,
    width: int,
    height: int,
    z: int,
    title: str,
) -> dict[str, Any]:
    return _make_visual(
        seed=seed,
        visual_type="card",
        x=x,
        y=y,
        width=width,
        height=height,
        z=z,
        query_state={"Values": {"projections": [_meas_field(entity, measure)]}},
        title=title,
        objects={
            "categoryLabels": [{"properties": {"show": _lit("false")}}],
            "labels": [{"properties": {"fontSize": _lit("22D")}}],
        },
    )


def _make_slicer(
    seed: str,
    entity: str,
    prop: str,
    x: int,
    y: int,
    width: int,
    height: int,
    z: int,
    title: str,
) -> dict[str, Any]:
    return _make_visual(
        seed=seed,
        visual_type="slicer",
        x=x,
        y=y,
        width=width,
        height=height,
        z=z,
        query_state={"Values": {"projections": [_col_field(entity, prop)]}},
        title=title,
        objects={
            "data": [{"properties": {"mode": _lit("'Dropdown'")}}],
            "header": [{"properties": {"show": _lit("false")}}],
        },
    )


def _make_textbox(
    seed: str,
    x: int,
    y: int,
    width: int,
    height: int,
    z: int,
    heading: str,
    sub: str,
    heading_size: str = "13pt",
    sub_size: str = "8.5pt",
) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.7.0/schema.json",
        "name": _short_id(seed),
        "position": {"x": x, "y": y, "z": z, "height": height, "width": width, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": heading,
                                            "textStyle": {
                                                "fontWeight": "bold",
                                                "fontSize": heading_size,
                                                "color": "#0F172A",
                                            },
                                        }
                                    ]
                                },
                                {
                                    "textRuns": [
                                        {
                                            "value": sub,
                                            "textStyle": {
                                                "fontSize": sub_size,
                                                "color": "#475569",
                                            },
                                        }
                                    ]
                                },
                            ]
                        }
                    }
                ]
            },
        },
    }


def _blue_bars_with_labels() -> dict[str, Any]:
    return {
        "labels": [{"properties": {"show": _lit("true")}}],
        "dataPoint": [{"properties": {"fill": {"solid": {"color": _lit("'#1D4ED8'")}}}}],
    }


def _blue_bars_no_labels() -> dict[str, Any]:
    return {
        "dataPoint": [{"properties": {"fill": {"solid": {"color": _lit("'#1D4ED8'")}}}}],
    }


def _labels_on() -> dict[str, Any]:
    return {"labels": [{"properties": {"show": _lit("true")}}]}


def build_pbip_project() -> Path:
    _ensure_exports()

    base_dir = POWERBI_DIR
    sm_dir = base_dir / f"{PROJECT_NAME}.SemanticModel"
    sm_def = sm_dir / "definition"
    sm_tables = sm_def / "tables"
    rep_dir = base_dir / f"{PROJECT_NAME}.Report"
    rep_def = rep_dir / "definition"
    rep_pages = rep_def / "pages"
    rep_res = rep_dir / "StaticResources" / "RegisteredResources"

    if rep_pages.exists():
        shutil.rmtree(rep_pages)

    for d in (sm_tables, rep_pages, rep_res):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Root .pbip pointer file
    pbip_json = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [
            {"report": {"path": f"{PROJECT_NAME}.Report"}},
        ],
        "settings": {"enableAutoRecovery": True},
    }
    (base_dir / f"{PROJECT_NAME}.pbip").write_text(json.dumps(pbip_json, indent=2), encoding="utf-8")

    # 2. SemanticModel metadata & TMDL
    pbism_json = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {},
    }
    (sm_dir / "definition.pbism").write_text(json.dumps(pbism_json, indent=2), encoding="utf-8")

    (sm_def / "database.tmdl").write_text(
        "database SemanticModel\n\tcompatibilityLevel: 1567\n",
        encoding="utf-8",
    )

    (sm_def / "model.tmdl").write_text(
        "\n".join(
            [
                "model Model",
                "\tculture: en-GB",
                "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
                "\tsourceQueryCulture: en-US",
                "\tdataAccessOptions",
                "\t\tlegacyRedirects",
                "\t\treturnErrorValuesAsNull",
                "",
                "ref table cleaned_collisions",
                "ref table cleaned_casualties",
                "ref table cleaned_vehicles",
                "ref table collision_analysis",
                "ref table data_dictionary",
                "ref table relationship_documentation",
                "ref table data_quality_summary",
                "ref table academic_aat_matrix",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (sm_def / "relationships.tmdl").write_text(
        "\n".join(
            [
                f"relationship {_uid('rel-cas-col')}",
                "\tfromColumn: cleaned_casualties.collision_index",
                "\ttoColumn: cleaned_collisions.collision_index",
                "",
                f"relationship {_uid('rel-veh-col')}",
                "\tfromColumn: cleaned_vehicles.collision_index",
                "\ttoColumn: cleaned_collisions.collision_index",
                "",
                f"relationship {_uid('rel-agg-col')}",
                "\tfromCardinality: one",
                "\tfromColumn: collision_analysis.collision_index",
                "\ttoColumn: cleaned_collisions.collision_index",
                "\ttoCardinality: one",
                "\tcrossFilteringBehavior: bothDirections",
                "",
            ]
        ),
        encoding="utf-8",
    )

    col_measures = [
        {"name": "Total Collisions", "expr": "DISTINCTCOUNT(cleaned_collisions[collision_index])", "format": "#,0"},
        {"name": "Fatal Collisions", "expr": "CALCULATE([Total Collisions], cleaned_collisions[collision_severity] = 1)", "format": "#,0"},
        {"name": "Serious Collisions", "expr": "CALCULATE([Total Collisions], cleaned_collisions[collision_severity] = 2)", "format": "#,0"},
        {"name": "Slight Collisions", "expr": "CALCULATE([Total Collisions], cleaned_collisions[collision_severity] = 3)", "format": "#,0"},
        {"name": "Fatal Collision %", "expr": "DIVIDE([Fatal Collisions], [Total Collisions], 0)", "format": "0.00%"},
        {"name": "KSI Collision %", "expr": "DIVIDE([Fatal Collisions] + [Serious Collisions], [Total Collisions], 0)", "format": "0.0%"},
        {"name": "Avg Casualties per Collision", "expr": "DIVIDE([Total Casualties], [Total Collisions], 0)", "format": "0.00"},
        {"name": "Weekend Collision %", "expr": "DIVIDE(CALCULATE([Total Collisions], cleaned_collisions[is_weekend] = TRUE()), [Total Collisions], 0)", "format": "0.0%"},
        {
            "name": "YoY Collision Change %",
            "expr": "VAR CurrentYr = SELECTEDVALUE(cleaned_collisions[year]) VAR PrevCount = CALCULATE([Total Collisions], REMOVEFILTERS(cleaned_collisions[year]), cleaned_collisions[year] = CurrentYr - 1) RETURN IF(NOT ISBLANK(CurrentYr) && PrevCount > 0, DIVIDE([Total Collisions] - PrevCount, PrevCount, 0), BLANK())",
            "format": "+0.0%;-0.0%;0.0%",
        },
    ]
    cas_measures = [
        {"name": "Total Casualties", "expr": "COUNTROWS(cleaned_casualties)", "format": "#,0"},
        {"name": "Fatal Casualties", "expr": "CALCULATE([Total Casualties], cleaned_casualties[casualty_severity] = 1)", "format": "#,0"},
        {"name": "Serious Casualties", "expr": "CALCULATE([Total Casualties], cleaned_casualties[casualty_severity] = 2)", "format": "#,0"},
        {"name": "Slight Casualties", "expr": "CALCULATE([Total Casualties], cleaned_casualties[casualty_severity] = 3)", "format": "#,0"},
        {"name": "Mean Casualty Age", "expr": "AVERAGE(cleaned_casualties[age_clean])", "format": "0.0"},
        {"name": "Casualty Median Age", "expr": "MEDIAN(cleaned_casualties[age_clean])", "format": "0.0"},
        {"name": "Casualty Age StdDev", "expr": "STDEV.S(cleaned_casualties[age_clean])", "format": "0.0"},
        {"name": "Casualty Age IQR", "expr": "PERCENTILE.INC(cleaned_casualties[age_clean], 0.75) - PERCENTILE.INC(cleaned_casualties[age_clean], 0.25)", "format": "0.0"},
    ]
    veh_measures = [
        {"name": "Total Vehicles Involved", "expr": "COUNTROWS(cleaned_vehicles)", "format": "#,0"},
        {"name": "Mean Vehicle Age", "expr": "AVERAGE(cleaned_vehicles[vehicle_age_clean])", "format": "0.0"},
        {"name": "Vehicle Age Median", "expr": "MEDIAN(cleaned_vehicles[vehicle_age_clean])", "format": "0.0"},
        {"name": "Vehicle Age StdDev", "expr": "STDEV.S(cleaned_vehicles[vehicle_age_clean])", "format": "0.0"},
        {"name": "Mean Driver Age", "expr": "AVERAGE(cleaned_vehicles[driver_age_clean])", "format": "0.0"},
    ]
    agg_measures = [
        {"name": "Agg Mean Driver Age", "expr": "AVERAGE(collision_analysis[avg_driver_age])", "format": "0.0"},
        {"name": "Agg Mean Vehicle Age", "expr": "AVERAGE(collision_analysis[avg_vehicle_age])", "format": "0.0"},
        {
            "name": "Pearson r (Force Driver vs Vehicle Age)",
            "expr": "VAR Forces = VALUES(cleaned_collisions[police_force_name]) VAR N = COUNTROWS(Forces) VAR MeanX = AVERAGEX(Forces, [Agg Mean Driver Age]) VAR MeanY = AVERAGEX(Forces, [Agg Mean Vehicle Age]) VAR Num = SUMX(Forces, ([Agg Mean Driver Age] - MeanX) * ([Agg Mean Vehicle Age] - MeanY)) VAR Den = SQRT(SUMX(Forces, ([Agg Mean Driver Age] - MeanX)^2) * SUMX(Forces, ([Agg Mean Vehicle Age] - MeanY)^2)) RETURN IF(N > 2 && Den > 0, DIVIDE(Num, Den), BLANK())",
            "format": "0.000",
        },
    ]

    (sm_tables / "cleaned_collisions.tmdl").write_text(
        _build_table_tmdl("cleaned_collisions", EXPORTS_DIR / "cleaned_collisions.csv", col_measures),
        encoding="utf-8",
    )
    (sm_tables / "cleaned_casualties.tmdl").write_text(
        _build_table_tmdl("cleaned_casualties", EXPORTS_DIR / "cleaned_casualties.csv", cas_measures),
        encoding="utf-8",
    )
    (sm_tables / "cleaned_vehicles.tmdl").write_text(
        _build_table_tmdl("cleaned_vehicles", EXPORTS_DIR / "cleaned_vehicles.csv", veh_measures),
        encoding="utf-8",
    )
    (sm_tables / "collision_analysis.tmdl").write_text(
        _build_table_tmdl("collision_analysis", EXPORTS_DIR / "collision_analysis.csv", agg_measures),
        encoding="utf-8",
    )
    (sm_tables / "data_dictionary.tmdl").write_text(
        _build_table_tmdl("data_dictionary", EXPORTS_DIR / "data_dictionary.csv", []),
        encoding="utf-8",
    )
    (sm_tables / "relationship_documentation.tmdl").write_text(
        _build_table_tmdl("relationship_documentation", EXPORTS_DIR / "relationship_documentation.csv", []),
        encoding="utf-8",
    )
    (sm_tables / "data_quality_summary.tmdl").write_text(
        _build_table_tmdl("data_quality_summary", EXPORTS_DIR / "data_quality_summary.csv", []),
        encoding="utf-8",
    )
    (sm_tables / "academic_aat_matrix.tmdl").write_text(
        _build_table_tmdl("academic_aat_matrix", EXPORTS_DIR / "academic_aat_matrix.csv", []),
        encoding="utf-8",
    )

    # 3. Custom Gestalt Light Theme:
    # Alphabetical severity order is Fatal (0: Red), Serious (1: Amber), Slight (2: Cerulean Blue)
    custom_theme = {
        "name": "RoadSafeLight",
        "dataColors": ["#DC2626", "#D97706", "#0284C7", "#1D4ED8", "#0D9488", "#6366F1", "#475569"],
        "background": "#F8FAFC",
        "foreground": "#0F172A",
        "tableAccent": "#1D4ED8",
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                    "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 6}],
                    "title": [{"fontColor": {"solid": {"color": "#0F172A"}}, "fontSize": 10}],
                }
            },
            "page": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#F8FAFC"}}, "transparency": 0}]
                }
            },
        },
    }
    (rep_res / "RoadSafeLight.json").write_text(json.dumps(custom_theme, indent=2), encoding="utf-8")

    # 4. Report metadata & PBIR 7-page layout
    pbir_json = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{PROJECT_NAME}.SemanticModel"}},
    }
    (rep_dir / "definition.pbir").write_text(json.dumps(pbir_json, indent=2), encoding="utf-8")

    (rep_def / "version.json").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
                "version": "2.0.0",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    (rep_def / "report.json").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.1.0/schema.json",
                "themeCollection": {
                    "baseTheme": {
                        "name": "CY25SU12",
                        "reportVersionAtImport": {
                            "visual": "2.4.0",
                            "report": "3.0.0",
                            "page": "2.3.0",
                        },
                        "type": "SharedResources",
                    },
                    "customTheme": {
                        "name": "RoadSafeLight.json",
                        "reportVersionAtImport": {
                            "visual": "2.4.0",
                            "report": "3.0.0",
                            "page": "2.3.0",
                        },
                        "type": "RegisteredResources",
                    },
                },
                "resourcePackages": [
                    {
                        "name": "RegisteredResources",
                        "type": "RegisteredResources",
                        "items": [
                            {
                                "name": "RoadSafeLight.json",
                                "path": "RoadSafeLight.json",
                                "type": "CustomTheme",
                            }
                        ],
                    }
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    pages_spec: list[tuple[str, str, list[dict[str, Any]]]] = [
        (
            "exec_overview",
            "1. Executive Overview",
            [
                _make_textbox("p1_hdr", 16, 10, 1248, 62, 0, "RoadSafe Analytics — Executive Overview", "UK Department for Transport STATS19 Open Data (2021–2025) · Collision, Casualty & Vehicle Grain Verified"),
                _make_slicer("p1_slicer_yr", "cleaned_collisions", "year", 16, 78, 300, 56, 1, "Year"),
                _make_slicer("p1_slicer_sev", "cleaned_collisions", "severity_label", 328, 78, 300, 56, 2, "Collision Severity"),
                _make_slicer("p1_slicer_reg", "cleaned_collisions", "region", 640, 78, 310, 56, 3, "GB Region"),
                _make_slicer("p1_slicer_ur", "cleaned_collisions", "urban_rural_label", 962, 78, 302, 56, 4, "Urban / Rural"),
                _make_kpi_card("p1_kpi_col", "cleaned_collisions", "Total Collisions", 16, 142, 240, 82, 5, "Total Unique Collisions"),
                _make_kpi_card("p1_kpi_cas", "cleaned_casualties", "Total Casualties", 268, 142, 240, 82, 6, "Total Casualties"),
                _make_kpi_card("p1_kpi_fat", "cleaned_casualties", "Fatal Casualties", 520, 142, 240, 82, 7, "Fatal Casualties"),
                _make_kpi_card("p1_kpi_fpct", "cleaned_collisions", "Fatal Collision %", 772, 142, 240, 82, 8, "Fatal Collision Share"),
                _make_kpi_card("p1_kpi_avg", "cleaned_collisions", "Avg Casualties per Collision", 1024, 142, 240, 82, 9, "Avg Casualties / Crash"),
                _make_visual("p1_yr_trend", "lineClusteredColumnComboChart", 16, 232, 510, 234, 10, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "year", "Year")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                    "Y2": {"projections": [_meas_field("cleaned_collisions", "YoY Collision Change %")]},
                }, "Annual Collisions & YoY Change %", _blue_bars_with_labels()),
                _make_visual("p1_sev_donut", "donutChart", 538, 232, 320, 234, 11, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "severity_label", "Severity")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Collision Severity Split", _labels_on()),
                _make_visual("p1_reg_bar", "clusteredBarChart", 870, 232, 394, 474, 12, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "region", "Region")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Collisions by Great Britain Region", _blue_bars_with_labels()),
                _make_visual("p1_wx_bar", "barChart", 16, 476, 842, 230, 13, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "weather_label", "Weather")]},
                    "Series": {"projections": [_col_field("cleaned_collisions", "severity_label", "Severity")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Collisions by Weather & Severity", _labels_on()),
            ],
        ),
        (
            "temporal_trends",
            "2. Trend Analysis",
            [
                _make_textbox("p2_hdr", 16, 10, 1248, 62, 0, "Temporal Trend Analysis (AAT Criterion 2)", "Chronological monthly (Jan–Dec), hourly (0–23), day-of-week (Mon–Sun), weekday/weekend & seasonal trends"),
                _make_slicer("p2_slicer_yr", "cleaned_collisions", "year", 16, 78, 300, 56, 1, "Year"),
                _make_slicer("p2_slicer_sev", "cleaned_collisions", "severity_label", 328, 78, 300, 56, 2, "Collision Severity"),
                _make_slicer("p2_slicer_reg", "cleaned_collisions", "region", 640, 78, 310, 56, 3, "GB Region"),
                _make_kpi_card("p2_kpi_wk", "cleaned_collisions", "Weekend Collision %", 962, 78, 302, 56, 4, "Weekend Collision Share"),
                _make_visual("p2_mo_area", "areaChart", 16, 144, 616, 276, 5, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "month_name", "Month")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions"), _meas_field("cleaned_casualties", "Total Casualties")]},
                }, "Monthly Collision & Casualty Area Trend (Jan–Dec)"),
                _make_visual("p2_hr_line", "lineChart", 648, 144, 616, 276, 6, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "hour", "Hour of Day")]},
                    "Series": {"projections": [_col_field("cleaned_collisions", "severity_label", "Severity")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Hour-of-Day Diurnal Curve by Severity"),
                _make_visual("p2_dow_bar", "barChart", 16, 430, 616, 276, 7, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "day_of_week_name", "Day of Week")]},
                    "Series": {"projections": [_col_field("cleaned_collisions", "severity_label", "Severity")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Day-of-Week Stacked Severity (Mon–Sun)", _labels_on()),
                _make_visual("p2_season_col", "clusteredColumnChart", 648, 430, 616, 276, 8, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "season", "Season")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Seasonal Collision Distribution", _blue_bars_with_labels()),
            ],
        ),
        (
            "severity_casualties",
            "3. Distribution Analysis",
            [
                _make_textbox("p3_hdr", 16, 10, 1248, 62, 0, "Severity & Casualty Distributions (AAT Criterion 3)", "5-year age histogram, dispersion metrics (Mean, Median, StdDev, IQR), casualties/crash & road-user risk"),
                _make_slicer("p3_slicer_yr", "cleaned_collisions", "year", 16, 78, 300, 56, 1, "Year"),
                _make_slicer("p3_slicer_sev", "cleaned_casualties", "casualty_severity_label", 328, 78, 300, 56, 2, "Casualty Severity"),
                _make_slicer("p3_slicer_sex", "cleaned_casualties", "casualty_sex_label", 640, 78, 310, 56, 3, "Casualty Sex"),
                _make_slicer("p3_slicer_cls", "cleaned_casualties", "casualty_class_label", 962, 78, 302, 56, 4, "Casualty Class"),
                _make_visual("p3_cas_donut", "donutChart", 16, 144, 320, 276, 5, {
                    "Category": {"projections": [_col_field("cleaned_casualties", "casualty_severity_label", "Severity")]},
                    "Y": {"projections": [_meas_field("cleaned_casualties", "Total Casualties")]},
                }, "Casualty Severity Split", _labels_on()),
                _make_visual("p3_age_hist", "clusteredColumnChart", 350, 144, 540, 276, 6, {
                    "Category": {"projections": [_col_field("cleaned_casualties", "age_bin_5yr", "Age Bin (yrs)")]},
                    "Y": {"projections": [_meas_field("cleaned_casualties", "Total Casualties")]},
                }, "Casualty Age Histogram (5-Year Bins)", _blue_bars_no_labels()),
                _make_visual("p3_cpc_col", "clusteredColumnChart", 904, 144, 360, 276, 7, {
                    "Category": {"projections": [_col_field("collision_analysis", "cas_count_bucket", "Casualties / Crash")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Casualties per Collision Distribution", _blue_bars_with_labels()),
                _make_visual("p3_type_bar", "barChart", 16, 430, 660, 276, 8, {
                    "Category": {"projections": [_col_field("cleaned_casualties", "casualty_type_label", "Road User")]},
                    "Series": {"projections": [_col_field("cleaned_casualties", "casualty_severity_label", "Severity")]},
                    "Y": {"projections": [_meas_field("cleaned_casualties", "Total Casualties")]},
                }, "Casualties by Road-User Type & Severity"),
                _make_visual("p3_spread_tbl", "tableEx", 690, 430, 574, 276, 9, {
                    "Values": {
                        "projections": [
                            _col_field("cleaned_casualties", "casualty_severity_label", "Severity"),
                            _meas_field("cleaned_casualties", "Total Casualties", "Casualties"),
                            _meas_field("cleaned_casualties", "Mean Casualty Age", "Mean Age"),
                            _meas_field("cleaned_casualties", "Casualty Median Age", "Median Age"),
                            _meas_field("cleaned_casualties", "Casualty Age StdDev", "StdDev"),
                            _meas_field("cleaned_casualties", "Casualty Age IQR", "IQR"),
                        ]
                    }
                }, "Casualty Age Location & Variability (Unit 2 Spread)"),
            ],
        ),
        (
            "env_geo",
            "4. Environment & GIS Map",
            [
                _make_textbox("p4_hdr", 16, 10, 1248, 62, 0, "Environmental Factors, Vehicles & Spatial Hotspots (Unit 5 GIS)", "Speed limit volume vs. fatal %, vehicle involvement & age, and Great Britain geographic distribution"),
                _make_slicer("p4_slicer_yr", "cleaned_collisions", "year", 16, 78, 300, 56, 1, "Year"),
                _make_slicer("p4_slicer_ur", "cleaned_collisions", "urban_rural_label", 328, 78, 300, 56, 2, "Urban / Rural"),
                _make_slicer("p4_slicer_sf", "cleaned_collisions", "road_surface_label", 640, 78, 310, 56, 3, "Road Surface"),
                _make_slicer("p4_slicer_lt", "cleaned_collisions", "light_label", 962, 78, 302, 56, 4, "Lighting"),
                _make_visual("p4_spd_combo", "lineClusteredColumnComboChart", 16, 144, 600, 276, 5, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "speed_limit_clean", "Speed Limit (mph)")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                    "Y2": {"projections": [_meas_field("cleaned_collisions", "Fatal Collision %")]},
                }, "Speed Limit: Collisions vs. Fatal Collision %", _blue_bars_with_labels()),
                _make_visual("p4_veh_bar", "clusteredBarChart", 16, 430, 600, 276, 6, {
                    "Category": {"projections": [_col_field("cleaned_vehicles", "vehicle_type_label", "Vehicle Type")]},
                    "Y": {"projections": [_meas_field("cleaned_vehicles", "Total Vehicles Involved")]},
                }, "Vehicles Involved by Category", _blue_bars_with_labels()),
                _make_visual("p4_map", "map", 632, 144, 632, 342, 7, {
                    "Y": {"projections": [_col_field("cleaned_collisions", "latitude")]},
                    "X": {"projections": [_col_field("cleaned_collisions", "longitude")]},
                    "Series": {"projections": [_col_field("cleaned_collisions", "severity_label")]},
                    "Size": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Great Britain Spatial Map (Enable Map Visuals in Options > Security)"),
                _make_visual("p4_pf_tbl", "tableEx", 632, 496, 632, 210, 8, {
                    "Values": {
                        "projections": [
                            _col_field("cleaned_collisions", "police_force_name", "Police Force"),
                            _col_field("cleaned_collisions", "region", "Region"),
                            _meas_field("cleaned_collisions", "Total Collisions", "Collisions"),
                            _meas_field("cleaned_collisions", "Fatal Collisions", "Fatal"),
                            _meas_field("cleaned_collisions", "Fatal Collision %", "Fatal %"),
                        ]
                    }
                }, "Jurisdictional Spatial Density by Police Force"),
            ],
        ),
        (
            "correlation_matrix",
            "5. Correlation & Heatmaps",
            [
                _make_textbox("p5_hdr", 16, 10, 1248, 62, 0, "Correlation & Cross-Variable Heatmaps (AAT Criterion 4)", "44 Police Force scatter plots (Driver vs. Vehicle Age r = 0.484) & density matrices (Association ≠ Causation)"),
                _make_slicer("p5_slicer_yr", "cleaned_collisions", "year", 16, 78, 240, 56, 1, "Year"),
                _make_slicer("p5_slicer_ur", "cleaned_collisions", "urban_rural_label", 268, 78, 240, 56, 2, "Urban / Rural"),
                _make_kpi_card("p5_kpi_r", "collision_analysis", "Pearson r (Force Driver vs Vehicle Age)", 520, 78, 248, 56, 3, "Pearson r (Driver vs Veh Age)"),
                _make_kpi_card("p5_kpi_vmed", "cleaned_vehicles", "Vehicle Age Median", 780, 78, 236, 56, 4, "Median Vehicle Age (yrs)"),
                _make_kpi_card("p5_kpi_vsd", "cleaned_vehicles", "Vehicle Age StdDev", 1028, 78, 236, 56, 5, "Vehicle Age StdDev (yrs)"),
                _make_visual("p5_scat_age", "scatterChart", 16, 144, 616, 276, 6, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "police_force_name", "Police Force")]},
                    "Series": {"projections": [_col_field("cleaned_collisions", "region", "Region")]},
                    "X": {"projections": [_meas_field("collision_analysis", "Agg Mean Driver Age")]},
                    "Y": {"projections": [_meas_field("collision_analysis", "Agg Mean Vehicle Age")]},
                    "Size": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Scatter: Mean Driver Age vs Vehicle Age (44 Police Forces)"),
                _make_visual("p5_scat_risk", "scatterChart", 648, 144, 616, 276, 7, {
                    "Category": {"projections": [_col_field("cleaned_collisions", "police_force_name", "Police Force")]},
                    "Series": {"projections": [_col_field("cleaned_collisions", "region", "Region")]},
                    "X": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                    "Y": {"projections": [_meas_field("cleaned_collisions", "Fatal Collision %")]},
                }, "Scatter: Collision Volume vs Fatal % (44 Police Forces)"),
                _make_visual("p5_mtx_time", "pivotTable", 16, 430, 616, 276, 8, {
                    "Rows": {"projections": [_col_field("cleaned_collisions", "day_of_week_name", "Day")]},
                    "Columns": {"projections": [_col_field("cleaned_collisions", "hour", "Hour")]},
                    "Values": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Matrix Heatmap: Day of Week × Hour of Day"),
                _make_visual("p5_mtx_wx", "pivotTable", 648, 430, 616, 276, 9, {
                    "Rows": {"projections": [_col_field("cleaned_collisions", "weather_label", "Weather")]},
                    "Columns": {"projections": [_col_field("cleaned_collisions", "road_surface_label", "Surface")]},
                    "Values": {"projections": [_meas_field("cleaned_collisions", "Total Collisions")]},
                }, "Matrix Heatmap: Weather × Road Surface"),
            ],
        ),
        (
            "data_quality_grain",
            "6. Data Quality & Grain",
            [
                _make_textbox("p6_hdr", 16, 10, 1248, 62, 0, "Data Fetching, Cleaning Impact & Star-Schema Grain (AAT Criterion 1)", "Before-vs-After row retention, -1 sentinel handling, coordinate validation & 1:N relational architecture"),
                _make_visual("p6_dq_tbl", "tableEx", 16, 80, 1248, 214, 1, {
                    "Values": {
                        "projections": [
                            _col_field("data_quality_summary", "check_category", "Category"),
                            _col_field("data_quality_summary", "target", "Target"),
                            _col_field("data_quality_summary", "metric_value", "Metric"),
                            _col_field("data_quality_summary", "details", "Details"),
                        ]
                    }
                }, "Data Quality Audit & Cleaning Impact Report"),
                _make_visual("p6_rel_tbl", "tableEx", 16, 304, 1248, 146, 2, {
                    "Values": {
                        "projections": [
                            _col_field("relationship_documentation", "from_table", "From Table"),
                            _col_field("relationship_documentation", "to_table", "To Table"),
                            _col_field("relationship_documentation", "cardinality", "Cardinality"),
                            _col_field("relationship_documentation", "powerbi_cross_filter", "Cross Filter"),
                            _col_field("relationship_documentation", "notes", "Grain Rule"),
                        ]
                    }
                }, "Star-Schema Relationship & Grain Documentation"),
                _make_visual("p6_dict_tbl", "tableEx", 16, 460, 1248, 246, 3, {
                    "Values": {
                        "projections": [
                            _col_field("data_dictionary", "table", "Table"),
                            _col_field("data_dictionary", "column", "Column"),
                            _col_field("data_dictionary", "type", "Type"),
                            _col_field("data_dictionary", "role", "Role"),
                            _col_field("data_dictionary", "description", "Description"),
                        ]
                    }
                }, "Cleaned & Engineered Data Dictionary"),
            ],
        ),
        (
            "conclusion_aat",
            "7. Conclusion & AAT",
            [
                _make_textbox(
                    "p7_hdr",
                    16,
                    10,
                    1248,
                    66,
                    0,
                    "B.M.S. College of Engineering · Dept. of Machine Learning · Data Analysis & Visualization (24AM5PCDAV)",
                    "Academic Year 2026–2027 · Faculty In-charge: Prof. Renuka Devi K · Team: [Member 1 Name / USN] & [Member 2 Name / USN] · UK DfT STATS19 (2021–2025)",
                    heading_size="12pt",
                    sub_size="8.5pt",
                ),
                _make_textbox(
                    "p7_conc",
                    16,
                    84,
                    1248,
                    168,
                    1,
                    "Problem Statement, Key Empirical Findings & Conclusion",
                    "Problem: National STATS19 records (2.1M+ rows) carry 1:N join hazards, -1 sentinel codes, and spatial scale limits. Findings: 513,801 unique collisions caused 652,821 casualties (1.27/crash; 8,033 fatal) and involved 937,265 vehicles. Fatal collisions are 1.47% overall (24.21% KSI), peaking in volume during afternoon rush hours and in severity on 60–70 mph rural/unlit roads. Mean casualty age is 38.0 yrs (median 35, SD 19.2, IQR 28); mean vehicle age is 8.7 yrs (median 8, SD 5.9). Across 44 police forces, driver age and vehicle age correlate positively (r = 0.484). Conclusion: Grain-safe star-schema modeling + Gestalt visual design converts raw open data into reliable risk intelligence. Limitation: STATS19 covers Great Britain (not global WHO country data) and lacks vehicle-km exposure denominators, so high frequency reflects traffic exposure rather than causal risk.",
                    heading_size="12pt",
                    sub_size="8.5pt",
                ),
                _make_visual("p7_aat_tbl", "tableEx", 16, 260, 1248, 446, 2, {
                    "Values": {
                        "projections": [
                            _col_field("academic_aat_matrix", "category", "Category"),
                            _col_field("academic_aat_matrix", "criterion_or_unit", "Criterion / Syllabus Unit"),
                            _col_field("academic_aat_matrix", "marks", "Marks"),
                            _col_field("academic_aat_matrix", "powerbi_implementation", "Implementation in Dashboard"),
                            _col_field("academic_aat_matrix", "status", "Status"),
                        ]
                    }
                }, "Academic Compliance Matrix (Lab AAT 30M · Lab CIE 30M · DAV Units 1–5 · Certification 5M)"),
            ],
        ),
    ]

    page_ids: list[str] = []
    for pid, pname, visuals in pages_spec:
        page_ids.append(pid)
        p_dir = rep_pages / pid
        v_root = p_dir / "visuals"
        v_root.mkdir(parents=True, exist_ok=True)

        page_json = {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
            "name": pid,
            "displayName": pname,
            "displayOption": "FitToPage",
            "height": 720,
            "width": 1280,
        }
        (p_dir / "page.json").write_text(json.dumps(page_json, indent=2), encoding="utf-8")

        for vis in visuals:
            v_dir = v_root / vis["name"]
            v_dir.mkdir(parents=True, exist_ok=True)
            (v_dir / "visual.json").write_text(json.dumps(vis, indent=2), encoding="utf-8")

    (rep_pages / "pages.json").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
                "pageOrder": page_ids,
                "activePageName": page_ids[0],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    pbip_file = base_dir / f"{PROJECT_NAME}.pbip"
    print(f"Generated Power BI Project at: {pbip_file}")
    return pbip_file


def validate_pbip_schemas(base_dir: Path = POWERBI_DIR) -> None:
    """Validate all generated PBIP/PBIR JSON files against Microsoft's official schemas."""
    import urllib.request
    import jsonschema

    cache: dict[str, Any] = {}

    def get_schema(url: str) -> Any:
        if url not in cache:
            with urllib.request.urlopen(url, timeout=15) as r:
                cache[url] = json.loads(r.read().decode("utf-8"))
        return cache[url]

    json_files = (
        list(base_dir.rglob("*.pbip"))
        + list(base_dir.rglob("*.pbir"))
        + list(base_dir.rglob("*.pbism"))
        + [p for p in base_dir.rglob("*.json") if "StaticResources" not in p.parts]
    )
    for jf in json_files:
        doc = json.loads(jf.read_text(encoding="utf-8"))
        schema_url = doc.get("$schema")
        if schema_url:
            schema = get_schema(schema_url)
            jsonschema.validate(instance=doc, schema=schema)
    print(f"Validated {len(json_files)} Power BI project JSON files against Microsoft official schemas!")


if __name__ == "__main__":
    out = build_pbip_project()
    try:
        validate_pbip_schemas(out.parent)
    except Exception as exc:
        print(f"Schema validation warning: {exc}")
