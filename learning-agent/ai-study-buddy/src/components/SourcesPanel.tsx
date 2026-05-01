import { RagSource } from "@/lib/api";
import { FileText, Sparkles, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

interface SourcesPanelProps {
  sources: RagSource[];
  onClose?: () => void;
  className?: string;
}

export function SourcesPanel({ sources, onClose, className }: SourcesPanelProps) {
  return (
    <aside className={cn("glass-strong h-full w-full md:w-80 flex flex-col border-l border-border/60", className)}>
      <div className="px-4 py-3 border-b border-border/60 flex items-center gap-2">
        <Sparkles className="w-4 h-4 text-accent" />
        <h2 className="text-sm font-semibold flex-1">Retrieved Sources</h2>
        <span className="text-[10px] text-muted-foreground bg-secondary px-2 py-0.5 rounded-full">
          {sources.length}
        </span>
        {onClose && (
          <Button variant="ghost" size="icon" className="md:hidden h-7 w-7" onClick={onClose}>
            <X className="w-4 h-4" />
          </Button>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {sources.length === 0 ? (
          <div className="h-full grid place-items-center text-center px-4">
            <div>
              <div className="w-12 h-12 mx-auto rounded-2xl bg-secondary grid place-items-center mb-3">
                <FileText className="w-5 h-5 text-muted-foreground" />
              </div>
              <p className="text-sm text-muted-foreground">No sources yet</p>
              <p className="text-xs text-muted-foreground/70 mt-1">
                Sources from your knowledge base will appear here when the tutor cites them.
              </p>
            </div>
          </div>
        ) : (
          sources.map((s, i) => (
            <div
              key={i}
              className="glass rounded-xl p-3 hover:border-primary/40 transition-smooth animate-fade-in"
            >
              <div className="flex items-center gap-2 mb-2">
                <div className="w-6 h-6 rounded-md bg-gradient-accent grid place-items-center shrink-0">
                  <FileText className="w-3 h-3 text-primary-foreground" />
                </div>
                <p className="text-xs font-medium truncate flex-1" title={s.filename}>
                  {s.filename}
                </p>
                {s.score != null && (
                  <span className="text-[10px] text-accent font-mono">
                    {(s.score * 100).toFixed(0)}%
                  </span>
                )}
              </div>
              <p className="text-xs text-muted-foreground leading-relaxed line-clamp-4">{s.snippet}</p>
            </div>
          ))
        )}
      </div>
    </aside>
  );
}
