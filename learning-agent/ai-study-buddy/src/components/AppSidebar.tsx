import { NavLink, useLocation } from "react-router-dom";
import { MessageSquare, BrainCircuit, Upload, History, Sparkles, Circle } from "lucide-react";
import { cn } from "@/lib/utils";
import { useEffect, useState } from "react";
import { checkOllamaStatus } from "@/lib/api";

const items = [
  { to: "/", label: "Chat", icon: MessageSquare },
  { to: "/quiz", label: "Quiz Generator", icon: BrainCircuit },
  { to: "/upload", label: "Upload Documents", icon: Upload },
  { to: "/history", label: "Learning History", icon: History },
];

interface AppSidebarProps {
  onNavigate?: () => void;
}

export function AppSidebar({ onNavigate }: AppSidebarProps) {
  const { pathname } = useLocation();
  const [online, setOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    const ping = async () => {
      const ok = await checkOllamaStatus();
      if (active) setOnline(ok);
    };
    ping();
    const id = setInterval(ping, 15000);
    return () => { active = false; clearInterval(id); };
  }, []);

  return (
    <aside className="glass-strong h-full w-64 flex-col p-4 flex">
      <div className="flex items-center gap-2 px-2 py-3 mb-4">
        <div className="w-9 h-9 rounded-xl bg-gradient-primary grid place-items-center shadow-glow">
          <Sparkles className="w-5 h-5 text-primary-foreground" />
        </div>
        <div>
          <h1 className="font-semibold text-base leading-none">AI Tutor</h1>
          <p className="text-[11px] text-muted-foreground mt-1">Learn, faster.</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1">
        {items.map((item) => {
          const active = pathname === item.to;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onNavigate}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-smooth group",
                active
                  ? "bg-gradient-primary text-primary-foreground shadow-soft"
                  : "text-sidebar-foreground hover:bg-sidebar-accent hover:text-foreground",
              )}
            >
              <item.icon className={cn("w-4 h-4", active ? "" : "text-muted-foreground group-hover:text-foreground")} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="mt-4 p-3 rounded-xl glass border border-border/60">
        <div className="flex items-center gap-2">
          <span
            className={cn(
              "relative flex h-2 w-2 rounded-full",
              online === null ? "bg-muted-foreground" : online ? "bg-success" : "bg-destructive",
            )}
          >
            {online && (
              <span className="absolute inset-0 rounded-full bg-success animate-ping opacity-60" />
            )}
          </span>
          <div className="flex-1">
            <p className="text-xs font-medium">
              Ollama {online === null ? "checking…" : online ? "running" : "disconnected"}
            </p>
            <p className="text-[10px] text-muted-foreground">Local model backend</p>
          </div>
          <Circle className="w-3 h-3 text-muted-foreground" />
        </div>
      </div>
    </aside>
  );
}
