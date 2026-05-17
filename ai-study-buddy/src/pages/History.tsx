import { useState } from "react";
import { Layout } from "@/components/Layout";
import { Difficulty } from "@/lib/api";
import { History as HistoryIcon } from "lucide-react";

export default function History() {
  const [difficulty, setDifficulty] = useState<Difficulty>("intermediate");

  return (
    <Layout
      difficulty={difficulty}
      onDifficultyChange={setDifficulty}
      mode="chat"
      onModeChange={() => {}}
      sources={[]}
      showSources={false}
      onToggleSources={() => {}}
    >
      <div className="flex-1 grid place-items-center px-6 py-8">
        <div className="text-center max-w-md animate-fade-in">
          <div className="w-14 h-14 mx-auto rounded-2xl bg-gradient-primary grid place-items-center shadow-glow mb-3">
            <HistoryIcon className="w-7 h-7 text-primary-foreground" />
          </div>
          <h1 className="text-2xl font-bold mb-2">Learning History</h1>
          <p className="text-muted-foreground text-sm">
            Your past sessions, bookmarks and progress will appear here as you study.
          </p>
        </div>
      </div>
    </Layout>
  );
}
