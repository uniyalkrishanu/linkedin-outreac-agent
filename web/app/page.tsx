"use client";

import { useEffect, useState } from "react";
import { Settings } from "lucide-react";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Textarea } from "../components/ui/textarea";

type AnalysisResult = {
  candidate_name: string;
  current_role: string;
  fit_score: number;
  reasoning: string;
  draft_message: string;
};

type LocalLlmStatus = {
  ollamaInstalled: boolean;
  serverReachable: boolean;
  model: string;
  modelReady: boolean;
  availableModels: string[];
  message: string;
};

export default function DashboardPage() {
  const [productDescription, setProductDescription] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [copied, setCopied] = useState(false);

  const [llmStatus, setLlmStatus] = useState<LocalLlmStatus | null>(null);
  const [isCheckingLlm, setIsCheckingLlm] = useState(true);
  const [isInstallingModel, setIsInstallingModel] = useState(false);
  const [setupMessage, setSetupMessage] = useState<string | null>(null);
  const [modelInput, setModelInput] = useState("llama3.1");

  useEffect(() => {
    void refreshLlmStatus();
  }, []);

  const refreshLlmStatus = async (model?: string) => {
    setIsCheckingLlm(true);
    setSetupMessage(null);
    try {
      const query = model?.trim() ? `?model=${encodeURIComponent(model.trim())}` : "";
      const response = await fetch(`/api/local-llm${query}`, { method: "GET" });
      const data = (await response.json()) as LocalLlmStatus;
      setLlmStatus(data);
      if (data.model && data.model !== modelInput) {
        setModelInput(data.model);
      }
    } catch {
      setSetupMessage("Unable to check local LLM status.");
    } finally {
      setIsCheckingLlm(false);
    }
  };

  const installOrPullModel = async () => {
    const model = modelInput.trim();
    if (!model) {
      setSetupMessage("Enter a model name first.");
      return;
    }

    setIsInstallingModel(true);
    setSetupMessage(null);
    try {
      const response = await fetch("/api/local-llm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model })
      });
      const data = (await response.json()) as LocalLlmStatus & { message?: string };
      setLlmStatus(data);
      setSetupMessage(data.message ?? (response.ok ? "Model setup complete." : "Model setup failed."));
    } catch {
      setSetupMessage("Failed to start model setup.");
    } finally {
      setIsInstallingModel(false);
    }
  };

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      setSelectedFile(file);
    }
  };

  const handleDrop = (event: React.DragEvent<HTMLLabelElement>) => {
    event.preventDefault();
    const file = event.dataTransfer.files?.[0];
    if (file && file.type === "application/pdf") {
      setSelectedFile(file);
    }
  };

  const handleDragOver = (event: React.DragEvent<HTMLLabelElement>) => {
    event.preventDefault();
  };

  const handleCopyDraft = async () => {
    if (!analysisResult?.draft_message) return;
    try {
      await navigator.clipboard.writeText(analysisResult.draft_message);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setAnalyzeError("Unable to copy to clipboard. You can copy the text manually.");
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile || !llmStatus?.modelReady) {
      return;
    }

    setIsAnalyzing(true);
    setAnalyzeError(null);
    setAnalysisResult(null);

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      if (productDescription.trim()) {
        formData.append("productContext", productDescription.trim());
      }

      const response = await fetch("/api/analyze", {
        method: "POST",
        body: formData
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.error || "Failed to analyze PDF.");
      }

      const data = await response.json();
      setAnalysisResult(data as AnalysisResult);
    } catch (error: any) {
      setAnalyzeError(error.message ?? "Unexpected error during analysis.");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const bannerVisible = !isCheckingLlm && (!llmStatus || !llmStatus.modelReady);
  const canAnalyze = !!selectedFile && !!llmStatus?.modelReady && !isAnalyzing;

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_#27272a,_#020617)]">
      <header className="border-b border-zinc-800/80 bg-zinc-950/80 backdrop-blur">
        <div className="container flex items-center justify-between py-4">
          <div className="flex flex-col gap-0.5">
            <div className="flex items-center gap-2">
              <span className="inline-flex h-6 w-6 items-center justify-center rounded-md bg-zinc-900 text-xs font-semibold text-zinc-200">
                L
              </span>
              <h1 className="text-sm font-semibold tracking-tight text-zinc-50 sm:text-base">
                LinkedIn Outreach Co-Pilot
              </h1>
            </div>
            <p className="text-xs text-zinc-500">
              Turn exported LinkedIn PDFs into concise, high-signal connection requests.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden text-[11px] text-zinc-500 sm:inline">
              Local-only AI via Ollama
            </span>
            <Button
              variant="ghost"
              size="icon"
              aria-label="Open local LLM settings"
              onClick={() => setIsSettingsOpen(true)}
            >
              <Settings className="h-4 w-4" />
            </Button>
          </div>
        </div>
        {bannerVisible && (
          <div className="border-t border-zinc-800/80 bg-amber-950/70">
            <div className="container flex flex-col items-start gap-2 py-3 text-xs text-amber-100 sm:flex-row sm:items-center sm:justify-between">
              <div className="space-y-0.5">
                <p className="font-medium text-amber-100">Local Ollama model required</p>
                <p className="max-w-2xl text-[11px] text-amber-200/80">
                  Install Ollama, then pull a local model (for example `llama3.1`) in settings before analysis.
                </p>
              </div>
              <Button
                size="sm"
                variant="outline"
                className="border-amber-500/70 text-amber-50 hover:bg-amber-900/60"
                onClick={() => setIsSettingsOpen(true)}
              >
                Open settings
              </Button>
            </div>
          </div>
        )}
      </header>

      <main className="container space-y-4 py-6 sm:py-8">
        <div className="grid gap-4 md:grid-cols-[minmax(0,2fr)_minmax(0,1.2fr)]">
          <section aria-labelledby="product-description-heading" className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h2
                id="product-description-heading"
                className="text-xs font-medium tracking-wide text-zinc-400 uppercase"
              >
                Product context
              </h2>
              <p className="text-[11px] text-zinc-500">
                Describe what you&apos;re selling so messages feel relevant.
              </p>
            </div>
            <Card>
              <CardContent className="space-y-3">
                <Textarea
                  placeholder="Example: I help Series A-C B2B SaaS teams book more qualified demos using outbound playbooks that combine intent data, sequencing, and coaching."
                  value={productDescription}
                  onChange={(event) => setProductDescription(event.target.value)}
                />
                <p className="text-[11px] text-zinc-500">
                  Product context is sent only for the current analysis request.
                </p>
              </CardContent>
            </Card>
          </section>

          <section aria-labelledby="upload-heading" className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h2 id="upload-heading" className="text-xs font-medium tracking-wide text-zinc-400 uppercase">
                LinkedIn profile PDF
              </h2>
              <p className="text-[11px] text-zinc-500">
                Export from LinkedIn &quot;Save to PDF&quot;, then drop it here.
              </p>
            </div>
            <Card>
              <CardContent className="space-y-3">
                <label
                  htmlFor="profile-pdf"
                  onDrop={handleDrop}
                  onDragOver={handleDragOver}
                  className="group relative flex cursor-pointer flex-col items-center justify-center gap-2 rounded-md border border-dashed border-zinc-700/80 bg-zinc-950/60 px-4 py-10 text-center transition hover:border-zinc-500 hover:bg-zinc-900/80"
                >
                  <div className="flex flex-col items-center gap-2">
                    <div className="rounded-full border border-zinc-700 bg-zinc-900/80 px-3 py-1 text-[11px] font-medium text-zinc-300">
                      Drop LinkedIn PDF here
                    </div>
                    <p className="text-xs text-zinc-400">or click to browse your files</p>
                    <p className="mt-1 text-[11px] text-zinc-500">
                      We <span className="font-semibold">never</span> scrape LinkedIn HTML and
                      we <span className="font-semibold">never</span> store your PDFs server-side.
                    </p>
                  </div>
                  <input
                    id="profile-pdf"
                    type="file"
                    accept="application/pdf"
                    className="sr-only"
                    onChange={handleFileChange}
                  />
                </label>
                {selectedFile && (
                  <div className="rounded-md border border-zinc-800 bg-zinc-950/70 px-3 py-2 text-xs text-zinc-300">
                    <p className="font-medium">{selectedFile.name}</p>
                    {!analysisResult ? (
                      <p className="mt-0.5 text-[11px] text-zinc-500">
                        The PDF will be parsed and analyzed by local Ollama.
                      </p>
                    ) : (
                      <p className="mt-0.5 text-[11px] text-zinc-500">
                        Analysis complete. See the draft and fit score below.
                      </p>
                    )}
                  </div>
                )}
                <Button
                  type="button"
                  className="w-full"
                  disabled={!canAnalyze}
                  variant={canAnalyze ? "default" : "outline"}
                  onClick={handleAnalyze}
                >
                  {isAnalyzing ? "Analyzing with local Ollama..." : "Analyze profile locally"}
                </Button>
                {analyzeError && <p className="text-[11px] text-red-400">{analyzeError}</p>}
              </CardContent>
            </Card>
          </section>
        </div>

        {isAnalyzing && (
          <section aria-label="Analysis loading" className="mt-2">
            <Card className="border-zinc-800/80 bg-zinc-950/60">
              <CardContent className="flex items-center justify-between gap-3 py-3 text-xs text-zinc-300">
                <p>Analyzing profile with local Ollama...</p>
                <p className="text-[11px] text-zinc-500">Parsing PDF, scoring fit, and drafting a sub-290 character note.</p>
              </CardContent>
            </Card>
          </section>
        )}

        {analysisResult && (
          <section aria-label="Candidate card" className="mt-2">
            <Card className="border-zinc-800/80 bg-zinc-950/70">
              <CardHeader className="flex flex-row items-center justify-between gap-3 border-b border-zinc-800/80 px-4 py-3">
                <div>
                  <CardTitle className="text-xs font-semibold uppercase tracking-wide text-zinc-400">
                    Candidate summary
                  </CardTitle>
                  <CardDescription className="text-[11px] text-zinc-400">
                    Review the fit score and personalize before sending on LinkedIn.
                  </CardDescription>
                </div>
                <div className="rounded-full border border-zinc-800 bg-zinc-950 px-3 py-1 text-[11px] font-medium text-zinc-200">
                  Fit: {analysisResult.fit_score}/100
                </div>
              </CardHeader>
              <CardContent className="space-y-3 px-4 py-3 text-xs text-zinc-200">
                <div>
                  <p className="font-semibold text-zinc-50">{analysisResult.candidate_name}</p>
                  <p className="mt-0.5 text-[11px] text-zinc-400">{analysisResult.current_role}</p>
                  <p className="mt-1 text-[11px] text-zinc-400">{analysisResult.reasoning}</p>
                </div>
                <div className="space-y-2 rounded-md border border-zinc-800 bg-zinc-950/80 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-400">
                      Draft connection note
                    </p>
                    <p className="text-[10px] text-zinc-500">{analysisResult.draft_message.length}/290 chars</p>
                  </div>
                  <p className="whitespace-pre-line text-xs text-zinc-100">{analysisResult.draft_message}</p>
                  <div className="flex items-center justify-between gap-2 pt-1">
                    <p className="text-[10px] text-zinc-500">Copy and paste manually into LinkedIn. No auto-sending.</p>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      className="h-7 px-3 text-[11px]"
                      onClick={handleCopyDraft}
                    >
                      {copied ? "Copied" : "Copy message"}
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </section>
        )}
      </main>

      {isSettingsOpen && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/60 px-4 backdrop-blur" role="dialog" aria-modal="true">
          <div className="w-full max-w-md">
            <Card className="border-zinc-800 bg-zinc-950">
              <CardHeader>
                <CardTitle>Local LLM setup</CardTitle>
                <CardDescription>
                  This app uses local Ollama only. No API keys and no Helicone proxy.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-1.5">
                  <label htmlFor="ollama-model" className="text-xs font-medium text-zinc-300">
                    Ollama model
                  </label>
                  <Input
                    id="ollama-model"
                    type="text"
                    autoComplete="off"
                    spellCheck={false}
                    placeholder="llama3.1"
                    value={modelInput}
                    onChange={(event) => setModelInput(event.target.value)}
                  />
                  <p className="text-[11px] leading-relaxed text-zinc-500">
                    Example values: `llama3.1`, `llama3.1:8b`, `llama3.2`.
                  </p>
                </div>

                <div className="rounded-md border border-zinc-800 bg-zinc-900/60 p-3 text-[11px] text-zinc-300">
                  {isCheckingLlm ? (
                    <p>Checking local Ollama status...</p>
                  ) : (
                    <div className="space-y-1">
                      <p>Ollama installed: {llmStatus?.ollamaInstalled ? "Yes" : "No"}</p>
                      <p>Ollama server reachable: {llmStatus?.serverReachable ? "Yes" : "No"}</p>
                      <p>Requested model ready: {llmStatus?.modelReady ? "Yes" : "No"}</p>
                      <p className="text-zinc-400">{llmStatus?.message}</p>
                    </div>
                  )}
                </div>

                {setupMessage && <p className="text-[11px] text-zinc-400">{setupMessage}</p>}

                <div className="flex items-center justify-end gap-2 pt-1">
                  <Button type="button" variant="ghost" size="sm" onClick={() => setIsSettingsOpen(false)}>
                    Close
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => void refreshLlmStatus(modelInput)}
                    disabled={isCheckingLlm || isInstallingModel}
                  >
                    Refresh status
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    onClick={installOrPullModel}
                    disabled={isCheckingLlm || isInstallingModel}
                  >
                    {isInstallingModel ? "Installing..." : "Install model"}
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
