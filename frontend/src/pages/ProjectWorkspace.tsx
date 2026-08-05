import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";
import {
  getProject, analyzeProject, approveStage, getReport,
} from "../services/api";
import { useProjectSocket } from "../hooks/useProjectSocket";
import AgentProgress from "../components/AgentProgress";
import CodeExplorer from "../components/CodeExplorer";
import ReviewDashboard from "../components/ReviewDashboard";
import TestingDashboard from "../components/TestingDashboard";
import { StatusBadge } from "./Dashboard";

const TABS = [
  "Overview", "Requirement", "Architecture", "Database", "APIs", "Plan",
  "Code", "Review", "Testing", "Report",
] as const;
type Tab = (typeof TABS)[number];

export default function ProjectWorkspace() {
  const { id } = useParams<{ id: string }>();
  const [tab, setTab] = useState<Tab>("Overview");
  const { events } = useProjectSocket(id);
  const qc = useQueryClient();

  const { data: project, refetch } = useQuery({
    queryKey: ["project", id],
    queryFn: async () => (await getProject(id!)).data,
    enabled: !!id,
    refetchInterval: 4000,
  });

  useEffect(() => {
    // Refresh project + related queries whenever an agent finishes a stage
    const last = events[events.length - 1];
    if (last && (last.status === "COMPLETED" || last.status === "FAILED")) {
      refetch();
      qc.invalidateQueries({ queryKey: ["files", id] });
    }
  }, [events, refetch, qc, id]);

  if (!project || !id) return <div className="text-gray-400">Loading project...</div>;

  const state = project.state || {};

  async function runAnalysis() {
    await analyzeProject(id!);
    toast.success("Requirement analysis started");
  }

  async function approve(stage: string, decision: "approve" | "reject") {
    await approveStage(id!, stage, decision);
    toast.success(decision === "approve" ? "Approved — moving to next stage" : "Rejected");
    refetch();
  }

  return (
    <div className="max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold">{project.name}</h1>
          <p className="text-sm text-gray-500">{project.description}</p>
        </div>
        <StatusBadge status={project.status} />
      </div>

      <div className="grid grid-cols-4 gap-6">
        <div className="col-span-1 space-y-4">
          <AgentProgress events={events} />

          {project.status === "DRAFT" && (
            <button onClick={runAnalysis} className="btn-primary w-full">Run requirement analysis</button>
          )}

          {project.status === "AWAITING_APPROVAL" && state.requirements_analysis && (
            <ApprovalCard
              title="Approve requirements?"
              onApprove={() => approve("requirements", "approve")}
              onReject={() => approve("requirements", "reject")}
            />
          )}

          {state.architecture && !state.database_schema && (
            <ApprovalCard
              title="Approve architecture & start build?"
              onApprove={() => approve("architecture", "approve")}
              onReject={() => approve("architecture", "reject")}
            />
          )}
        </div>

        <div className="col-span-3">
          <div className="flex gap-1 border-b border-base-border mb-5 overflow-x-auto">
            {TABS.map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`px-3 py-2 text-sm whitespace-nowrap border-b-2 transition-colors ${
                  tab === t ? "border-accent text-white" : "border-transparent text-gray-500 hover:text-gray-300"
                }`}
              >
                {t}
              </button>
            ))}
          </div>

          {tab === "Overview" && <OverviewTab project={project} />}
          {tab === "Requirement" && <JsonPanel data={state.requirements_analysis} empty="Requirement analysis has not run yet." />}
          {tab === "Architecture" && <ArchitectureTab data={state.architecture} />}
          {tab === "Database" && <ArchitectureTab data={state.database_schema} />}
          {tab === "APIs" && <JsonPanel data={state.api_design} empty="API design not generated yet." />}
          {tab === "Plan" && <PlanTab data={state.implementation_plan} />}
          {tab === "Code" && <CodeExplorer projectId={id} />}
          {tab === "Review" && <ReviewDashboard projectId={id} />}
          {tab === "Testing" && <TestingDashboard projectId={id} />}
          {tab === "Report" && <ReportTab projectId={id} />}
        </div>
      </div>
    </div>
  );
}

