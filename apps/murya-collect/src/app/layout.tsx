import type { Metadata, Viewport } from "next";
import { HeaderBar } from "@/components/HeaderBar";
import { NavBar } from "@/components/NavBar";
import "./globals.css";

export const metadata: Metadata = {
  title: "MuryaHausa Collect — Hausa & Engausa Voice Crowdsourcing",
  description:
    "Low-bandwidth Hausa & Engausa speech recording and peer validation PWA by Enovate Lab",
  manifest: "/manifest.json",
  appleWebApp: {
    capable: true,
    statusBarStyle: "black-translucent",
    title: "MuryaHausa",
  },
  icons: {
    icon: [
      { url: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { url: "/icon-512.png", sizes: "512x512", type: "image/png" },
    ],
    apple: [{ url: "/icon-192.png", sizes: "192x192", type: "image/png" }],
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#0b1128",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ha">
      <body className="cosmo-canvas min-h-[100dvh] text-slate-100 antialiased">
        <div className="mx-auto flex min-h-[100dvh] max-w-lg flex-col px-4 pb-[calc(6rem+env(safe-area-inset-bottom))] pt-[max(1rem,env(safe-area-inset-top))]">
          <HeaderBar />
          <main className="flex-1">{children}</main>
          <footer className="mt-8 border-t border-slate-800/80 pt-3 text-center text-[11px] text-slate-400">
            Enovate Lab • Made with Google Antigravity
          </footer>
        </div>
        <NavBar />
      </body>
    </html>
  );
}
