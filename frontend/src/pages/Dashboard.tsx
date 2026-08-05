import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { FolderKanban, CheckCircle2, Clock, TrendingUp } from "lucide-react";
import { listProjects } from "../services/api";

interface ProjectListItem {
  id: string;
  name: string;
  status: string;
  created_at: string;
}

export default function Dashboard() {
  const { data, isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: async () => (await listProjects()).data as ProjectListItem[],
  });

  const projects = data || [];
  const completed = projects.filter((p) => p.status === "DONE").length;
  const active = projects.filter((p) => !["DONE", "FAILED", "DRAFT"].includes(p.status)).length;

  const stats = [
    { label: "Total projects", value: projects.length, icon: FolderKanban },
    { label: "Active projects", value: active, icon: Clock },
    { label: "Completed", value: completed, icon: CheckCircle2 },
    { label: "Success rate", value: projects.length ? `${Math.round((completed / projects.length) * 100)}%` : "—", icon: TrendingUp },
  ];

  return (
    <div className="max-w-6xl mx-auto">
      <h1 className="text-2xl font-semibold mb-6">Dashboard</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-10">
        {stats.map((s) => (
          <div key={s.label} className="card p-5">
            <s.icon className="text-accent mb-2" size={20} />
            <div className="text-2xl font-semibold">{s.value}</div>
            <div className="text-sm text-gray-400">{s.label}</div>
          </div>
        ))}
      </div>

      <h2 className="text-lg font-semibold mb-4">Recent projects</h2>
      {isLoading && <p className="text-gray-400">Loading...</p>}
      {!isLoading && projects.length === 0 && (
        <div className="card p-8 text-center text-gray-400">
          No projects yet. <Link to="/projects/new" className="text-accent">Create your first project</Link>.
        </div>
      )}
      <div className="space-y-2">
        {projects.map((p) => (
          <Link
            key={p.id}
            to={`/projects/${p.id}`}
            className="card p-4 flex items-center justify-between hover:border-accent transition-colors"
          >
            <div>
              <div className="font-medium">{p.name}</div>
              <div className="text-xs text-gray-500">{new Date(p.created_at).toLocaleString()}</div>
            </div>
            <StatusBadge status={p.status} />
          </Link>
        ))}
      </div>
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    DRAFT: "bg-gray-500/20 text-gray-300",
    DONE: "bg-green-500/20 text-green-400",
    FAILED: "bg-red-500/20 text-red-400",
    AWAITING_APPROVAL: "bg-yellow-500/20 text-yellow-400",
  };
  return (
    <span className={`text-xs px-2.5 py-1 rounded-full ${colors[status] || "bg-accent/20 text-accent-light"}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}
