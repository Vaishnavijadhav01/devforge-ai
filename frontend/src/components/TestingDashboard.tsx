import { useEffect, useState } from "react";
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from "recharts";
import { getTests } from "../services/api";

interface TestRun {
  id: string;
  total_tests: number;
  passed: number;
  failed: number;
  skipped: number;
  status: string;
  execution_time_ms: number;
  stdout: string;
  stderr: string;
}

const COLORS = { passed: "#22c55e", failed: "#ef4444", skipped: "#6b7280" };

export default function TestingDashboard({ projectId }: { projectId: string }) {
  const [runs, setRuns] = useState<TestRun[]>([]);

  useEffect(() => {
    getTests(projectId).then((res) => setRuns(res.data));
  }, [projectId]);

  if (runs.length === 0) {
    return <div className="card p-8 text-center text-gray-400">No test execution has run yet.</div>;
  }

  const latest = runs[0];
  const pieData = [
    { name: "passed", value: latest.passed },
    { name: "failed", value: latest.failed },
    { name: "skipped", value: latest.skipped },
  ].filter((d) => d.value > 0);

  return (
    <div className="grid grid-cols-3 gap-4">
      <div className="card p-5 flex flex-col items-center">
        <ResponsiveContainer width="100%" height={180}>
          <PieChart>
            <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={45} outerRadius={70}>
              {pieData.map((entry) => (
                <Cell key={entry.name} fill={COLORS[entry.name as keyof typeof COLORS]} />
              ))}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
        <div className="text-sm text-gray-400 mt-2">
          {latest.total_tests} total · {latest.execution_time_ms}ms
        </div>
      </div>

      <div className="card p-5 col-span-2 grid grid-cols-3 gap-4 content-start">
        <Stat label="Passed" value={latest.passed} color="text-green-400" />
        <Stat label="Failed" value={latest.failed} color="text-red-400" />
        <Stat label="Skipped" value={latest.skipped} color="text-gray-400" />
      </div>

      <div className="card p-4 col-span-3">
        <h4 className="text-xs uppercase text-gray-500 mb-2">Execution output</h4>
        <pre className="text-xs text-gray-300 whitespace-pre-wrap max-h-64 overflow-y-auto">
          {latest.stdout || "(no stdout captured)"}
        </pre>
        {latest.stderr && (
          <pre className="text-xs text-red-400 whitespace-pre-wrap max-h-40 overflow-y-auto mt-2">
            {latest.stderr}
          </pre>
        )}
      </div>
    </div>
  );
}

function Stat({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div>
      <div className={`text-3xl font-bold ${color}`}>{value}</div>
      <div className="text-sm text-gray-400">{label}</div>
    </div>
  );
}
