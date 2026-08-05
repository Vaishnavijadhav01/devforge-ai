import { useState } from "react";
import { useNavigate } from "react-router-dom";
import toast from "react-hot-toast";
import { createProject } from "../services/api";

export default function CreateProject() {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [requirement, setRequirement] = useState("");
  const [targetPlatform, setTargetPlatform] = useState("web");
  const [language, setLanguage] = useState("");
  const [framework, setFramework] = useState("");
  const [database, setDatabase] = useState("");
  const [stackMode, setStackMode] = useState<"AI_RECOMMENDED" | "CUSTOM">("AI_RECOMMENDED");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await createProject({
        name,
        description,
        requirement_text: requirement,
        target_platform: targetPlatform,
        preferred_language: stackMode === "CUSTOM" ? language : null,
        preferred_framework: stackMode === "CUSTOM" ? framework : null,
        database_choice: stackMode === "CUSTOM" ? database : null,
        stack_mode: stackMode,
      });
      toast.success("Project created");
      navigate(`/projects/${res.data.id}`);
    } catch {
      toast.error("Could not create project");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-2xl font-semibold mb-6">Create a new project</h1>
      <form onSubmit={onSubmit} className="card p-6 space-y-5">
        <div>
          <label className="text-sm text-gray-400 mb-1 block">Project name</label>
          <input className="input" required value={name} onChange={(e) => setName(e.target.value)} />
        </div>
        <div>
          <label className="text-sm text-gray-400 mb-1 block">Description (optional)</label>
          <input className="input" value={description} onChange={(e) => setDescription(e.target.value)} />
        </div>
        <div>
          <label className="text-sm text-gray-400 mb-1 block">Software requirement</label>
          <textarea
            className="input min-h-[140px]"
            required
            placeholder="Describe what you want to build in as much detail as possible..."
            value={requirement}
            onChange={(e) => setRequirement(e.target.value)}
          />
        </div>
        <div>
          <label className="text-sm text-gray-400 mb-1 block">Target platform</label>
          <select className="input" value={targetPlatform} onChange={(e) => setTargetPlatform(e.target.value)}>
            <option value="web">Web</option>
            <option value="mobile">Mobile</option>
            <option value="api">API only</option>
            <option value="desktop">Desktop</option>
          </select>
        </div>

        <div>
          <label className="text-sm text-gray-400 mb-2 block">Technology stack</label>
          <div className="flex gap-3 mb-3">
            <button
              type="button"
              onClick={() => setStackMode("AI_RECOMMENDED")}
              className={stackMode === "AI_RECOMMENDED" ? "btn-primary text-sm" : "btn-secondary text-sm"}
            >
              AI Recommended Stack
            </button>
            <button
              type="button"
              onClick={() => setStackMode("CUSTOM")}
              className={stackMode === "CUSTOM" ? "btn-primary text-sm" : "btn-secondary text-sm"}
            >
              Custom Stack
            </button>
          </div>
          {stackMode === "CUSTOM" && (
            <div className="grid grid-cols-3 gap-3">
              <input className="input" placeholder="Language" value={language} onChange={(e) => setLanguage(e.target.value)} />
              <input className="input" placeholder="Framework" value={framework} onChange={(e) => setFramework(e.target.value)} />
              <input className="input" placeholder="Database" value={database} onChange={(e) => setDatabase(e.target.value)} />
            </div>
          )}
        </div>

        <button className="btn-primary w-full" disabled={loading}>
          {loading ? "Creating..." : "Create project"}
        </button>
      </form>
    </div>
  );
}
