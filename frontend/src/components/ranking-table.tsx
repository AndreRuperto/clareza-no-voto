"use client";

import { useState, useMemo } from "react";
import Link from "next/link";
import { ChevronUp, ChevronDown, ChevronLeft, ChevronRight, ChevronsUpDown } from "lucide-react";

export interface RankingItem {
  id: number;
  nome: string;
  partido: string;
  estado: string;
  foto_url?: string;
  [key: string]: unknown;
}

type SortKey = "nome" | "value";
type SortDir = "asc" | "desc";

const PER_PAGE = 20;

interface RankingTableProps {
  data: RankingItem[];
  valueKey: string;
  valueLabel: string;
  formatValue?: (val: unknown) => string;
  /** Escala da barra. Sem valor, usa o maior da lista (ex.: gastos); presença usa 100. */
  maxValue?: number;
  /** Texto pequeno abaixo do valor, ex.: "121 de 123 sessões"; "\n" quebra a linha. */
  formatDetail?: (item: RankingItem) => string | null;
  /** De onde vêm os dados, mostrado abaixo da tabela. */
  fonte?: string;
}

const CARGO: Record<string, string> = {
  deputado: "Deputado federal",
  senador: "Senador",
  deputado_estadual: "Deputado estadual",
  deputado_distrital: "Deputado distrital",
  vereador: "Vereador",
  prefeito: "Prefeito",
  governador: "Governador",
  // Inclui licenciados (com suplente no lugar) e quem já encerrou o mandato
  "ex-senador": "Senador fora do exercício",
  "ex-deputado": "Ex-deputado federal",
};

const valorFormatado = (v: number) => v.toLocaleString("pt-BR", { maximumFractionDigits: 1 });

function mediana(valores: number[]): number | null {
  if (valores.length === 0) return null;
  const v = [...valores].sort((a, b) => a - b);
  const m = Math.floor(v.length / 2);
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}

function SortIcon({ active, dir }: { active: boolean; dir: SortDir }) {
  if (!active) return <ChevronsUpDown aria-hidden className="size-3.5 opacity-50" />;
  return dir === "asc"
    ? <ChevronUp aria-hidden className="size-3.5" />
    : <ChevronDown aria-hidden className="size-3.5" />;
}

function Foto({ item }: { item: RankingItem }) {
  // Foto oficial em quadrado de 8 px de raio: ficha, não rede social (prancha "Lista")
  if (item.foto_url) {
    return (
      // eslint-disable-next-line @next/next/no-img-element -- fotos oficiais de domínios externos variados
      <img
        src={item.foto_url}
        alt=""
        loading="lazy"
        className="size-10 shrink-0 rounded-lg bg-grafite-claro object-cover object-top"
      />
    );
  }
  const iniciais = item.nome.split(" ").map((p) => p[0]).slice(0, 2).join("");
  return (
    <div aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-grafite-claro text-[13px] font-bold text-tinta">
      {iniciais}
    </div>
  );
}

function Barra({ fracao, medianaFracao, rotulo }: { fracao: number; medianaFracao: number | null; rotulo: string }) {
  const pct = Math.max(0, Math.min(1, fracao)) * 100;
  return (
    <div role="img" aria-label={rotulo} className="relative h-2 w-full rounded-sm bg-grafite-claro">
      <div className="h-full rounded-sm bg-tinta" style={{ width: `${pct}%` }} />
      {medianaFracao !== null && (
        <span
          aria-hidden
          className="absolute -top-[3px] h-3.5 w-0.5 -translate-x-1/2 bg-tijolo"
          style={{ left: `${Math.max(0, Math.min(1, medianaFracao)) * 100}%` }}
        />
      )}
    </div>
  );
}

