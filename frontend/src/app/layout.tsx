import type { Metadata } from "next";
import { Plus_Jakarta_Sans, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { AnalyticsProvider } from "@/components/layout/AnalyticsContext";
import { AppShell } from "@/components/layout/AppShell";

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "RoadSafe Analytics — UK STATS19 Road Safety Intelligence",
  description:
    "Data-driven Road Accident Analysis and Risk Intelligence Platform for UK DfT STATS19 (2021-2025)",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${plusJakarta.variable} ${jetbrainsMono.variable}`}>
      <body className="font-sans antialiased">
        <AnalyticsProvider>
          <AppShell>{children}</AppShell>
        </AnalyticsProvider>
      </body>
    </html>
  );
}
