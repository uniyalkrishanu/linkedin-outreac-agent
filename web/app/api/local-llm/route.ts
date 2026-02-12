import { NextRequest, NextResponse } from "next/server";
import { execFile } from "node:child_process";
import { promisify } from "node:util";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const execFileAsync = promisify(execFile);
const DEFAULT_MODEL = process.env.OLLAMA_MODEL ?? "llama3.1";
const OLLAMA_BASE_URL = process.env.OLLAMA_BASE_URL ?? "http://127.0.0.1:11434";

type LlmStatus = {
  ollamaInstalled: boolean;
  serverReachable: boolean;
  model: string;
  modelReady: boolean;
  availableModels: string[];
  message: string;
};

export async function GET(req: NextRequest) {
  const model = getModelFromReq(req) ?? DEFAULT_MODEL;
  const status = await inspectStatus(model);
  return NextResponse.json(status, { status: 200 });
}

export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => ({}));
  const model =
    typeof body?.model === "string" && body.model.trim().length > 0
      ? body.model.trim()
      : DEFAULT_MODEL;

  const before = await inspectStatus(model);
  if (!before.ollamaInstalled) {
    return NextResponse.json(
      {
        ...before,
        message:
          "Ollama is not installed on this machine. Install Ollama first, then retry model setup."
      },
      { status: 400 }
    );
  }

  if (!before.serverReachable) {
    return NextResponse.json(
      {
        ...before,
        message:
          "Ollama is installed but not reachable at OLLAMA_BASE_URL. Start Ollama, then retry."
      },
      { status: 400 }
    );
  }

  try {
    await runOllama(["pull", model], 25 * 60 * 1000);
  } catch (error) {
    const details = error instanceof Error ? error.message : String(error);
    const failed = await inspectStatus(model);
    return NextResponse.json(
      {
        ...failed,
        message: `Failed to pull model '${model}'. ${details}`
      },
      { status: 500 }
    );
  }

  const after = await inspectStatus(model);
  return NextResponse.json(
    {
      ...after,
      message: after.modelReady
        ? `Model '${model}' is installed and ready.`
        : `Model pull finished but '${model}' is still not visible in local list.`
    },
    { status: 200 }
  );
}

function getModelFromReq(req: NextRequest): string | null {
  const model = req.nextUrl.searchParams.get("model");
  if (!model) return null;
  const trimmed = model.trim();
  return trimmed.length > 0 ? trimmed : null;
}

async function inspectStatus(model: string): Promise<LlmStatus> {
  const isInstalled = await hasOllamaCommand();
  if (!isInstalled) {
    return {
      ollamaInstalled: false,
      serverReachable: false,
      model,
      modelReady: false,
      availableModels: [],
      message: "Ollama command not found in PATH."
    };
  }

  const tags = await fetchTags();
  if (!tags.ok) {
    return {
      ollamaInstalled: true,
      serverReachable: false,
      model,
      modelReady: false,
      availableModels: [],
      message: `Ollama command found, but API is not reachable at ${OLLAMA_BASE_URL}.`
    };
  }

  const availableModels = tags.models;
  const modelReady = isModelInstalled(availableModels, model);

  return {
    ollamaInstalled: true,
    serverReachable: true,
    model,
    modelReady,
    availableModels,
    message: modelReady
      ? `Model '${model}' is ready.`
      : `Model '${model}' is not installed yet.`
  };
}

async function hasOllamaCommand(): Promise<boolean> {
  try {
    await runOllama(["--version"], 5000);
    return true;
  } catch {
    return false;
  }
}

async function runOllama(args: string[], timeoutMs: number): Promise<string> {
  const { stdout, stderr } = await execFileAsync("ollama", args, {
    timeout: timeoutMs,
    maxBuffer: 8 * 1024 * 1024
  });
  const output = `${stdout ?? ""}\n${stderr ?? ""}`.trim();
  return output;
}

async function fetchTags(): Promise<{ ok: true; models: string[] } | { ok: false }> {
  try {
    const response = await fetch(`${OLLAMA_BASE_URL}/api/tags`, {
      method: "GET",
      cache: "no-store"
    });
    if (!response.ok) {
      return { ok: false };
    }

    const payload = await response.json().catch(() => ({}));
    const models = Array.isArray(payload?.models)
      ? payload.models
          .map((item: any) =>
            typeof item?.name === "string" ? item.name.trim() : ""
          )
          .filter((name: string) => name.length > 0)
      : [];

    return { ok: true, models };
  } catch {
    return { ok: false };
  }
}

function isModelInstalled(availableModels: string[], requestedModel: string): boolean {
  const req = requestedModel.toLowerCase();
  return availableModels.some((candidate) => {
    const low = candidate.toLowerCase();
    return low === req || low.startsWith(`${req}:`);
  });
}
