"use client";

import { useEffect } from "react";
import Link from "next/link";
import { CloudOff, RotateCw } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { AvisoPagina, BOTAO_PRIMARIO, BOTAO_SECUNDARIO } from "@/components/aviso-pagina";

export default function Erro({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="flex min-h-screen flex-col bg-papel">
      <Navbar />
      <AvisoPagina
        Icone={CloudOff}
        sobretitulo="Erro ao carregar"
        titulo="Esta página não carregou"
        texto="Pode ser uma falha passageira na nossa base ou nas fontes oficiais. Tente de novo em alguns segundos; se continuar, volte mais tarde."
        acoes={
          <>
            <button type="button" onClick={reset} className={BOTAO_PRIMARIO}>
              <RotateCw aria-hidden className="size-4" />
              Tentar de novo
            </button>
            <Link href="/" className={BOTAO_SECUNDARIO}>Ir para o início</Link>
          </>
        }
        rodape={
          error.digest ? (
            <p className="mt-6 text-[13px] text-tinta-2">
              Código do erro, se for nos avisar: <span className="num text-tinta">{error.digest}</span>
            </p>
          ) : null
        }
      />
      <Footer />
    </div>
  );
}
