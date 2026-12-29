"use client";

import { useEffect, useState } from "react";
import { fetchUniversoRankings, type UniversoRankings } from "@/lib/api";
import { valorDoItem, type RankingItem } from "@/components/ranking-table";

/** Por que alguém em exercício não aparece em cada ranking. */
const MOTIVOS: Record<string, string> = {
  gastos: "sem despesa da cota registrada na nossa base",
  presenca: "sem sessão registrada na nossa base",
  fidelidade: "com menos de 10 votos que dê para comparar com a orientação do partido",
  emendas: "sem valor de emenda Pix registrado, o que pode ser porque não indicou nenhuma",
  processos: "sem processo com identidade confirmada pela fonte",
  financiamento: "sem receita de campanha na nossa base",
};

const numero = new Intl.NumberFormat("pt-BR");

/** Quantos em exercício não têm dado no ranking. `consulta` é "<ranking>|<filtros da API>". */
export function ForaDoRanking({ consulta, lista, valueKey }: {
  consulta: string;
  lista: RankingItem[] | "erro" | undefined;
  valueKey: string;
}) {
  const [tipo, filtros] = consulta.split("|");
  const [universos, setUniversos] = useState<Record<string, UniversoRankings | "erro">>({});
  const universo = universos[filtros];

  useEffect(() => {
    if (universo) return;
    const p = new URLSearchParams(filtros);
    p.delete("limit");
    let ativo = true;
    fetchUniversoRankings(p.toString())
      .then((r) => ativo && setUniversos((u) => ({ ...u, [filtros]: r })))
      .catch(() => ativo && setUniversos((u) => ({ ...u, [filtros]: "erro" })));
    return () => { ativo = false; };
  }, [filtros, universo]);

  if (!Array.isArray(lista) || !universo) return null;
  if (universo === "erro")
    return <p className="mt-5 text-sm text-tinta-2">Não foi possível contar quantos parlamentares ficaram sem dado neste ranking.</p>;

  // O Senado não publica orientação de partido: senador não é "sem dado" em fidelidade
  const cargos = tipo === "fidelidade" ? (["deputado"] as const) : (["deputado", "senador"] as const);
  const total = cargos.reduce((s, c) => s + universo[c], 0);
  const comDado = lista.filter((i) => cargos.some((c) => c === i.cargo_atual) && valorDoItem(i, valueKey) !== null).length;
  const fora = Math.max(0, total - comDado);
  if (fora === 0) return null;

  return (
    <p className="mt-5 max-w-prose text-sm leading-relaxed text-tinta-2">
      <strong className="num font-semibold text-tinta">{numero.format(fora)}</strong> de {numero.format(total)}{" "}
      {tipo === "fidelidade" ? "deputados" : "parlamentares"} em exercício {fora === 1 ? "ficou" : "ficaram"} fora da mediana:{" "}
      {MOTIVOS[tipo]}. Sem dado não conta como zero.
    </p>
  );
}
