"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { fetchDestaques } from "@/lib/api";
import { Numero } from "@/components/ui/numero";

interface Destaques {
  top_gastador: { id: number; nome: string; partido: string; estado: string; total_gastos: number } | null;
  mais_faltoso: { id: number; nome: string; partido: string; estado: string; faltas: number; total_sessoes: number } | null;
  votacao_recente: { descricao: string; data: string; resultado: string } | null;
}

const reais = (v: number) => `R$ ${v.toLocaleString("pt-BR", { maximumFractionDigits: 0 })}`;
const dataBr = (iso: string) => iso.split("-").reverse().join("/");

function Cartao({ rotulo, children }: { rotulo: string; children: React.ReactNode }) {
  return (
    <article className="flex flex-col gap-1.5 rounded-xl border border-filete bg-folha p-4">
      <h3 className="font-sans text-[13px] font-semibold text-tinta-2 [font-stretch:100%]">{rotulo}</h3>
      {children}
    </article>
  );
}

function LinkFicha({ id }: { id: number }) {
  return (
    <Link
      href={`/politico/${id}`}
      className="mt-auto inline-flex min-h-11 w-fit items-center text-sm font-semibold text-azul-doc underline underline-offset-4"
    >
      Abrir a ficha
    </Link>
  );
}

// "Nos dados" (prancha "1 · Início"): números em mono, sem cor de julgamento, cada um com caminho para a ficha
export function Destaques() {
  const [data, setData] = useState<Destaques | null>(null);
  const [carregando, setCarregando] = useState(true);

  useEffect(() => {
    fetchDestaques()
      .then(setData)
      .catch(() => {})
      .finally(() => setCarregando(false));
  }, []);

  if (!carregando && !data) return null;

  return (
    <section aria-labelledby="destaques-titulo" className="mx-auto max-w-5xl px-4 pb-14 pt-10">
      <h2 id="destaques-titulo" className="text-2xl font-extrabold tracking-tight text-tinta">
        Nos dados
      </h2>
      <p className="mt-1 text-base text-tinta-2">Números que chamam atenção, para abrir e conferir.</p>

      <div className="mt-3 grid gap-3 md:grid-cols-3">
        {carregando || !data ? (
          [0, 1, 2].map((i) => <div key={i} className="skeleton h-40 rounded-xl" />)
        ) : (
          <>
            {data.top_gastador && (
              <Cartao rotulo="Maior gasto da cota desde 2023">
                <span className="num text-[28px] font-semibold leading-tight tracking-tight text-tinta">
                  <Numero>{reais(data.top_gastador.total_gastos)}</Numero>
                </span>
                <span className="text-sm text-tinta">
                  {data.top_gastador.nome} · {data.top_gastador.partido}-{data.top_gastador.estado}
                </span>
                <LinkFicha id={data.top_gastador.id} />
              </Cartao>
            )}
            {data.mais_faltoso && (
              <Cartao rotulo="Mais faltas no plenário">
                <span className="num text-[28px] font-semibold leading-tight tracking-tight text-tinta">
                  {data.mais_faltoso.faltas.toLocaleString("pt-BR")} faltas
                </span>
                <span className="text-sm text-tinta">
                  {data.mais_faltoso.nome} · {data.mais_faltoso.partido}-{data.mais_faltoso.estado}
                  {data.mais_faltoso.total_sessoes > 0 && (
                    <span className="text-tinta-2">
                      {" "}· em {data.mais_faltoso.total_sessoes.toLocaleString("pt-BR")} sessões
                    </span>
                  )}
                </span>
                <LinkFicha id={data.mais_faltoso.id} />
              </Cartao>
            )}
            {data.votacao_recente && (
              <Cartao rotulo="Votação mais recente">
                <span className="text-base font-semibold leading-snug text-tinta">
                  {data.votacao_recente.descricao}
                </span>
                <span className="num text-sm text-tinta-2">
                  {dataBr(data.votacao_recente.data)}
                  {data.votacao_recente.resultado && ` · ${data.votacao_recente.resultado}`}
                </span>
              </Cartao>
            )}
          </>
        )}
      </div>
    </section>
  );
}
