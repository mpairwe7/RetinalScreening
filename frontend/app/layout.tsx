import type { Metadata, Viewport } from "next";
import { GeistMono } from "geist/font/mono";
import { GeistSans } from "geist/font/sans";
import { Footer } from "@/components/layout/footer";
import { Header } from "@/components/layout/header";
import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  metadataBase: new URL("https://retinal-screening.local"),
  title: {
    default: "Retinal Screening — AI Fundus Analysis",
    template: "%s · Retinal Screening",
  },
  description:
    "Multi-label retinal disease screening across 45 conditions, powered by a SceneGraphTransformer model.",
  applicationName: "Retinal Screening",
  authors: [{ name: "Retinal Screening Team" }],
  openGraph: {
    type: "website",
    title: "Retinal Screening",
    description: "AI-assisted fundus image analysis for clinical screening.",
    siteName: "Retinal Screening",
  },
  robots: { index: false, follow: false },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#ffffff" },
    { media: "(prefers-color-scheme: dark)", color: "#0b1220" },
  ],
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${GeistSans.variable} ${GeistMono.variable}`}
    >
      <body className="min-h-dvh bg-background font-sans antialiased">
        <Providers>
          <div className="relative flex min-h-dvh flex-col">
            <Header />
            <main className="flex-1">{children}</main>
            <Footer />
          </div>
        </Providers>
      </body>
    </html>
  );
}
