import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LinkedIn Outreach Co-Pilot",
  description:
    "A local Ollama-powered LinkedIn outreach assistant that turns exported profiles into concise, high-signal connection requests."
};

export default function RootLayout({
  children
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="bg-zinc-950">
      <body className="min-h-screen bg-gradient-to-b from-zinc-950 via-zinc-950 to-zinc-950 text-zinc-50 antialiased">
        {children}
      </body>
    </html>
  );
}
