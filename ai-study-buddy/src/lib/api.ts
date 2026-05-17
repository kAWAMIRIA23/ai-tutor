// API layer for the learning-agent FastAPI backend (python main.py serve).
// Set VITE_API_BASE_URL (see .env.example).

export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://127.0.0.1:8010";

export type Difficulty = "beginner" | "intermediate" | "advanced";
export type ChatRole = "user" | "assistant" | "system";

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  timestamp: number;
  sources?: RagSource[];
  bookmarked?: boolean;
}

export interface RagSource {
  filename: string;
  snippet: string;
  score?: number;
}

export interface QuizQuestion {
  question: string;
  options: string[];
  answer: string;
  explanation?: string;
}

export interface ChatResponse {
  reply: string;
  sources?: RagSource[];
  session_id?: string;
}

/** Backend RAG source shape: { text, file, score } */
interface BackendSourceRow {
  text?: string;
  file?: string;
  score?: number;
}

export function mapRagSources(raw: unknown): RagSource[] {
  if (!Array.isArray(raw)) return [];
  return (raw as BackendSourceRow[]).map((s) => {
    const file = String(s?.file ?? "");
    const text = String(s?.text ?? "");
    const score = typeof s?.score === "number" ? s.score : undefined;
    return {
      filename: file || "source",
      snippet: text.slice(0, 4000),
      score,
    };
  });
}

async function safeJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Request failed (${res.status}): ${text || res.statusText}`);
  }
  return res.json();
}

export async function sendChat(
  message: string,
  opts?: { session_id?: string | null; difficulty?: Difficulty },
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      session_id: opts?.session_id ?? null,
      difficulty: opts?.difficulty,
      stream: false,
    }),
  });
  const data = await safeJson<{ reply: string; session_id?: string; sources?: unknown }>(res);
  return {
    reply: data.reply,
    session_id: data.session_id,
    sources: mapRagSources(data.sources),
  };
}

/**
 * Streaming chat — SSE events: meta (session_id, sources), delta (text), end.
 */
export async function streamChat(
  payload: {
    message: string;
    session_id?: string | null;
    difficulty?: Difficulty;
    stream?: boolean;
  },
  onChunk: (text: string) => void,
  onSources?: (sources: RagSource[]) => void,
  onSessionId?: (id: string) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${API_BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream, application/json" },
    body: JSON.stringify({
      message: payload.message,
      session_id: payload.session_id ?? null,
      difficulty: payload.difficulty,
      stream: payload.stream !== false,
    }),
    signal,
  });

  if (!res.ok) throw new Error(`Chat failed: ${res.status}`);

  const ctype = res.headers.get("content-type") ?? "";

  if (ctype.includes("application/json")) {
    const data = (await res.json()) as { reply: string; session_id?: string; sources?: unknown };
    if (data.session_id) onSessionId?.(data.session_id);
    onChunk(data.reply);
    const srcs = mapRagSources(data.sources);
    if (srcs.length && onSources) onSources(srcs);
    return;
  }

  if (!res.body) {
    const text = await res.text();
    onChunk(text);
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    buffer = buffer.replace(/\r\n/g, "\n");

    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) !== -1) {
      const block = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      const dataLine = block.split("\n").find((l) => l.startsWith("data:"));
      if (!dataLine) continue;
      const raw = dataLine.replace(/^data:\s?/, "").trim();
      if (raw === "[DONE]") return;
      try {
        const parsed = JSON.parse(raw) as {
          event?: string;
          text?: string;
          session_id?: string;
          sources?: unknown;
          delta?: string;
          content?: string;
        };
        if (parsed.event === "meta") {
          if (parsed.session_id) onSessionId?.(parsed.session_id);
          if (parsed.sources && onSources) onSources(mapRagSources(parsed.sources));
        } else if (parsed.event === "delta" && parsed.text) {
          onChunk(parsed.text);
        } else if (parsed.event === "end" && parsed.session_id) {
          onSessionId?.(parsed.session_id);
        } else if (!parsed.event) {
          if (parsed.text) onChunk(parsed.text);
          else if (parsed.delta) onChunk(parsed.delta);
          else if (parsed.content) onChunk(parsed.content);
          if (parsed.sources && onSources) onSources(mapRagSources(parsed.sources));
        }
      } catch {
        onChunk(raw);
      }
    }
  }
}

interface BackendQuizQuestion {
  question: string;
  choices?: string[];
  options?: string[];
  answer?: string | null;
  explanation?: string;
}

export async function generateQuiz(
  topic: string,
  difficulty: Difficulty,
): Promise<{ questions: QuizQuestion[] }> {
  const res = await fetch(`${API_BASE_URL}/quiz`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic, difficulty }),
  });
  const data = await safeJson<{ questions?: BackendQuizQuestion[] }>(res);
  const questions: QuizQuestion[] = (data.questions ?? []).map((q) => ({
    question: q.question,
    options: q.choices ?? q.options ?? [],
    answer: q.answer ?? "",
    explanation: q.explanation,
  }));
  return { questions };
}

export async function explainConcept(
  concept: string,
  level: Difficulty,
  session_id?: string | null,
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE_URL}/explain`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      concept,
      level,
      session_id: session_id ?? null,
    }),
  });
  const data = await safeJson<{ reply: string; session_id?: string; sources?: unknown }>(res);
  return {
    reply: data.reply,
    session_id: data.session_id,
    sources: mapRagSources(data.sources),
  };
}

export async function ingestDocument(
  file: File,
  onProgress?: (pct: number) => void,
): Promise<{ added: number; source?: string; message?: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}/ingest`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) onProgress(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText) as { added: number; source?: string; message?: string });
        } catch {
          resolve({ added: 0, message: "ok" });
        }
      } else reject(new Error(`Upload failed: ${xhr.status}`));
    };
    xhr.onerror = () => reject(new Error("Network error"));
    const fd = new FormData();
    fd.append("file", file);
    xhr.send(fd);
  });
}

export async function checkOllamaStatus(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE_URL}/health`, { method: "GET" });
    return res.ok;
  } catch {
    return false;
  }
}
