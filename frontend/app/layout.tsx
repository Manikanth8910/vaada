import type { Metadata } from "next";
import "./globals.css";
import { VaadaProvider } from "@/components/VaadaProvider";
import { AppShell } from "@/components/AppShell";

export const metadata: Metadata = {
  title: "Vaada — Promise Intelligence for Small Shops",
  description: "The business that never forgets. Powered by Hindsight memory & Groq.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <VaadaProvider>
          <AppShell>{children}</AppShell>
        </VaadaProvider>
      </body>
    </html>
  );
}
