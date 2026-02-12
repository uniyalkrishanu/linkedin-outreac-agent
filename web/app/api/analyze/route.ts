import { NextRequest, NextResponse } from "next/server";
import { createRequire } from "module";
import path from "path";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
const OLLAMA_BASE_URL = process.env.OLLAMA_BASE_URL ?? "http://127.0.0.1:11434";
const OLLAMA_MODEL = process.env.OLLAMA_MODEL ?? "llama3.1";

const require = createRequire(import.meta.url);
const { PDFParse } = require("pdf-parse");
const pdfWorkerPath = path.join(
  process.cwd(),
  "node_modules",
  "pdfjs-dist",
  "legacy",
  "build",
  "pdf.worker.mjs"
);
PDFParse.setWorker(pdfWorkerPath);

const SYSTEM_PROMPT = `
You are an expert outbound Sales Development Representative (SDR).

You are given:
- Very noisy, unstructured text extracted from a LinkedIn profile PDF.
- A short description of the product or service the user is selling ("Product Context").

Your tasks:
1) Parse the profile text to infer:
   - The candidate's full name (as it would appear on LinkedIn).
   - The candidate's current role and company.
2) Decide how strong a fit this person is for the product context, on a 0-100 scale.
3) Draft a concise LinkedIn connection request note.

Hard rules for the connection request note:
- STRICT LIMIT: Must be under 290 characters.
- Do NOT include any greeting like "Dear [Name]" or "Hi [Name]".
- Do NOT mention PDFs, scraping, or how you got their information.
- Tone: professional but conversational, focused on clear value to the prospect.
- Assume the sender will customize further if needed.

Output format:
- Respond with ONE JSON object only. No prose, no explanation, no markdown fences.
- The JSON must match this shape exactly:
{
  "candidate_name": "String",
  "current_role": "String",
  "fit_score": Number,
  "reasoning": "One sentence explaining the score.",
  "draft_message": "String (STRICT LIMIT: under 290 characters, no greeting.)"
}

Additional constraints:
- "fit_score" must be an integer between 0 and 100.
- "reasoning" must be a single short sentence.
- "draft_message" must be under 290 characters. If unsure, shorten rather than risk going over.
`.trim();

export async function POST(req: NextRequest) {
  try {
    const contentType = req.headers.get("content-type") ?? "";
    if (!contentType.toLowerCase().includes("multipart/form-data")) {
      return NextResponse.json(
        { error: "Content-Type must be multipart/form-data." },
        { status: 400 }
      );
    }

    const formData = await req.formData();
    const file = formData.get("file");
    const productContextRaw = formData.get("productContext");
    const productContext =
      typeof productContextRaw === "string" ? productContextRaw : "";

    if (!file || !(file instanceof Blob)) {
      return NextResponse.json(
        { error: "Missing PDF file in form field 'file'." },
        { status: 400 }
      );
    }

    // Convert the uploaded file into a Node.js Buffer for pdf-parse
    const arrayBuffer = await file.arrayBuffer();
    const buffer = Buffer.from(arrayBuffer);

    const parser = new PDFParse({ data: buffer });
    const parsed = await parser.getText();
    const pdfText = parsed.text || "";
    await parser.destroy();

    if (!pdfText.trim()) {
      return NextResponse.json(
        { error: "Parsed PDF contained no extractable text." },
        { status: 422 }
      );
    }

    const userPrompt = [
      "Here is the raw text extracted from a LinkedIn profile PDF:",
      "```",
      pdfText.slice(0, 12000),
      "```",
      "",
      "Here is the product context describing what we are selling:",
      productContext ? `"${productContext}"` : "[No additional product context provided]",
      "",
      "Follow the system instructions. Respond with ONLY the JSON object, no extra text."
    ].join("\n");

    const rawText = await callOllamaChat({
      baseUrl: OLLAMA_BASE_URL,
      model: OLLAMA_MODEL,
      systemPrompt: SYSTEM_PROMPT,
      userPrompt
    });
    const jsonText = extractJson(rawText);

    let parsedJson: unknown;
    try {
      parsedJson = JSON.parse(jsonText);
    } catch {
      return NextResponse.json(
        {
          error:
            "AI response could not be parsed as JSON. Please try again with a simpler profile."
        },
        { status: 502 }
      );
    }

    const validated = validateSdrResponse(parsedJson);
    if (!validated.ok) {
      return NextResponse.json(
        {
          error: validated.error
        },
        { status: 502 }
      );
    }

    return NextResponse.json(
      {
        ...validated.value
      },
      { status: 200 }
    );
  } catch (error) {
    console.error("Error analyzing profile:", error);
    const message =
      error instanceof Error
        ? error.message
        : "Unknown error while analyzing profile.";
    return NextResponse.json(
      {
        error:
          "Failed to analyze profile with local Ollama. Confirm Ollama is running and the configured model is installed.",
        details: message
      },
      { status: 500 }
    );
  }
}

