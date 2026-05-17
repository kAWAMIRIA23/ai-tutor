import { ReactNode, useState } from "react";
import { AppSidebar } from "./AppSidebar";
import { TopBar } from "./TopBar";
import { SourcesPanel } from "./SourcesPanel";
import { Difficulty, RagSource } from "@/lib/api";
import { Sheet, SheetContent } from "@/components/ui/sheet";

type Mode = "chat" | "tutor" | "quiz";

interface LayoutProps {
  children: ReactNode;
  difficulty: Difficulty;
  onDifficultyChange: (d: Difficulty) => void;
  mode: Mode;
  onModeChange: (m: Mode) => void;
  sources: RagSource[];
  showSources: boolean;
  onToggleSources: () => void;
}

export function Layout({
  children,
  difficulty,
  onDifficultyChange,
  mode,
  onModeChange,
  sources,
  showSources,
  onToggleSources,
}: LayoutProps) {
  const [mobileSourcesOpen, setMobileSourcesOpen] = useState(false);

  return (
    <div className="h-screen w-full flex overflow-hidden">
      {/* Desktop sidebar */}
      <div className="hidden md:flex">
        <AppSidebar />
      </div>

      <div className="flex-1 flex flex-col min-w-0">
        <TopBar
          difficulty={difficulty}
          onDifficultyChange={onDifficultyChange}
          mode={mode}
          onModeChange={onModeChange}
          showSources={showSources}
          onToggleSources={() => {
            // on mobile, toggle drawer instead
            if (window.innerWidth < 1024) setMobileSourcesOpen((o) => !o);
            else onToggleSources();
          }}
        />

        <div className="flex-1 flex min-h-0">
          <main className="flex-1 min-w-0 flex flex-col">{children}</main>

          {/* Desktop right panel */}
          {showSources && (
            <div className="hidden lg:flex">
              <SourcesPanel sources={sources} />
            </div>
          )}
        </div>
      </div>

      {/* Mobile sources drawer */}
      <Sheet open={mobileSourcesOpen} onOpenChange={setMobileSourcesOpen}>
        <SheetContent side="right" className="p-0 w-full sm:w-96 bg-transparent border-l border-border">
          <SourcesPanel sources={sources} onClose={() => setMobileSourcesOpen(false)} />
        </SheetContent>
      </Sheet>
    </div>
  );
}
