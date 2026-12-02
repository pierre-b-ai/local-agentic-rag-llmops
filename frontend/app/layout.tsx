// FR : Structure HTML partagée et métadonnées locales.
// EN : Shared HTML structure and local metadata.
import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "Local Agentic RAG",
  description: "Local document intelligence",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
