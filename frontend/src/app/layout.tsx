import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { AuthProvider } from "@/components/auth-provider";
import { SCRIPT_TEMA } from "@/components/theme-toggle";
import "./globals.css";

const inter = Inter({
  variable: "--font-sans",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Clareza no Voto — Transparência Política",
  description:
    "Acompanhe votações, gastos, presença e promessas dos políticos brasileiros.",
  icons: {
    icon: "/logo-icon.jpeg",
    apple: "/logo-icon.jpeg",
  },
  openGraph: {
    title: "Clareza no Voto — Transparência Política",
    description:
      "Saiba o que seu político faz de verdade. Votações, gastos, presença e ética — tudo num só lugar.",
    images: [{ url: "/logo_improved.png", width: 1024, height: 1024 }],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_TEMA }} />
      </head>
      <body className={`${inter.variable} font-sans antialiased`} suppressHydrationWarning>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
