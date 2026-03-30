import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import "./tailwind.generated.css";
import { Providers } from "@/components/shared/providers";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: {
    default: "AgentCRM",
    template: "%s | AgentCRM",
  },
  description: "CRM con agentes IA nativos para tu industria. Automatizá ventas, atención al cliente y seguimiento en WhatsApp.",
  keywords: ["CRM", "agentes IA", "WhatsApp", "automatización", "ventas", "Paraguay"],
  authors: [{ name: "AgentCRM" }],
  openGraph: {
    title: "AgentCRM — CRM con IA nativa",
    description: "Automatizá tu negocio con agentes IA especializados para tu industria.",
    type: "website",
  },
  icons: {
    icon: "/favicon.ico",
    shortcut: "/favicon-16x16.png",
    apple: "/apple-touch-icon.png",
  },
};

export const viewport: Viewport = {
  themeColor: "#0F172A",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="es" suppressHydrationWarning>
      <body className={`${inter.className} dark antialiased`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
