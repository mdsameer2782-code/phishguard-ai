import type { Metadata } from "next";
import Sidebar from "@/components/Sidebar";
import "./globals.css";

export const metadata: Metadata = {
  title: "PhishGuard AI | Admin Console",
  description: "Explainable phishing detection administration",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell">
          <Sidebar />

          <main className="workspace">
            <header className="topbar">
              <span>Security Operations Center</span>
              <span className="tag neutral">Local Admin</span>
            </header>

            <div className="page-content">{children}</div>
          </main>
        </div>
      </body>
    </html>
  );
}
