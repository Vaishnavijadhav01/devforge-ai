import { useEffect, useRef, useState } from "react";
import { WS_BASE } from "../services/api";

export interface AgentEvent {
  type: string;
  agent?: string;
  status?: string;
  progress?: number;
  current_file?: string;
  output?: unknown;
  error?: string;
  iteration?: number;
}

export function useProjectSocket(projectId: string | undefined) {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!projectId) return;
    const ws = new WebSocket(`${WS_BASE}/ws/projects/${projectId}`);
    wsRef.current = ws;

    ws.onmessage = (msg) => {
      try {
        const data = JSON.parse(msg.data) as AgentEvent;
        setEvents((prev) => [...prev, data]);
      } catch {
        // ignore malformed frames
      }
    };

    return () => {
      ws.close();
    };
  }, [projectId]);

  return { events };
}
