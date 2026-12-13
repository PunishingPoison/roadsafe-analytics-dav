"use client";

import React, { useEffect, useState } from "react";
import { BookOpen, CheckCircle2, Clock, Download, GraduationCap } from "lucide-react";
import { apiGet } from "@/lib/api";
import { DAV_SYLLABUS_UNITS, GESTALT_PRINCIPLES } from "@/lib/constants";
import { formatDecimal, formatNumber, formatPercent } from "@/lib/format";
import { Badge, Card } from "@/components/ui/primitives";
import type { OverviewResponse, PipelineReport } from "@/types/analytics";

interface TeamInfo {
  member1Name: string;
  member1Usn: string;
  member2Name: string;
  member2Usn: string;
  semesterSection: string;
  certStatus: "Pending Student Evidence" | "Completed (Evidence Attached)";
  certScore: string;
  certReflection: string;
}

const DEFAULT_TEAM: TeamInfo = {
  member1Name: "",
  member1Usn: "",
  member2Name: "",
  member2Usn: "",
  semesterSection: "5th Sem — AI & ML",
  certStatus: "Pending Student Evidence",
  certScore: "",
  certReflection: "",
};

export default function DocumentationPage() {
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [report, setReport] = useState<PipelineReport | null>(null);
  const [team, setTeam] = useState<TeamInfo>(DEFAULT_TEAM);

  useEffect(() => {
    const saved = localStorage.getItem("roadsafe_team_meta");
    if (saved) {
      try {
        setTeam({ ...DEFAULT_TEAM, ...JSON.parse(saved) });
      } catch {
        // ignore
      }
    }
    apiGet<OverviewResponse>("/api/overview/kpis").then(setOverview).catch(() => {});
    apiGet<PipelineReport>("/api/data/quality").then(setReport).catch(() => {});
  }, []);

  const updateTeam = <K extends keyof TeamInfo>(key: K, val: TeamInfo[K]) => {
    setTeam((prev) => {
      const next = { ...prev, [key]: val };
      localStorage.setItem("roadsafe_team_meta", JSON.stringify(next));
      return next;
    });
  };

  const handleDownloadMarkdownSummary = () => {
    const k = overview?.kpis;
    const md = [
      "# RoadSafe Analytics — Academic Findings & Conclusion Summary",
      "",
      `**Course:** Data Analysis and Visualization (24AM5PCDAV) — BMS College of Engineering`,
      `**Faculty In-charge:** Prof. Renuka Devi K`,
      `**Team Member 1:** ${team.member1Name || "[Enter Name]"} (${team.member1Usn || "[Enter USN]"})`,
      `**Team Member 2:** ${team.member2Name || "[Enter Name]"} (${team.member2Usn || "[Enter USN]"})`,
      `**Semester & Section:** ${team.semesterSection}`,
      "",
      "## Processed Dataset Metrics (2021–2025)",
      k
        ? `- Total Unique Collisions: ${formatNumber(k.total_collisions)} (${formatNumber(k.fatal_collisions)} Fatal, ${formatNumber(k.serious_collisions)} Serious, ${formatNumber(k.slight_collisions)} Slight)`
        : "- Dataset metrics pending backend query.",
      k ? `- Total Casualties: ${formatNumber(k.total_casualties)} (${formatDecimal(k.avg_casualties_per_collision, 2)} casualties/collision)` : "",
      k ? `- Fatal Collision Percentage: ${formatPercent(k.fatal_collision_pct, 2)} | KSI Share: ${formatPercent(k.ksi_collision_pct, 1)}` : "",
      k ? `- Total Vehicles Involved: ${formatNumber(k.total_vehicles)}` : "",
      "",
      "## Automated Key Observations",
      ...(overview?.key_observations || []).map((o) => `- ${o}`),
      "",
      "## Conclusion",
      "RoadSafe Analytics demonstrates the full data analytics lifecycle on UK DfT STATS19 datasets: source ingestion, -1 sentinel & coordinate validation, 1:N relational grain isolation via DuckDB/Parquet, interactive multi-dimensional visualization, statistical hypothesis testing, and GIS hotspot mapping.",
    ]
      .filter(Boolean)
      .join("\n");

    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "RoadSafe_Report_Summary.md";
    a.click();
    URL.revokeObjectURL(url);
  };

  const k = overview?.kpis;

  return (
    <div className="space-y-6">
      {/* Header & Download */}
      <Card className="p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="space-y-1 max-w-3xl">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-[var(--accent-primary)]" />
            <h2 className="text-sm font-semibold">
              Findings, Conclusion, Gestalt Evaluation & AAT Compliance
            </h2>
          </div>
          <p className="text-xs text-[var(--ink-secondary)]">
            Stage 10 synthesizes the empirical results from the processed STATS19 datasets and maps every analytical component to the BMSCE 24AM5PCDAV syllabus, Lab CIE (30M), Lab AAT (30M), and Simplilearn certification (5M) rubrics.
          </p>
        </div>
        <button
          onClick={handleDownloadMarkdownSummary}
          className="inline-flex items-center gap-1.5 rounded-md bg-[var(--accent-primary)] px-3.5 py-2 text-xs font-medium text-white hover:opacity-90 shrink-0"
        >
          <Download className="h-3.5 w-3.5" />
          <span>Export Report Summary (.md)</span>
        </button>
      </Card>

      {/* Problem Statement, Objectives & Empirical Conclusion */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <Card className="lg:col-span-6 p-5 space-y-3">
          <h3 className="text-sm font-semibold">Problem Statement & Objectives</h3>
          <p className="text-xs text-[var(--ink-secondary)] leading-relaxed">
            <strong>Problem Statement:</strong> Raw national road-safety records span millions of incident, casualty, and vehicle rows with relational 1:N fan-out hazards,{" "}
            <code className="font-mono bg-[var(--bg-subtle)] px-1 rounded">-1</code> sentinel coding, and high spatial cardinality that cannot be explored directly in browser spreadsheets without aggregation bias.
          </p>
          <ul className="list-disc pl-4 space-y-1 text-xs text-[var(--ink-secondary)]">
            <li>Ingest and audit official UK DfT STATS19 2021–2025 datasets with zero 1:N join inflation.</li>
            <li>Engineer clean temporal, severity, regional, and cohort features persisted in DuckDB & Parquet.</li>
            <li>Deliver interactive temporal, demographic, environmental, statistical, and GIS dashboards.</li>
            <li>Generate clean relational star-schema exports for downstream Power BI reporting.</li>
          </ul>
        </Card>

        <Card className="lg:col-span-6 p-5 space-y-3">
          <h3 className="text-sm font-semibold">Empirical Findings & Conclusion</h3>
          {k ? (
            <ul className="list-disc pl-4 space-y-1 text-xs text-[var(--ink-secondary)]">
              <li>
                Across 2021–2025, <strong>{formatNumber(k.total_collisions)}</strong> unique collisions resulted in{" "}
                <strong>{formatNumber(k.total_casualties)}</strong> casualties ({formatDecimal(k.avg_casualties_per_collision, 2)}/collision) and involved{" "}
                <strong>{formatNumber(k.total_vehicles)}</strong> vehicles.
              </li>
              <li>
                Fatal collisions represent <strong>{formatPercent(k.fatal_collision_pct)}</strong> ({formatNumber(k.fatal_collisions)} incidents), while KSI collisions represent{" "}
                <strong>{formatPercent(k.ksi_collision_pct, 1)}</strong>.
              </li>
              <li>
                Valid Great Britain WGS84 coordinates cover <strong>{formatNumber(report?.integrity.coordinates.valid)}</strong> incidents, with{" "}
                <strong>{formatNumber(report?.integrity.coordinates.null)}</strong> null locations cleanly isolated from spatial rendering.
              </li>
              <li>
                Chi-square tests confirm statistically significant associations (<em>p</em> &lt; 0.0001) between collision severity and speed limit, urban/rural context, and lighting conditions, while reminding analysts that higher raw urban counts reflect traffic exposure rather than elevated per-trip risk.
              </li>
            </ul>
          ) : (
            <p className="text-xs text-[var(--ink-muted)]">Connect backend to load live summary numbers.</p>
          )}
        </Card>
      </div>

      {/* Gestalt Principles & DAV Syllabus Coverage */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <Card className="lg:col-span-6 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Application of Gestalt Principles (AAT 5 Marks)</h3>
            <Badge tone="accent">Unit 3</Badge>
          </div>
          <div className="space-y-2">
            {GESTALT_PRINCIPLES.map((g) => (
              <div key={g.principle} className="rounded-md border border-[var(--border-hairline)] p-3 text-xs">
                <div className="font-semibold text-[var(--ink-primary)]">{g.principle}</div>
                <p className="text-[var(--ink-secondary)] mt-0.5 leading-relaxed">{g.implementation}</p>
              </div>
            ))}
          </div>
        </Card>

        <Card className="lg:col-span-6 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">DAV Syllabus Alignment (24AM5PCDAV)</h3>
            <Badge tone="accent">Units 1–5</Badge>
          </div>
          <div className="space-y-2">
            {DAV_SYLLABUS_UNITS.map((u) => (
              <div key={u.unit} className="rounded-md border border-[var(--border-hairline)] p-3 text-xs">
                <div className="font-semibold text-[var(--ink-primary)]">{u.unit}</div>
                <div className="text-[11px] text-[var(--ink-muted)] mt-0.5">{u.topics}</div>
                <div className="text-[var(--ink-secondary)] mt-1">
                  <strong>Implemented:</strong> {u.demonstration}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* BMSCE Team Metadata & Certification Evidence */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <Card className="lg:col-span-6 p-5 space-y-3">
          <div className="flex items-center gap-2">
            <GraduationCap className="h-4 w-4 text-[var(--accent-primary)]" />
            <h3 className="text-sm font-semibold">
              B.M.S. College of Engineering — Team & Submission Details
            </h3>
          </div>
          <p className="text-[11px] text-[var(--ink-muted)]">
            Department of Machine Learning · Course: Data Analytics and Visualization (24AM5PCDAV) · Academic Year 2026–2027 · Faculty In-charge: <strong>Prof. Renuka Devi K</strong>
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
            <input
              placeholder="Team Member 1 Name"
              value={team.member1Name}
              onChange={(e) => updateTeam("member1Name", e.target.value)}
              className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            />
            <input
              placeholder="Team Member 1 USN"
              value={team.member1Usn}
              onChange={(e) => updateTeam("member1Usn", e.target.value)}
              className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            />
            <input
              placeholder="Team Member 2 Name"
              value={team.member2Name}
              onChange={(e) => updateTeam("member2Name", e.target.value)}
              className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            />
            <input
              placeholder="Team Member 2 USN"
              value={team.member2Usn}
              onChange={(e) => updateTeam("member2Usn", e.target.value)}
              className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            />
            <input
              placeholder="Semester & Section"
              value={team.semesterSection}
              onChange={(e) => updateTeam("semesterSection", e.target.value)}
              className="sm:col-span-2 rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            />
          </div>
        </Card>

        <Card className="lg:col-span-6 p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold">Certification Course Evidence (5 Marks)</h3>
            <Badge tone={team.certStatus === "Completed (Evidence Attached)" ? "success" : "serious"}>
              {team.certStatus === "Completed (Evidence Attached)" ? (
                <CheckCircle2 className="h-3 w-3" />
              ) : (
                <Clock className="h-3 w-3" />
              )}
              {team.certStatus}
            </Badge>
          </div>
          <p className="text-xs text-[var(--ink-secondary)]">
            Prescribed course:{" "}
            <a
              href="https://www.simplilearn.com/free-data-analyst-course-skillup"
              target="_blank"
              rel="noreferrer"
              className="text-[var(--accent-primary)] underline"
            >
              Simplilearn Free Data Analyst Course
            </a>{" "}
            (1M Completion + 2M Assessment + 1M Certificate + 1M Reflection). Completion is not claimed until you record your verified evidence below.
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
            <select
              value={team.certStatus}
              onChange={(e) =>
                updateTeam("certStatus", e.target.value as TeamInfo["certStatus"])
              }
              className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            >
              <option value="Pending Student Evidence">Pending Student Evidence</option>
              <option value="Completed (Evidence Attached)">Completed (Evidence Attached)</option>
            </select>
            <input
              placeholder="Assessment Score / Certificate ID"
              value={team.certScore}
              onChange={(e) => updateTeam("certScore", e.target.value)}
              className="rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            />
            <textarea
              rows={2}
              placeholder="Brief learning reflection connecting course to this STATS19 project..."
              value={team.certReflection}
              onChange={(e) => updateTeam("certReflection", e.target.value)}
              className="sm:col-span-2 rounded-md border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            />
          </div>
        </Card>
      </div>

      {/* Lab CIE & AAT Rubrics + Limitations + Viva Prep */}
      <Card className="p-5 space-y-4">
        <h3 className="text-sm font-semibold">
          Academic Rubric Mapping (Lab AAT 30M + Lab CIE 30M) & Viva Preparation
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="border border-[var(--border-hairline)] rounded-md p-3.5 space-y-2">
            <div className="font-semibold">Lab AAT Mini-Project Rubric (30 Marks)</div>
            <ul className="space-y-1 text-[var(--ink-secondary)]">
              <li>1. Data Import & Preparation (5M) — Stages 01–02 & Power BI exports</li>
              <li>2. Trend Analysis (5M) — Stages 03–04 line, area & monthly/hourly trends</li>
              <li>3. Distribution Analysis (5M) — Stage 05 histograms, frequency polygon & box plots</li>
              <li>4. Correlation Analysis (5M) — Stage 08 Pearson/Spearman heatmaps, scatter & Chi²</li>
              <li>5. Gestalt Principles (5M) — Consistent severity palette, card closure, proximity</li>
              <li>6. Dashboard Design & Communication (5M) — Global filters, grain labels & insights</li>
            </ul>
          </div>
          <div className="border border-[var(--border-hairline)] rounded-md p-3.5 space-y-2">
            <div className="font-semibold">Limitations, Global Scope Note & Viva Defense</div>
            <ul className="space-y-1 text-[var(--ink-secondary)]">
              <li>
                <strong>Geographic Scope:</strong> STATS19 covers Great Britain incident-level records (not global); no country-level WHO numbers are fabricated or joined.
              </li>
              <li>
                <strong>Exposure Bias:</strong> Raw crash counts reflect traffic volume; true per-mile risk requires traffic flow denominators.
              </li>
              <li>
                <strong>Key Viva Question:</strong> <em>Why not merge all 3 CSVs first?</em> Merging 1:N tables duplicates parent collision rows and inflates collision totals.
              </li>
              <li>
                <strong>References:</strong> UK DfT Road Safety Open Data (STATS19); Bruce, Bruce & Gedeck (2020); Ward, Grinstein & Keim (2010); Healy (2018); McKinney (2022).
              </li>
            </ul>
          </div>
        </div>
      </Card>
    </div>
  );
}
