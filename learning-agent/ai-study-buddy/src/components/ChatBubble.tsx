import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ChatMessage } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Bookmark, BookmarkCheck, GraduationCap, Sparkles, User } from "lucide-react";
import { Button } from "@/components/ui/button";

interface ChatBubbleProps {
  message: ChatMessage;
  onExplain?: (text: string) => void;
  onBookmark?: (id: string) => void;
  onFollowUp?: (q: string) => void;
}

const followUps = ["Explain simpler", "Give an example", "Quiz me on this"];

export function ChatBubble({ message, onExplain, onBookmark, onFollowUp }: ChatBubbleProps) {
  const isUser = message.role === "user";

  return (
    <div className={cn("flex gap-3 animate-slide-up", isUser ? "flex-row-reverse" : "flex-row")}>
      <div
        className={cn(
          "shrink-0 w-8 h-8 rounded-xl grid place-items-center shadow-soft",
          isUser ? "bg-secondary border border-border" : "bg-gradient-primary",
        )}
      >
        {isUser ? (
          <User className="w-4 h-4 text-foreground" />
        ) : (
          <Sparkles className="w-4 h-4 text-primary-foreground" />
        )}
      </div>

      <div className={cn("max-w-[85%] md:max-w-[75%] flex flex-col gap-2", isUser && "items-end")}>
        <div
          className={cn(
            "rounded-2xl px-4 py-3 shadow-soft",
            isUser
              ? "bg-gradient-primary text-primary-foreground rounded-tr-sm"
              : "glass rounded-tl-sm",
          )}
        >
          {isUser ? (
            <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.content}</p>
          ) : (
            <div className="prose-tutor">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content || "…"}
              </ReactMarkdown>
            </div>
          )}
        </div>

        {!isUser && message.content && (
          <div className="flex flex-wrap items-center gap-1.5">
            <Button
              size="sm"
              variant="ghost"
              className="h-7 text-[11px] gap-1 text-muted-foreground hover:text-foreground"
              onClick={() => onExplain?.(message.content)}
            >
              <GraduationCap className="w-3 h-3" /> Explain this
            </Button>
            <Button
              size="sm"
              variant="ghost"
              className="h-7 text-[11px] gap-1 text-muted-foreground hover:text-foreground"
              onClick={() => onBookmark?.(message.id)}
            >
              {message.bookmarked ? (
                <><BookmarkCheck className="w-3 h-3 text-accent" /> Saved</>
              ) : (
                <><Bookmark className="w-3 h-3" /> Save</>
              )}
            </Button>
            {followUps.map((f) => (
              <button
                key={f}
                onClick={() => onFollowUp?.(f)}
                className="text-[11px] px-2 py-1 rounded-full border border-border bg-secondary/40 text-muted-foreground hover:text-foreground hover:border-primary/40 transition-smooth"
              >
                {f}
              </button>
            ))}
          </div>
        )}

        <span className="text-[10px] text-muted-foreground px-1">
          {new Date(message.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </span>
      </div>
    </div>
  );
}
