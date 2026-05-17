import { useCallback, useState } from "react";
import { Layout } from "@/components/Layout";
import { ingestDocument } from "@/lib/api";
import { Difficulty } from "@/lib/api";
import { CheckCircle2, FileText, Loader2, UploadCloud, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { Progress } from "@/components/ui/progress";

interface UploadItem {
  id: string;
  file: File;
  progress: number;
  status: "uploading" | "done" | "error";
}

export default function UploadPage() {
  const [difficulty, setDifficulty] = useState<Difficulty>("intermediate");
  const [items, setItems] = useState<UploadItem[]>([]);
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = useCallback((files: FileList | File[]) => {
    Array.from(files).forEach((file) => {
      const id = crypto.randomUUID();
      setItems((curr) => [...curr, { id, file, progress: 0, status: "uploading" }]);
      ingestDocument(file, (pct) => {
        setItems((curr) => curr.map((i) => (i.id === id ? { ...i, progress: pct } : i)));
      })
        .then(() => {
          setItems((curr) => curr.map((i) => (i.id === id ? { ...i, status: "done", progress: 100 } : i)));
          toast.success(`${file.name} ingested`);
        })
        .catch(() => {
          setItems((curr) => curr.map((i) => (i.id === id ? { ...i, status: "error" } : i)));
          toast.error(`Failed to ingest ${file.name}`);
        });
    });
  }, []);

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
      <div className="flex-1 overflow-y-auto px-4 md:px-6 py-8">
        <div className="max-w-2xl mx-auto">
          <div className="text-center mb-8 animate-fade-in">
            <div className="w-14 h-14 mx-auto rounded-2xl bg-gradient-primary grid place-items-center shadow-glow mb-3">
              <UploadCloud className="w-7 h-7 text-primary-foreground" />
            </div>
            <h1 className="text-2xl md:text-3xl font-bold mb-2">Upload Documents</h1>
            <p className="text-muted-foreground text-sm">
              Add PDFs, notes, or textbooks to your knowledge base. The tutor will cite them in answers.
            </p>
          </div>

          <label
            onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragOver(false);
              if (e.dataTransfer.files) handleFiles(e.dataTransfer.files);
            }}
            className={cn(
              "block border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-smooth",
              dragOver
                ? "border-primary bg-primary/5 shadow-glow"
                : "border-border bg-secondary/30 hover:border-primary/50 hover:bg-secondary/50",
            )}
          >
            <input
              type="file"
              multiple
              className="hidden"
              onChange={(e) => e.target.files && handleFiles(e.target.files)}
            />
            <UploadCloud className="w-10 h-10 mx-auto text-muted-foreground mb-3" />
            <p className="text-sm font-medium mb-1">Drop files here, or click to browse</p>
            <p className="text-xs text-muted-foreground">PDF, TXT, MD, DOCX — multiple files supported</p>
          </label>

          <div className="mt-6 space-y-2">
            {items.map((item) => (
              <div key={item.id} className="glass-strong rounded-xl p-3 flex items-center gap-3 animate-slide-up">
                <div className="w-9 h-9 rounded-lg bg-secondary grid place-items-center shrink-0">
                  <FileText className="w-4 h-4 text-muted-foreground" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <p className="text-sm font-medium truncate">{item.file.name}</p>
                    <span className="text-[11px] text-muted-foreground shrink-0">
                      {(item.file.size / 1024).toFixed(1)} KB
                    </span>
                  </div>
                  {item.status === "uploading" && <Progress value={item.progress} className="h-1.5" />}
                  {item.status === "done" && (
                    <p className="text-[11px] text-success flex items-center gap-1">
                      <CheckCircle2 className="w-3 h-3" /> Ingested into knowledge base
                    </p>
                  )}
                  {item.status === "error" && (
                    <p className="text-[11px] text-destructive flex items-center gap-1">
                      <X className="w-3 h-3" /> Upload failed
                    </p>
                  )}
                </div>
                {item.status === "uploading" && <Loader2 className="w-4 h-4 animate-spin text-primary" />}
                {item.status === "done" && <CheckCircle2 className="w-5 h-5 text-success" />}
              </div>
            ))}
          </div>
        </div>
      </div>
    </Layout>
  );
}
