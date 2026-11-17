import type { Metadata } from "next";
import { Archivo, IBM_Plex_Mono, Public_Sans } from "next/font/google";
import { AuthProvider } from "@/components/auth-provider";
import { SCRIPT_TEMA } from "@/components/theme-toggle";
import "./globals.css";

// Tipografia da prancha: Archivo semicondensada nos títulos,
// Public Sans no texto e IBM Plex Mono nos números.
const archivo = Archivo({
  variable: "--font-archivo",
  subsets: ["latin"],
  axes: ["wdth"],
});
const publicSans = Public_Sans({
  variable: "--font-public-sans",
  subsets: ["latin"],
});
const plexMono = IBM_Plex_Mono({
  variable: "--font-plex-mono",
  subsets: ["latin"],
  weight: ["500", "600"],
});

const DESCRICAO =
  "Gastos, presença, votos, emendas e processos de deputados federais e senadores, direto das fontes oficiais.";

export const metadata: Metadata = {
  // Base das URLs absolutas (imagem de compartilhamento); sem ela o Next usaria localhost em produção
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://clareza-no-voto.up.railway.app"),
  title: "Clareza no Voto — confira o que fizeram com o seu voto",
  description: DESCRICAO,
  openGraph: {
    title: "Clareza no Voto — confira o que fizeram com o seu voto",
    description: DESCRICAO,
    locale: "pt_BR",
    type: "website",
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
      <body className={`${archivo.variable} ${publicSans.variable} ${plexMono.variable} font-sans antialiased`} suppressHydrationWarning>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
