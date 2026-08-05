import { Link } from "react-router-dom";
import { Bot, Boxes, GitBranch, ShieldCheck, TestTube2, Rocket } from "lucide-react";

const agents = [
  "Requirement Analysis", "Architecture", "Database Design", "API Design",
  "Planning", "Code Generation", "Code Review", "Code Fixing", "Testing",
  "Sandbox Execution", "Final Review",
];

const stack = [
  "React + Vite + TypeScript", "Tailwind CSS", "FastAPI", "SQLAlchemy",
  "PostgreSQL", "Redis", "Docker Sandbox", "Anthropic Claude",
];

const features = [
  { icon: Bot, title: "Multi-Agent Pipeline", desc: "Eleven specialized agents share one workflow state, from requirement analysis to final report." },
  { icon: Boxes, title: "Human-in-the-Loop", desc: "Approve requirements and architecture before expensive code generation runs." },
  { icon: GitBranch, title: "Versioned Code", desc: "Every generated file is versioned. Nothing is overwritten silently." },
  { icon: ShieldCheck, title: "Secure Sandbox", desc: "Generated code never runs on the host. Isolated Docker containers with network, CPU, memory, and time limits." },
  { icon: TestTube2, title: "Automated Testing", desc: "Unit, integration, API, edge-case, and negative tests generated straight from your requirements." },
  { icon: Rocket, title: "Real-Time Progress", desc: "Watch every agent run live over WebSockets, with output previews as they complete." },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-base-bg">
      <nav className="flex items-center justify-between px-8 py-5 border-b border-base-border">
        <div className="flex items-center gap-2 font-semibold text-lg">
          <Bot className="text-accent" size={22} />
          DevForge AI
        </div>
        <div className="flex gap-3">
          <Link to="/login" className="btn-secondary">Log in</Link>
          <Link to="/register" className="btn-primary">Get started</Link>
        </div>
      </nav>

      <section className="max-w-5xl mx-auto text-center px-6 pt-24 pb-16">
        <h1 className="text-4xl md:text-6xl font-bold tracking-tight mb-6">
          Your AI-powered <span className="text-accent">junior software engineer</span>
        </h1>
        <p className="text-gray-400 text-lg max-w-2xl mx-auto mb-10">
          Describe what you want to build. DevForge AI's coordinated agent workflow analyzes the
          requirement, designs the architecture, generates production-ready code, reviews it for
          bugs and security issues, writes tests, runs them in a sandbox, and delivers a complete project.
        </p>
        <div className="flex justify-center gap-4">
          <Link to="/register" className="btn-primary text-base px-6 py-3">Start building — it's free</Link>
          <a href="#how-it-works" className="btn-secondary text-base px-6 py-3">See how it works</a>
        </div>
      </section>

      <section id="how-it-works" className="max-w-5xl mx-auto px-6 py-16">
        <h2 className="text-2xl font-semibold mb-8 text-center">The agent workflow</h2>
        <div className="flex flex-wrap justify-center gap-3">
          {agents.map((a, i) => (
            <div key={a} className="card px-4 py-2 text-sm text-gray-300 flex items-center gap-2">
              <span className="text-accent font-mono text-xs">{String(i + 1).padStart(2, "0")}</span>
              {a}
            </div>
          ))}
        </div>
      </section>

      <section className="max-w-6xl mx-auto px-6 py-16 grid md:grid-cols-3 gap-6">
        {features.map((f) => (
          <div key={f.title} className="card p-6">
            <f.icon className="text-accent mb-3" size={24} />
            <h3 className="font-semibold mb-2">{f.title}</h3>
            <p className="text-sm text-gray-400">{f.desc}</p>
          </div>
        ))}
      </section>

      <section className="max-w-5xl mx-auto px-6 py-16 text-center">
        <h2 className="text-2xl font-semibold mb-8">Built on a modern stack</h2>
        <div className="flex flex-wrap justify-center gap-3">
          {stack.map((s) => (
            <span key={s} className="px-3 py-1.5 rounded-full text-xs bg-base-panel border border-base-border text-gray-300">
              {s}
            </span>
          ))}
        </div>
      </section>

      <footer className="text-center text-gray-500 text-sm py-10 border-t border-base-border">
        DevForge AI — built as a demonstration multi-agent engineering platform.
      </footer>
    </div>
  );
}
