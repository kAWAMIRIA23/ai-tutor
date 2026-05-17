import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Send, StopCircle, Mic } from "lucide-react";
import { cn } from "@/lib/utils";

interface ChatInputProps {
  onSend: (text: string) => void;
  loading?: boolean;
  onStop?: () => void;
  placeholder?: string;
}

export function ChatInput({ onSend, loading, onStop, placeholder }: ChatInputProps) {
  const [value, setValue] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (ref.current) {
      ref.current.style.height = "auto";
      ref.current.style.height = Math.min(ref.current.scrollHeight, 200) + "px";
    }
  }, [value]);

  const submit = () => {
    const v = value.trim();
    if (!v || loading) return;
    onSend(v);
    setValue("");
  };

  return (
    <div className="px-4 md:px-6 pb-4 md:pb-6 pt-2">
      <div
        className={cn(
          "glass-strong rounded-2xl shadow-elevated p-2 flex items-end gap-2 transition-smooth",
          "focus-within:ring-2 focus-within:ring-primary/50 focus-within:border-primary/40",
        )}
      >
        <Textarea
          ref={ref}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
          placeholder={placeholder ?? "Ask me anything — I'll teach it step by step…"}
          rows={1}
          className="resize-none border-0 bg-transparent focus-visible:ring-0 focus-visible:ring-offset-0 text-sm min-h-[40px] max-h-[200px] px-3 py-2"
        />

        <Button
          size="icon"
          variant="ghost"
          className="rounded-xl shrink-0 text-muted-foreground hover:text-foreground"
          aria-label="Voice input"
          type="button"
        >
          <Mic className="w-4 h-4" />
        </Button>

        {loading ? (
          <Button
            size="icon"
            onClick={onStop}
            variant="secondary"
            className="rounded-xl shrink-0"
            aria-label="Stop"
          >
            <StopCircle className="w-4 h-4" />
          </Button>
        ) : (
          <Button
            size="icon"
            onClick={submit}
            disabled={!value.trim()}
            className="rounded-xl shrink-0 bg-gradient-primary hover:opacity-90 shadow-glow"
            aria-label="Send"
          >
            <Send className="w-4 h-4" />
          </Button>
        )}
      </div>
      <p className="text-[10px] text-muted-foreground text-center mt-2">
        Press <kbd className="px-1 rounded bg-secondary border border-border">Enter</kbd> to send,{" "}
        <kbd className="px-1 rounded bg-secondary border border-border">Shift + Enter</kbd> for newline
      </p>
    </div>
  );
}
