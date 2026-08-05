import { Link, Outlet, useNavigate } from "react-router-dom";
import { Bot, LogOut, Plus } from "lucide-react";
import { useAuth } from "../hooks/useAuth";

export default function AppLayout() {
  const logout = useAuth((s) => s.logout);
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-base-bg">
      <nav className="flex items-center justify-between px-6 py-4 border-b border-base-border">
        <Link to="/dashboard" className="flex items-center gap-2 font-semibold">
          <Bot className="text-accent" size={20} />
          DevForge AI
        </Link>
        <div className="flex items-center gap-3">
          <Link to="/projects/new" className="btn-primary flex items-center gap-1.5 text-sm">
            <Plus size={16} /> New project
          </Link>
          <button
            onClick={() => {
              logout();
              navigate("/login");
            }}
            className="btn-secondary flex items-center gap-1.5 text-sm"
          >
            <LogOut size={16} /> Log out
          </button>
        </div>
      </nav>
      <main className="px-6 py-8">
        <Outlet />
      </main>
    </div>
  );
}
