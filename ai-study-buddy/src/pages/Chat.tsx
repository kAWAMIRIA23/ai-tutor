import { useEffect, useRef, useState } from "react";
import { Layout } from "@/components/Layout";
import { ChatBubble } from "@/components/ChatBubble";
import { ChatInput } from "@/components/ChatInput";
import { ChatMessage, Difficulty, RagSource, streamChat, explainConcept } from "@/lib/api";
import { Sparkles } from "lucide-react";
import { toast } from "sonner";

type Mode = "chat" | "tutor" | "quiz";

const STARTERS = [
  "Explain recursion with a real-world example",
  "Teach me the basics of neural networks",
  "What are SQL JOINs? Step-by-step please",
  "Help me understand the Pythagorean theorem",
];

export default function Chat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sources, setSources] = useState<RagSource[]>([]);
  const [difficulty, setDifficulty] = useState<Difficulty>("intermediate");
  const [mode, setMode] = useState<Mode>("chat");
  const [showSources, setShowSources] = useState(true);
  const [loading, setLoading] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const sessionIdRef = useRef<string | null>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const send = async (text: string) => {
    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      timestamp: Date.now(),
    };
    const assistantId = crypto.randomUUID();
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: "assistant",
      content: "",
      timestamp: Date.now(),
    };
    setMessages((m) => [...m, userMsg, assistantMsg]);
    setLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamChat(
        {
          message: text,
          session_id: sessionIdRef.current,
          difficulty,
        },
        (chunk) => {
          setMessages((curr) =>
            curr.map((m) => (m.id === assistantId ? { ...m, content: m.content + chunk } : m)),
          );
        },
        (srcs) => {
          setSources(srcs);
          setMessages((curr) =>
            curr.map((m) => (m.id === assistantId ? { ...m, sources: srcs } : m)),
          );
        },
        (sid) => {
          sessionIdRef.current = sid;
        },
        controller.signal,
      );
    } catch (err: unknown) {
      const errorName = err instanceof Error ? err.name : undefined;
      if (errorName !== "AbortError") {
        toast.error("Couldn't reach the tutor backend. Is FastAPI running?");
        setMessages((curr) =>
          curr.map((m) =>
            m.id === assistantId
              ? { ...m, content: "[Warning] Couldn't reach the AI Tutor backend. Make sure your FastAPI server is running at the configured URL." }
              : m,
          ),
        );
      }
    } finally {
      setLoading(false);
      abortRef.current = null;
    }
  };

  const stop = () => {
    abortRef.current?.abort();
    setLoading(false);
  };

  const explain = async (concept: string) => {
    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: `Explain this in tutor mode: ${concept.slice(0, 200)}${concept.length > 200 ? "…" : ""}`,
      timestamp: Date.now(),
    };
    const assistantId = crypto.randomUUID();
    setMessages((m) => [...m, userMsg, { id: assistantId, role: "assistant", content: "", timestamp: Date.now() }]);
    setLoading(true);
    try {
      const res = await explainConcept(concept, difficulty, sessionIdRef.current);
      if (res.session_id) sessionIdRef.current = res.session_id;
      setMessages((curr) => curr.map((m) => (m.id === assistantId ? { ...m, content: res.reply, sources: res.sources } : m)));
      if (res.sources) setSources(res.sources);
    } catch {
      toast.error("Explain request failed.");
      setMessages((curr) => curr.map((m) => (m.id === assistantId ? { ...m, content: "[Warning] /explain endpoint unavailable." } : m)));
    } finally {
      setLoading(false);
    }
  };

  const bookmark = (id: string) => {
    setMessages((curr) => curr.map((m) => (m.id === id ? { ...m, bookmarked: !m.bookmarked } : m)));
    toast.success("Saved to your library");
  };

  return (
    <Layout
      difficulty={difficulty}
      onDifficultyChange={setDifficulty}
      mode={mode}
      onModeChange={setMode}
      sources={sources}
      showSources={showSources}
      onToggleSources={() => setShowSources((s) => !s)}
    >
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 md:px-6 py-6">
        <div className="max-w-3xl mx-auto space-y-6">
          {messages.length === 0 ? (
            <div className="text-center pt-12 animate-fade-in">
              <div className="w-16 h-16 mx-auto rounded-2xl bg-gradient-primary grid place-items-center shadow-glow mb-4">
                <Sparkles className="w-8 h-8 text-primary-foreground" />
              </div>
              <h1 className="text-3xl md:text-4xl font-bold mb-2">
                Your personal <span className="text-gradient">AI Tutor</span>
              </h1>
              <p className="text-muted-foreground text-sm md:text-base mb-8 max-w-md mx-auto">
                Ask anything. Get step-by-step explanations grounded in your study material.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-w-2xl mx-auto">
                {STARTERS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="glass rounded-xl p-3 text-left text-sm text-muted-foreground hover:text-foreground hover:border-primary/40 transition-smooth"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m) => (
              <ChatBubble
                key={m.id}
                message={m}
                onExplain={explain}
                onBookmark={bookmark}
                onFollowUp={(q) => send(q)}
              />
            ))
          )}

          {loading && messages[messages.length - 1]?.content === "" && (
            <div className="flex items-center gap-2 px-12 text-muted-foreground text-xs">
              <span className="typing-dot inline-block w-1.5 h-1.5 rounded-full bg-primary" />
              <span className="typing-dot inline-block w-1.5 h-1.5 rounded-full bg-primary" />
              <span className="typing-dot inline-block w-1.5 h-1.5 rounded-full bg-primary" />
              <span>Tutor is thinking…</span>
            </div>
          )}
        </div>
      </div>

      <ChatInput onSend={send} loading={loading} onStop={stop} />
    </Layout>
  );
}
