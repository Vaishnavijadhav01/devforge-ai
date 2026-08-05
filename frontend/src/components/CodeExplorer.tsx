import { useEffect, useState } from "react";
import Editor from "@monaco-editor/react";
import { FileCode2, Save } from "lucide-react";
import toast from "react-hot-toast";
import { getFile, getFiles, updateFile } from "../services/api";

interface FileMeta {
  id: string;
  file_path: string;
  file_type: string | null;
  purpose: string | null;
  version: number;
}

function buildTree(files: FileMeta[]) {
  const roots: Record<string, unknown> = {};
  for (const f of files) {
    const parts = f.file_path.split("/");
    let node: any = roots;
    parts.forEach((part, i) => {
      if (i === parts.length - 1) {
        node[part] = { __file: f };
      } else {
        node[part] = node[part] || {};
        node = node[part];
      }
    });
  }
  return roots;
}

function languageFor(path: string) {
  if (path.endsWith(".py")) return "python";
  if (path.endsWith(".ts") || path.endsWith(".tsx")) return "typescript";
  if (path.endsWith(".js") || path.endsWith(".jsx")) return "javascript";
  if (path.endsWith(".json")) return "json";
  if (path.endsWith(".yml") || path.endsWith(".yaml")) return "yaml";
  if (path.endsWith(".md")) return "markdown";
  if (path.endsWith(".html")) return "html";
  if (path.endsWith(".css")) return "css";
  return "plaintext";
}

export default function CodeExplorer({ projectId }: { projectId: string }) {
  const [files, setFiles] = useState<FileMeta[]>([]);
  const [selected, setSelected] = useState<FileMeta | null>(null);
  const [content, setContent] = useState("");
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    getFiles(projectId).then((res) => setFiles(res.data));
  }, [projectId]);

  async function openFile(f: FileMeta) {
    const res = await getFile(projectId, f.id);
    setSelected(f);
    setContent(res.data.content);
    setDirty(false);
  }

  async function save() {
    if (!selected) return;
    await updateFile(projectId, selected.id, content);
    toast.success("Saved as new version");
    setDirty(false);
    getFiles(projectId).then((res) => setFiles(res.data));
  }

  const tree = buildTree(files);

  return (
    <div className="grid grid-cols-4 gap-4 h-[600px]">
      <div className="card p-3 overflow-y-auto col-span-1">
        <h4 className="text-xs uppercase text-gray-500 mb-2 px-1">Files ({files.length})</h4>
        <TreeView node={tree} onSelect={openFile} selectedId={selected?.id} />
      </div>
      <div className="card col-span-3 flex flex-col overflow-hidden">
        {selected ? (
          <>
            <div className="flex items-center justify-between px-4 py-2 border-b border-base-border">
              <div className="flex items-center gap-2 text-sm text-gray-300">
                <FileCode2 size={14} /> {selected.file_path}
                <span className="text-xs text-gray-500">v{selected.version}</span>
              </div>
              <button onClick={save} disabled={!dirty} className="btn-secondary text-xs flex items-center gap-1 disabled:opacity-40">
                <Save size={13} /> Save
              </button>
            </div>
            <div className="flex-1">
              <Editor
                theme="vs-dark"
                language={languageFor(selected.file_path)}
                value={content}
                onChange={(v) => {
                  setContent(v || "");
                  setDirty(true);
                }}
                options={{ fontSize: 13, minimap: { enabled: false } }}
              />
            </div>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center text-gray-500 text-sm">
            Select a file to view its contents
          </div>
        )}
      </div>
    </div>
  );
}

function TreeView({ node, onSelect, selectedId, prefix = "" }: {
  node: Record<string, any>; onSelect: (f: FileMeta) => void; selectedId?: string; prefix?: string;
}) {
  return (
    <ul className="text-sm">
      {Object.entries(node).sort(([a], [b]) => a.localeCompare(b)).map(([key, value]) => {
        if (value.__file) {
          const f = value.__file as FileMeta;
          return (
            <li key={prefix + key}>
              <button
                onClick={() => onSelect(f)}
                className={`w-full text-left px-2 py-1 rounded truncate hover:bg-white/5 ${
                  selectedId === f.id ? "text-accent" : "text-gray-300"
                }`}
              >
                {key}
              </button>
            </li>
          );
        }
        return (
          <li key={prefix + key} className="mb-1">
            <div className="px-2 py-1 text-gray-500 text-xs font-medium">{key}/</div>
            <div className="pl-3 border-l border-base-border ml-2">
              <TreeView node={value} onSelect={onSelect} selectedId={selectedId} prefix={prefix + key + "/"} />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