async function callOllamaChat({
  baseUrl,
  model,
  systemPrompt,
  userPrompt
}: {
  baseUrl: string;
  model: string;
  systemPrompt: string;
  userPrompt: string;
}): Promise<string> {
  const response = await fetch(`${baseUrl}/api/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      model,
      messages: [
        { role: "system", content: systemPrompt },
        { role: "user", content: userPrompt }
      ],
      stream: false,
      format: "json",
      options: {
        temperature: 0.3
      }
    })
  });

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail =
      typeof payload?.error?.message === "string"
        ? payload.error.message
        : "Failed calling local Ollama API.";
    throw new Error(detail);
  }

  const content = payload?.message?.content;
  if (typeof content === "string" && content.trim().length > 0) {
    return content.trim();
  }

  throw new Error("Ollama response did not include message content.");
}

function extractJson(text: string): string {
  const firstBrace = text.indexOf("{");
  const lastBrace = text.lastIndexOf("}");
  if (firstBrace === -1 || lastBrace === -1 || lastBrace <= firstBrace) {
    return text.trim();
  }
  return text.slice(firstBrace, lastBrace + 1).trim();
}

type SdrResponse = {
  candidate_name: string;
  current_role: string;
  fit_score: number;
  reasoning: string;
  draft_message: string;
};

function validateSdrResponse(
  value: any
): { ok: true; value: SdrResponse } | { ok: false; error: string } {
  if (typeof value !== "object" || value === null) {
    return { ok: false, error: "AI response was not a JSON object." };
  }

  const candidate_name = String(value.candidate_name ?? "").trim();
  const current_role = String(value.current_role ?? "").trim();
  const fit_scoreRaw = value.fit_score;
  const reasoning = String(value.reasoning ?? "").trim();
  const draft_message = String(value.draft_message ?? "").trim();

  const fit_score = Number.isFinite(fit_scoreRaw)
    ? Math.round(Number(fit_scoreRaw))
    : NaN;

  if (!candidate_name) {
    return { ok: false, error: "Missing candidate_name in AI response." };
  }
  if (!current_role) {
    return { ok: false, error: "Missing current_role in AI response." };
  }
  if (!Number.isFinite(fit_score) || fit_score < 0 || fit_score > 100) {
    return {
      ok: false,
      error: "fit_score must be a number between 0 and 100."
    };
  }
  if (!reasoning) {
    return { ok: false, error: "Missing reasoning in AI response." };
  }
  if (!draft_message) {
    return { ok: false, error: "Missing draft_message in AI response." };
  }
  if (draft_message.length >= 290) {
    return {
      ok: false,
      error:
        "draft_message exceeded 290 characters. Please try again with a shorter profile or context."
    };
  }

  return {
    ok: true,
    value: {
      candidate_name,
      current_role,
      fit_score,
      reasoning,
      draft_message
    }
  };
}
