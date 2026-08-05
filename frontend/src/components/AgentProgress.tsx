import { CheckCircle2, CircleDashed, Loader2, XCircle } from "lucide-react";
import { AgentEvent } from "../hooks/useProjectSocket";

const AGENT_LABELS: Record<string, string> = {
  requirement_analysis: "Requirement Analysis",
  architecture: "Architecture Design",
  database_design: "Database Design",
  api_design: "API Design",
  planning: "Project Planning",
  code_generation: "Code Generation",
  code_review: "Code Review",
  code_fixing: "Code Fixing",
  testing: "Testing",
  sandbox_execution: "Sandbox Execution",
  final_review: "Final Report",
};

export default function AgentProgress({ events }: { events: AgentEvent[] }) {
  const latestByAgent = new Map<string, AgentEvent>();
  for (const e of events) {
    if (e.agent) latestByAgent.set(e.agent, e);
  }

  const order = Object.keys(AGENT_LABELS);

  return (
    <div className="card p-5">
      <h3 className="font-semibold mb-4 text-sm text-gray-300">Agent workflow</h3>
      <div className="space-y-2">
        {order.map((agentKey) => {
          const evt = latestByAgent.get(agentKey);
          const status = evt?.status || "WAITING";
          return (
            <div key={agentKey} className="flex items-center gap-3 text-sm">
              <StatusIcon status={status} />
              <span className={status === "WAITING" ? "text-gray-500" : "text-gray-200"}>
                {AGENT_LABELS[agentKey]}
              </span>
              {evt?.current_file && status === "RUNNING" && (
                <span className="text-xs text-gray-500 truncate">— {evt.current_file}</span>
              )}
              {typeof evt?.progress === "number" && status === "RUNNING" && (
                <span className="text-xs text-accent ml-auto">{evt.progress}%</span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

function StatusIcon({ status }: { status: string }) {
  if (status === "COMPLETED") return <CheckCircle2 size={16} className="text-green-400 shrink-0" />;
  if (status === "RUNNING") return <Loader2 size={16} className="text-accent animate-spin shrink-0" />;
  if (status === "FAILED") return <XCircle size={16} className="text-red-400 shrink-0" />;
  return <CircleDashed size={16} className="text-gray-600 shrink-0" />;
}
