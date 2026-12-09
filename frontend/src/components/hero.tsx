"use client";

import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { fetchResumoDados } from "@/lib/api";
import { ESTADOS } from "@/lib/estados";

const FONTES = "Câmara, Senado, Portal da Transparência, TSE, DataJud e TransfereGov";

// Topo da home (prancha "1 · Início"): a frase-assinatura com marca-texto e a busca como único botão primário
export function Hero() {
  const [query, setQuery] = useState("");
  const [resumo, setResumo] = useState<{ deputados: number; senadores: number } | null>(null);
  const router = useRouter();

  useEffect(() => {
    fetchResumoDados().then(setResumo).catch(() => setResumo(null));
  }, []);

  function buscar(e: React.FormEvent) {
    e.preventDefault();
    if (query.trim().length >= 2) router.push(`/busca?q=${encodeURIComponent(query.trim())}`);
  }

  const quem = resumo
    ? `${resumo.deputados.toLocaleString("pt-BR")} deputados federais e ${resumo.senadores.toLocaleString("pt-BR")} senadores`
    : "deputados federais e senadores";

  return (
    <section className="border-b border-filete bg-papel">
      <div className="mx-auto max-w-5xl px-4 pb-10 pt-10 sm:pb-14 sm:pt-16">
        <h1 className="max-w-3xl text-[38px] font-extrabold leading-[1.02] tracking-tight text-tinta sm:text-6xl">
          Confira o que fizeram com o{" "}
          <span className="bg-[linear-gradient(transparent_55%,var(--marca-texto)_55%,var(--marca-texto)_92%,transparent_92%)] [box-decoration-break:clone]">
            seu voto.
          </span>
        </h1>
        <p className="mt-4 max-w-2xl text-base leading-relaxed text-tinta-2 sm:text-lg">
          Gastos, presença, votos, emendas e processos de {quem}, direto das fontes oficiais.
        </p>

        <form onSubmit={buscar} role="search" className="mt-7 max-w-xl">
          <label htmlFor="busca-hero" className="text-sm font-semibold text-tinta">
            Buscar parlamentar
          </label>
          <div className="mt-1.5 flex gap-2">
            {/* O foco aparece na caixa inteira (contorno tinta + halo marca-texto), já que o campo não tem borda própria */}
            <div className="flex min-h-12 min-w-0 flex-1 items-center gap-2 rounded-lg border-[1.5px] border-tinta bg-folha px-3 focus-within:shadow-[0_0_0_2px_var(--folha),0_0_0_4px_var(--tinta),0_0_0_8px_var(--marca-texto)]">
              <Search aria-hidden className="size-5 shrink-0 text-tinta-2" strokeWidth={1.75} />
              <input
                id="busca-hero"
                type="search"
                placeholder="Nome ou estado"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                className="min-w-0 flex-1 bg-transparent text-base text-tinta outline-none focus-visible:shadow-none placeholder:text-tinta-2"
              />
            </div>
            <button
              type="submit"
              className="min-h-12 rounded-lg bg-tinta px-5 text-[15px] font-semibold text-folha hover:bg-tinta/90"
            >
              Buscar
            </button>
          </div>
        </form>

        {/* Atalho para quem não lembra nomes: quem representa o seu estado */}
        <nav aria-labelledby="titulo-estados" className="mt-6 max-w-3xl">
          <h2 id="titulo-estados" className="text-sm font-semibold text-tinta">
            Ou escolha seu estado
          </h2>
          <ul className="mt-2 flex flex-wrap gap-1.5">
            {ESTADOS.map((e) => (
              <li key={e.uf}>
                <Link
                  href={`/busca?estado=${e.uf}&de_estado=1`}
                  title={e.nome}
                  aria-label={e.nome}
                  className="num inline-flex min-h-10 w-[72px] items-center justify-center gap-1.5 rounded-md border border-filete bg-folha px-2 text-sm font-semibold text-tinta hover:border-tinta hover:bg-marca-texto-claro"
                >
                  <Image
                    src={`/flags/${e.uf.toLowerCase()}.svg`}
                    alt=""
                    width={20}
                    height={14}
                    className="h-3.5 w-5 shrink-0 object-contain"
                  />
                  {e.uf}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <p className="mt-4 text-xs text-tinta-2">Fontes: {FONTES}.</p>
      </div>
    </section>
  );
}