export function RankingTable({
  data,
  valueKey,
  valueLabel,
  formatValue = (v) => String(v),
  maxValue,
  formatDetail,
  fonte,
}: RankingTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("value");
  const [sortDir, setSortDir] = useState<SortDir>("desc");
  const [page, setPage] = useState(1);

  function toggleSort(key: SortKey) {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir(key === "nome" ? "asc" : "desc");
    }
    setPage(1);
  }

  const sorted = useMemo(() => {
    const arr = [...data];
    arr.sort((a, b) => {
      const cmp = sortKey === "nome"
        ? a.nome.localeCompare(b.nome, "pt-BR")
        : (Number(a[valueKey]) || 0) - (Number(b[valueKey]) || 0);
      return sortDir === "asc" ? cmp : -cmp;
    });
    return arr;
  }, [data, sortKey, sortDir, valueKey]);

  // Escala e mediana usam a lista inteira (todas as páginas), para a barra significar o mesmo em qualquer página
  const { escala, med } = useMemo(() => {
    const valores = data.map((d) => Number(d[valueKey]) || 0);
    return { escala: maxValue ?? Math.max(0, ...valores), med: mediana(valores) };
  }, [data, valueKey, maxValue]);
  const medianaFracao = escala && med !== null ? med / escala : null;

  const totalPages = Math.ceil(sorted.length / PER_PAGE);
  const paginated = sorted.slice((page - 1) * PER_PAGE, page * PER_PAGE);

  const ariaSort = (k: SortKey) =>
    sortKey === k ? (sortDir === "asc" ? "ascending" : "descending") : "none";
  const botaoOrdenar = "inline-flex min-h-11 items-center gap-1 rounded-md hover:text-tinta";
  const botaoPagina =
    "inline-flex min-h-11 items-center gap-1 rounded-lg border-[1.5px] border-tinta bg-folha px-4 text-sm font-semibold text-tinta disabled:cursor-not-allowed disabled:border-filete disabled:text-grafite";

  if (data.length === 0) {
    return (
      <p className="py-12 text-center text-tinta-2">
        Nenhum parlamentar com esses filtros. Tente outro estado, partido ou cargo.
      </p>
    );
  }

  const primeiro = (page - 1) * PER_PAGE + 1;
  const ultimo = Math.min(page * PER_PAGE, sorted.length);

  return (
    <div>
      <div className="overflow-hidden rounded-xl border border-filete bg-folha">
        <table className="w-full table-fixed text-[15px]">
          <caption className="px-3 pb-1 pt-3.5 text-left text-sm text-tinta-2 sm:px-5">
            <span className="num font-semibold text-tinta">{data.length.toLocaleString("pt-BR")}</span>{" "}
            {data.length === 1 ? "parlamentar" : "parlamentares"}
            {med !== null && (
              <>
                {" "}· mediana <span className="num font-semibold text-tinta">{formatValue(med)}</span>
              </>
            )}
          </caption>
          <thead>
            <tr className="border-b border-filete text-left text-[13px] text-tinta-2">
              <th scope="col" className="w-10 pl-3 pr-1 font-semibold sm:w-14 sm:pl-5">
                <span aria-hidden>#</span>
                <span className="sr-only">Posição</span>
              </th>
              <th scope="col" aria-sort={ariaSort("nome")} className="pr-3 font-semibold">
                <button type="button" onClick={() => toggleSort("nome")} className={botaoOrdenar}>
                  Parlamentar
                  <SortIcon active={sortKey === "nome"} dir={sortDir} />
                </button>
              </th>
              <th scope="col" className="hidden w-[32%] pr-6 font-semibold md:table-cell">
                Comparado à mediana (traço)
              </th>
              <th scope="col" aria-sort={ariaSort("value")} className="w-32 pr-3 text-right font-semibold sm:w-44 sm:pr-5">
                <button type="button" onClick={() => toggleSort("value")} className={`${botaoOrdenar} justify-end`}>
                  {valueLabel}
                  <SortIcon active={sortKey === "value"} dir={sortDir} />
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            {paginated.map((item, i) => {
              const posicao = (page - 1) * PER_PAGE + i + 1;
              const valor = Number(item[valueKey]) || 0;
              const fracao = escala ? valor / escala : 0;
              const textoValor = formatValue(item[valueKey]);
              const detalhe = formatDetail?.(item) ?? null;
              const cargo = typeof item.cargo_atual === "string" ? CARGO[item.cargo_atual] ?? item.cargo_atual : null;
              const rotuloBarra =
                `${textoValor}` +
                (med !== null ? `; mediana da lista ${valorFormatado(med)}` : "") +
                `; ${Math.round(fracao * 100)}% do maior da lista`;
              return (
                <tr key={item.id} className="border-b border-grafite-claro last:border-0 hover:bg-papel">
                  <td className="num py-3 pl-3 pr-1 align-middle text-sm text-tinta-2 sm:pl-5">
                    {String(posicao).padStart(2, "0")}
                  </td>
                  <td className="py-3 pr-3">
                    <div className="flex items-center gap-2.5 sm:gap-3">
                      <Foto item={item} />
                      <div className="min-w-0 flex-1">
                        <Link
                          href={`/politico/${item.id}`}
                          className="block truncate font-semibold text-tinta underline-offset-2 hover:underline"
                        >
                          {item.nome}
                        </Link>
                        <p className="truncate text-[13px] text-tinta-2">
                          {cargo && <>{cargo} · </>}
                          {item.partido}-{item.estado}
                        </p>
                        {/* No celular a barra fica abaixo do nome */}
                        <div className="mt-2 md:hidden">
                          <Barra fracao={fracao} medianaFracao={medianaFracao} rotulo={rotuloBarra} />
                        </div>
                      </div>
                    </div>
                  </td>
                  <td className="hidden py-3 pr-6 align-middle md:table-cell">
                    <Barra fracao={fracao} medianaFracao={medianaFracao} rotulo={rotuloBarra} />
                  </td>
                  <td className="py-3 pr-3 text-right align-middle sm:pr-5">
                    <span className="num block whitespace-nowrap font-semibold text-tinta">{textoValor}</span>
                    {detalhe && (
                      <span className="mt-0.5 block whitespace-pre-line text-xs tabular-nums text-tinta-2">
                        {detalhe}
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <nav aria-label="Páginas do ranking" className="flex items-center justify-between gap-2 pt-4">
          <button
            type="button"
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className={botaoPagina}
          >
            <ChevronLeft aria-hidden className="size-4" />
            Anterior
          </button>
          <span className="num text-[13px] text-tinta-2">
            {primeiro}–{ultimo} de {sorted.length.toLocaleString("pt-BR")}
          </span>
          <button
            type="button"
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className={botaoPagina}
          >
            Próxima
            <ChevronRight aria-hidden className="size-4" />
          </button>
        </nav>
      )}

      {fonte && <p className="mt-4 text-xs text-tinta-2">Fonte: {fonte}</p>}
    </div>
  );
}
