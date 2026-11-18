"use client";

// Último recurso: aparece quando até o layout principal falha. Por isso não usa cabeçalho,
// rodapé nem as fontes do site, só os tokens de cor.
import { SCRIPT_TEMA } from "@/components/theme-toggle";
import "./globals.css";

export default function ErroGeral({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="pt-BR" suppressHydrationWarning>
      <head>
        <title>Erro — Clareza no Voto</title>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_TEMA }} />
      </head>
      <body className="bg-papel font-sans text-tinta antialiased" suppressHydrationWarning>
        <main className="mx-auto max-w-xl px-4 py-16">
          <p className="text-sm font-semibold uppercase tracking-wide text-tinta-2">Clareza no Voto</p>
          <h1 className="mt-2 text-[32px] font-extrabold leading-tight tracking-tight">O site não carregou</h1>
          <p className="mt-3 text-base text-tinta-2">
            Tivemos uma falha do nosso lado. Tente de novo em alguns segundos; se continuar, volte mais tarde.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={reset}
              className="inline-flex min-h-11 items-center rounded-lg bg-tinta px-5 text-sm font-semibold text-folha"
            >
              Tentar de novo
            </button>
            {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- o roteador pode estar quebrado aqui */}
            <a
              href="/"
              className="inline-flex min-h-11 items-center rounded-lg border-[1.5px] border-tinta bg-folha px-5 text-sm font-semibold text-tinta"
            >
              Ir para o início
            </a>
          </div>
          {error.digest && (
            <p className="mt-6 text-[13px] text-tinta-2">
              Código do erro: <span className="num text-tinta">{error.digest}</span>
            </p>
          )}
        </main>
      </body>
    </html>
  );
}
