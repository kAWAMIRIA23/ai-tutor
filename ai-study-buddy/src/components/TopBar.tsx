import { Difficulty } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { Menu, BookOpen, GraduationCap, ListChecks, Eye, EyeOff } from "lucide-react";
import { AppSidebar } from "./AppSidebar";

type Mode = "chat" | "tutor" | "quiz";

interface TopBarProps {
  difficulty: Difficulty;
  onDifficultyChange: (d: Difficulty) => void;
  mode: Mode;
  onModeChange: (m: Mode) => void;
  showSources: boolean;
  onToggleSources: () => void;
}

const difficulties: { value: Difficulty; label: string }[] = [
  { value: "beginner", label: "Beginner" },
  { value: "intermediate", label: "Intermediate" },
  { value: "advanced", label: "Advanced" },
];

const modes: { value: Mode; label: string; icon: typeof BookOpen }[] = [
  { value: "chat", label: "Chat", icon: BookOpen },
  { value: "tutor", label: "Tutor", icon: GraduationCap },
  { value: "quiz", label: "Quiz", icon: ListChecks },
];

export function TopBar({ difficulty, onDifficultyChange, mode, onModeChange, showSources, onToggleSources }: TopBarProps) {
  return (
    <header className="glass-strong border-b border-border/60 px-4 md:px-6 py-3 flex items-center gap-3 z-10">
      {/* Mobile menu */}
      <Sheet>
        <SheetTrigger asChild>
          <Button variant="ghost" size="icon" className="md:hidden">
            <Menu className="w-5 h-5" />
          </Button>
        </SheetTrigger>
        <SheetContent side="left" className="p-0 w-64 bg-transparent border-r border-border">
          <AppSidebar />
        </SheetContent>
      </Sheet>

      <div className="flex items-center gap-1 p-1 rounded-xl bg-secondary/60 border border-border/60">
        {modes.map((m) => (
          <button
            key={m.value}
            onClick={() => onModeChange(m.value)}
            className={cn(
              "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-smooth",
              mode === m.value
                ? "bg-gradient-primary text-primary-foreground shadow-soft"
                : "text-muted-foreground hover:text-foreground",
            )}
          >
            <m.icon className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">{m.label}</span>
          </button>
        ))}
      </div>

      <div className="hidden md:flex items-center gap-1 p-1 rounded-xl bg-secondary/60 border border-border/60">
        {difficulties.map((d) => (
          <button
            key={d.value}
            onClick={() => onDifficultyChange(d.value)}
            className={cn(
              "px-3 py-1.5 rounded-lg text-xs font-medium transition-smooth",
              difficulty === d.value
                ? "bg-accent/20 text-accent border border-accent/30"
                : "text-muted-foreground hover:text-foreground",
            )}
          >
            {d.label}
          </button>
        ))}
      </div>

      <div className="ml-auto flex items-center gap-2">
        <Button variant="ghost" size="sm" onClick={onToggleSources} className="gap-1.5 text-xs">
          {showSources ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />}
          <span className="hidden sm:inline">Sources</span>
        </Button>
      </div>
    </header>
  );
}