function ApprovalCard({ title, onApprove, onReject }: { title: string; onApprove: () => void; onReject: () => void }) {
  return (
    <div className="card p-4">
      <p className="text-sm mb-3">{title}</p>
      <div className="flex gap-2">
        <button onClick={onApprove} className="btn-primary flex-1 text-sm">Approve</button>
        <button onClick={onReject} className="btn-secondary flex-1 text-sm">Reject</button>
      </div>
    </div>
  );
}

function OverviewTab({ project }: { project: any }) {
  return (
    <div className="card p-6 space-y-3">
      <h3 className="font-semibold">Requirement</h3>
      <p className="text-sm text-gray-300 whitespace-pre-wrap">{project.requirement_text}</p>
    </div>
  );
}

function JsonPanel({ data, empty }: { data: any; empty: string }) {
  if (!data) return <div className="card p-8 text-center text-gray-400">{empty}</div>;
  return (
    <div className="card p-6 space-y-4">
      {Object.entries(data).map(([key, value]) => (
        <div key={key}>
          <h4 className="text-xs uppercase text-gray-500 mb-1">{key.replace(/_/g, " ")}</h4>
          {Array.isArray(value) ? (
            <ul className="list-disc list-inside text-sm text-gray-200 space-y-0.5">
              {value.map((v, i) => <li key={i}>{typeof v === "string" ? v : JSON.stringify(v)}</li>)}
            </ul>
          ) : typeof value === "boolean" ? (
            <span className="text-sm text-gray-200">{value ? "Yes" : "No"}</span>
          ) : typeof value === "object" ? (
            <pre className="text-xs text-gray-300 bg-base-panel rounded p-2 overflow-x-auto">{JSON.stringify(value, null, 2)}</pre>
          ) : (
            <p className="text-sm text-gray-200 whitespace-pre-wrap">{String(value)}</p>
          )}
        </div>
      ))}
    </div>
  );
}

function ArchitectureTab({ data }: { data: any }) {
  if (!data) return <div className="card p-8 text-center text-gray-400">Not generated yet.</div>;
  const diagram = data.mermaid_diagram || data.mermaid_er_diagram;
  return (
    <div className="space-y-4">
      {diagram && (
        <div className="card p-4">
          <h4 className="text-xs uppercase text-gray-500 mb-2">Diagram (Mermaid source)</h4>
          <pre className="text-xs text-accent-light bg-base-panel rounded p-3 overflow-x-auto">{diagram}</pre>
        </div>
      )}
      <JsonPanel data={data} empty="" />
    </div>
  );
}

function PlanTab({ data }: { data: any }) {
  if (!data?.tasks) return <div className="card p-8 text-center text-gray-400">Plan not generated yet.</div>;
  const phases: Record<string, any[]> = {};
  for (const t of data.tasks) {
    phases[t.phase] = phases[t.phase] || [];
    phases[t.phase].push(t);
  }
  return (
    <div className="grid md:grid-cols-3 gap-4">
      {Object.entries(phases).map(([phase, tasks]) => (
        <div key={phase} className="card p-4">
          <h4 className="text-sm font-semibold mb-3">{phase}</h4>
          <div className="space-y-2">
            {tasks.map((t) => (
              <div key={t.task_id} className="border border-base-border rounded-lg p-2.5">
                <div className="text-sm">{t.title}</div>
                <div className="text-xs text-gray-500 mt-1">{t.complexity} · {t.priority}</div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function ReportTab({ projectId }: { projectId: string }) {
  const { data, isError } = useQuery({
    queryKey: ["report", projectId],
    queryFn: async () => (await getReport(projectId)).data,
    retry: false,
  });
  if (isError || !data) return <div className="card p-8 text-center text-gray-400">Final report not generated yet.</div>;
  return (
    <div className="card p-6">
      <pre className="text-sm text-gray-200 whitespace-pre-wrap">{data.report_markdown}</pre>
    </div>
  );
}
