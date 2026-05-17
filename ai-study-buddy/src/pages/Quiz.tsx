import { useState } from "react";
import { Layout } from "@/components/Layout";
import { Difficulty, generateQuiz, QuizQuestion } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { QuizCard } from "@/components/QuizCard";
import { BrainCircuit, Loader2, Sparkles } from "lucide-react";
import { toast } from "sonner";

export default function Quiz() {
  const [topic, setTopic] = useState("");
  const [difficulty, setDifficulty] = useState<Difficulty>("intermediate");
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [loading, setLoading] = useState(false);

  const generate = async () => {
    if (!topic.trim()) return;
    setLoading(true);
    try {
      const res = await generateQuiz(topic, difficulty);
      setQuestions(res.questions ?? []);
      if (!res.questions?.length) toast.warning("No questions returned.");
    } catch {
      toast.error("Quiz generation failed. Is the backend reachable?");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout
      difficulty={difficulty}
      onDifficultyChange={setDifficulty}
      mode="quiz"
      onModeChange={() => {}}
      sources={[]}
      showSources={false}
      onToggleSources={() => {}}
    >
      <div className="flex-1 overflow-y-auto px-4 md:px-6 py-8">
        <div className="max-w-3xl mx-auto">
          <div className="text-center mb-8 animate-fade-in">
            <div className="w-14 h-14 mx-auto rounded-2xl bg-gradient-primary grid place-items-center shadow-glow mb-3">
              <BrainCircuit className="w-7 h-7 text-primary-foreground" />
            </div>
            <h1 className="text-2xl md:text-3xl font-bold mb-2">Quiz Generator</h1>
            <p className="text-muted-foreground text-sm">
              Test your understanding with AI-generated questions on any topic.
            </p>
          </div>

          <div className="glass-strong rounded-2xl p-4 mb-6 flex flex-col sm:flex-row gap-2 shadow-soft">
            <Input
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && generate()}
              placeholder="Enter a topic, e.g. 'Photosynthesis' or 'React hooks'"
              className="bg-secondary/50 border-border focus-visible:ring-primary/50"
            />
            <Button
              onClick={generate}
              disabled={loading || !topic.trim()}
              className="bg-gradient-primary hover:opacity-90 shadow-glow gap-2 shrink-0"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              Generate Quiz
            </Button>
          </div>

          <div className="space-y-4">
            {questions.map((q, i) => (
              <QuizCard key={i} index={i} question={q} />
            ))}
            {!loading && questions.length === 0 && (
              <div className="text-center py-12 text-muted-foreground text-sm">
                Type a topic above and we'll craft a quiz for you.
              </div>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
}
