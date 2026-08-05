import { useEffect, useState } from "react";
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer } from "recharts";
import { getReviews } from "../services/api";

interface Issue {
  file: string;
  line: number | null;
  severity: string;
  category: string;
  description: string;
  why_it_matters: string;
  suggested_fix: string;
}

interface Review {
  id: string;
  overall_score: number;
  quality_score: number;
  security_score: number;
  performance_score: number;
  maintainability_score: number;
  issues: Issue[];
  created_at: string;
}

const SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"];
const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: "text-red-400 bg-red-500/10",
  HIGH: "text-orange-400 bg-orange-500/10",
  MEDIUM: "text-yellow-400 bg-yellow-500/10",
  LOW: "text-blue-400 bg-blue-500/10",
};

export default function ReviewDashboard({ projectId }: { projectId: string }) {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [filter, setFilter] = useState<string | null>(null);

  useEffect(() => {
    getReviews(projectId).then((res) => setReviews(res.data));
  }, [projectId]);

  if (reviews.length === 0) {
    return <div className="card p-8 text-center text-gray-400">No code review has run yet.</div>;
  }

  const latest = reviews[0];
  const chartData = [
    { metric: "Quality", value: latest.quality_score },
    { metric: "Security", value: latest.security_score },
    { metric: "Performance", value: latest.performance_score },
    { metric: "Maintainability", value: latest.maintainability_score },
  ];

  const grouped = SEVERITY_ORDER.map((sev) => ({
    severity: sev,
    issues: latest.issues.filter((i) => i.severity === sev),
  }));

  const visibleIssues = filter ? latest.issues.filter((i) => i.severity === filter) : latest.issues;

  return (
    <div className="grid grid-cols-3 gap-4">
      <div className="card p-5 col-span-1">
        <div className="text-4xl font-bold text-center mb-1">{latest.overall_score}</div>
        <div className="text-center text-sm text-gray-400 mb-4">Overall score</div>
        <ResponsiveContainer width="100%" height={200}>
          <RadarChart data={chartData} outerRadius={70}>
            <PolarGrid stroke="#232733" />
            <PolarAngleAxis dataKey="metric" tick={{ fill: "#9ca3af", fontSize: 11 }} />
            <Radar dataKey="value" stroke="#6366f1" fill="#6366f1" fillOpacity={0.4} />
          </RadarChart>
        </ResponsiveContainer>
      </div>

      <div className="card p-5 col-span-2">
        <div className="flex items-center gap-2 mb-4 flex-wrap">
          <button onClick={() => setFilter(null)} className={!filter ? "btn-primary text-xs" : "btn-secondary text-xs"}>
            All ({latest.issues.length})
          </button>
          {grouped.map((g) => (
            <button
              key={g.severity}
              onClick={() => setFilter(g.severity)}
              className={filter === g.severity ? "btn-primary text-xs" : "btn-secondary text-xs"}
            >
              {g.severity} ({g.issues.length})
            </button>
          ))}
        </div>
        <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
          {visibleIssues.length === 0 && <p className="text-gray-500 text-sm">No issues in this category.</p>}
          {visibleIssues.map((issue, i) => (
            <div key={i} className="border border-base-border rounded-lg p-3">
              <div className="flex items-center gap-2 mb-1.5">
                <span className={`text-xs px-2 py-0.5 rounded-full ${SEVERITY_COLORS[issue.severity] || ""}`}>
                  {issue.severity}
                </span>
                <span className="text-xs text-gray-500">{issue.category}</span>
                <span className="text-xs text-gray-500 ml-auto font-mono">
                  {issue.file}{issue.line ? `:${issue.line}` : ""}
                </span>
              </div>
              <p className="text-sm text-gray-200 mb-1">{issue.description}</p>
              <p className="text-xs text-gray-500 mb-1">{issue.why_it_matters}</p>
              <p className="text-xs text-green-400/80">Fix: {issue.suggested_fix}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
