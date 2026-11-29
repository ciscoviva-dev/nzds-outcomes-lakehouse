import type { Metadata } from "next";
import localFont from "next/font/local";
import Link from "next/link";
import "./globals.css";

const roboto = localFont({
  variable: "--font-roboto",
  display: "swap",
  src: [
    { path: "../fonts/roboto-300.woff2", weight: "300", style: "normal" },
    { path: "../fonts/roboto-400.woff2", weight: "400", style: "normal" },
    { path: "../fonts/roboto-500.woff2", weight: "500", style: "normal" },
    { path: "../fonts/roboto-700.woff2", weight: "700", style: "normal" },
  ],
});

const robotoSerif = localFont({
  variable: "--font-roboto-serif",
  display: "swap",
  src: [
    { path: "../fonts/roboto-serif-400.woff2", weight: "400", style: "normal" },
    { path: "../fonts/roboto-serif-500.woff2", weight: "500", style: "normal" },
    { path: "../fonts/roboto-serif-600.woff2", weight: "600", style: "normal" },
  ],
});

export const metadata: Metadata = {
  title: "NZ Disability Strategy — Outcomes Explorer",
  description:
    "Outcomes monitoring for the New Zealand Disability Strategy 2026–2030: how outcomes differ between disabled and non-disabled people, by indicator and outcome area.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en-NZ" className={`${roboto.variable} ${robotoSerif.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:bg-brand focus:text-white focus:px-4 focus:py-2 focus:rounded-full"
        >
          Skip to main content
        </a>

        <header className="border-b border-rule bg-background">
          <div className="max-w-6xl mx-auto w-full px-6 py-5 flex flex-wrap items-center justify-between gap-4">
            <Link href="/" className="flex items-baseline gap-3">
              <span className="text-xl font-serif text-brand">Outcomes Explorer</span>
              <span className="hidden sm:inline text-[11px] text-muted uppercase tracking-[0.18em]">
                NZ Disability Strategy 2026–2030
              </span>
            </Link>
            <nav className="flex items-center gap-6 text-sm">
              <Link href="/" className="hover:text-brand transition-colors">
                Explorer
              </Link>
              <Link href="/analysis" className="hover:text-brand transition-colors">
                Analysis &amp; reports
              </Link>
              <Link href="/method" className="hover:text-brand transition-colors">
                Method &amp; data
              </Link>
            </nav>
          </div>
        </header>

        <div id="main" className="flex-1">
          {children}
        </div>

        <footer className="border-t border-rule mt-24">
          <div className="max-w-6xl mx-auto w-full px-6 py-10 text-sm text-muted flex flex-wrap gap-8 justify-between">
            <p className="max-w-xl text-[13px] leading-relaxed">
              Independent analytical and data-engineering prototype built on published NZ Disability
              Strategy 2026–2030 baseline data and Stats NZ Open Data (CC BY 4.0). Not an official
              publication of Whaikaha – Ministry of Disabled People.
            </p>
            <div className="text-[13px] space-y-1.5">
              <Link className="prose-link block" href="/analysis">
                Analysis, PDFs &amp; Excel validation
              </Link>
              <Link className="prose-link block" href="/method">
                Method &amp; data
              </Link>
              <a
                className="prose-link block"
                href="https://www.whaikaha.govt.nz/about-us/our-work/new-zealand-disability-strategy-2026-2030"
                target="_blank"
                rel="noopener noreferrer"
              >
                New Zealand Disability Strategy
              </a>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
