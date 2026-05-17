import { useState } from "react";
import { QuizQuestion } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Check, X, Eye, EyeOff } from "lucide-react";
import { cn } from "@/lib/utils";

interface QuizCardProps {
  index: number;
  question: QuizQuestion;
}

export function QuizCard({ index, question }: QuizCardProps) {
  const [selected, setSelected] = useState<string | null>(null);
  const [reveal, setReveal] = useState(false);
  const hasChoices = question.options.length > 0;
  const correct = hasChoices && selected === question.answer;

  return (
    <div className="glass-strong rounded-2xl p-5 animate-slide-up shadow-soft">
      <div className="flex items-start gap-3 mb-4">
        <div className="w-8 h-8 rounded-xl bg-gradient-primary grid place-items-center text-primary-foreground text-sm font-semibold shadow-glow">
          {index + 1}
        </div>
        <p className="text-sm font-medium flex-1 leading-relaxed pt-1">{question.question}</p>
      </div>

      <div className="space-y-2 mb-3">
        {!hasChoices ? (
          <p className="text-xs text-muted-foreground px-1">
            No choices for this item — use reveal answer to check the model&apos;s answer.
          </p>
        ) : (
          question.options.map((opt) => {
          const isSelected = selected === opt;
          const isCorrect = opt === question.answer;
          const showState = selected !== null || reveal;
          return (
            <button
              key={opt}
              onClick={() => setSelected(opt)}
              disabled={selected !== null}
              className={cn(
                "w-full text-left text-sm px-4 py-3 rounded-xl border transition-smooth flex items-center gap-3",
                !showState && "border-border bg-secondary/40 hover:border-primary/40 hover:bg-secondary/70",
                showState && isCorrect && "border-success/60 bg-success/10 text-foreground",
                showState && isSelected && !isCorrect && "border-destructive/60 bg-destructive/10",
                showState && !isSelected && !isCorrect && "border-border bg-secondary/30 opacity-60",
              )}
            >
              <span className="flex-1">{opt}</span>
              {showState && isCorrect && <Check className="w-4 h-4 text-success" />}
              {showState && isSelected && !isCorrect && <X className="w-4 h-4 text-destructive" />}
            </button>
          );
          })
        )}
      </div>

      <div className="flex items-center justify-between gap-2">
        <Button
          size="sm"
          variant="ghost"
          onClick={() => setReveal((r) => !r)}
          className="text-xs gap-1.5 text-muted-foreground hover:text-foreground"
        >
          {reveal ? <><EyeOff className="w-3.5 h-3.5" /> Hide answer</> : <><Eye className="w-3.5 h-3.5" /> Reveal answer</>}
        </Button>
        {hasChoices && selected && (
          <span className={cn("text-xs font-medium", correct ? "text-success" : "text-destructive")}>
            {correct ? "Correct!" : `Answer: ${question.answer}`}
          </span>
        )}
      </div>

      {!hasChoices && reveal && question.answer && (
        <div className="mb-3 p-3 rounded-xl bg-secondary/60 border border-border/60 text-xs">
          <span className="text-foreground font-medium">Answer: </span>
          {question.answer}
        </div>
      )}

      {(reveal || selected) && question.explanation && (
        <div className="mt-3 p-3 rounded-xl bg-secondary/60 border border-border/60 text-xs text-muted-foreground leading-relaxed">
          <span className="text-foreground font-medium">Explanation: </span>
          {question.explanation}
        </div>
      )}
    </div>
  );
}
