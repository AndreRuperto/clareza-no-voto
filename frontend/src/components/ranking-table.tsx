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
  /** Rótulo da coluna da barra, ex.: "Comparado ao maior gasto da lista". */
  barLabel?: string;
  /** Texto pequeno abaixo do valor, ex.: "121 de 123 sessões"; "
" quebra a linha. */
  formatDetail?: (item: RankingItem) => string | null;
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

function SortIcon({ active, dir }: { active: boolean; dir: SortDir }) {
  if (!active) return <ChevronsUpDown aria-hidden className="w-3.5 h-3.5 opacity-50" />;
  return dir === "asc"
    ? <ChevronUp aria-hidden className="w-3.5 h-3.5" />
    : <ChevronDown aria-hidden className="w-3.5 h-3.5" />;
}

function Avatar({ item }: { item: RankingItem }) {
  if (item.foto_url) {
    return (
      // eslint-disable-next-line @next/next/no-img-element -- fotos oficiais de domínios externos variados
      <img
        src={item.foto_url}
        alt=""
        loading="lazy"
        className="w-10 h-10 rounded-full object-cover object-top shrink-0 bg-muted"
      />
    );
  }
  return (
    <div aria-hidden className="w-10 h-10 rounded-full bg-muted flex items-center justify-center text-muted-foreground font-semibold text-sm shrink-0">
      {item.nome.charAt(0)}
    </div>
  );
}

function Barra({ fracao, rotulo }: { fracao: number; rotulo: string }) {
  const pct = Math.max(0, Math.min(1, fracao)) * 100;
  return (
    <div
      role="img"
      aria-label={rotulo}
      className="h-2 w-full rounded-full bg-foreground/10 overflow-hidden"
    >
      <div className="h-full rounded-full bg-civic-blue" style={{ width: `${pct}%` }} />
    </div>
  );
}

export function RankingTable({
  data,
  valueKey,
  valueLabel,
  formatValue = (v) => String(v),
  maxValue,
  barLabel = "Comparado ao maior da lista",
  formatDetail,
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

  // A escala é a lista inteira (todas as páginas), para a barra significar o mesmo em qualquer página
  const escala = useMemo(
    () => maxValue ?? Math.max(0, ...data.map((d) => Number(d[valueKey]) || 0)),
    [data, valueKey, maxValue],
  );

  const totalPages = Math.ceil(sorted.length / PER_PAGE);
  const paginated = sorted.slice((page - 1) * PER_PAGE, page * PER_PAGE);

  const ariaSort = (k: SortKey) =>
    sortKey === k ? (sortDir === "asc" ? "ascending" : "descending") : "none";
  const botaoOrdenar =
    "inline-flex min-h-11 items-center gap-1 rounded-md hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-civic-blue";

  if (data.length === 0) {
    return (
      <p className="py-12 text-center text-muted-foreground">
        Nenhum político com esses filtros. Tente outro estado, partido ou cargo.
      </p>
    );
  }

  return (
    <div>
      <div className="rounded-xl border border-border bg-card">
        <table className="w-full table-fixed text-sm">
          <thead>
            <tr className="border-b border-border text-left text-muted-foreground">
              <th scope="col" className="w-10 pl-3 pr-2 font-medium sm:w-14 sm:pl-5">
                <span className="sr-only">Posição</span>
              </th>
              <th scope="col" aria-sort={ariaSort("nome")} className="pr-3 font-medium">
                <button type="button" onClick={() => toggleSort("nome")} className={botaoOrdenar}>
                  Nome
                  <SortIcon active={sortKey === "nome"} dir={sortDir} />
                </button>
              </th>
              <th scope="col" className="hidden w-[34%] pr-6 font-medium md:table-cell">
                {barLabel}
              </th>
              <th scope="col" aria-sort={ariaSort("value")} className="w-32 pr-3 text-right font-medium sm:w-44 sm:pr-5">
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
              const rotuloBarra = `${textoValor}, ${Math.round(fracao * 100)}% do maior da lista`;
              return (
                <tr key={item.id} className="border-b border-border/60 last:border-0 hover:bg-muted/40">
                  <td className="py-3 pl-3 pr-2 align-middle text-right tabular-nums text-muted-foreground sm:pl-5">
                    {posicao}
                  </td>
                  <td className="py-3 pr-3">
                    <div className="flex items-center gap-2.5 sm:gap-3">
                      <Avatar item={item} />
                      <div className="min-w-0 flex-1">
                        <Link
                          href={`/politico/${item.id}`}
                          className="block truncate font-medium text-foreground hover:underline underline-offset-2"
                        >
                          {item.nome}
                        </Link>
                        <p className="truncate text-xs text-muted-foreground">
                          {cargo && <>{cargo}, </>}
                          {item.partido}-{item.estado}
                        </p>
                        {/* No celular a barra fica abaixo do nome */}
                        <div className="mt-2 md:hidden">
                          <Barra fracao={fracao} rotulo={rotuloBarra} />
                        </div>
                      </div>
                    </div>
                  </td>
                  <td className="hidden py-3 pr-6 align-middle md:table-cell">
                    <Barra fracao={fracao} rotulo={rotuloBarra} />
                  </td>
                  <td className="py-3 pr-3 text-right align-middle sm:pr-5">
                    <span className="block whitespace-nowrap font-semibold tabular-nums text-foreground">
                      {textoValor}
                    </span>
                    {detalhe && (
                      <span className="mt-0.5 block whitespace-pre-line text-xs tabular-nums text-muted-foreground">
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
        <nav aria-label="Páginas do ranking" className="flex items-center justify-center gap-2 pt-4">
          <button
            type="button"
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="inline-flex min-h-11 items-center gap-1 rounded-lg border border-border px-4 text-sm font-medium hover:bg-muted disabled:cursor-not-allowed disabled:opacity-40"
          >
            <ChevronLeft aria-hidden className="w-4 h-4" />
            Anterior
          </button>
          <span className="px-3 text-sm tabular-nums text-muted-foreground">
            Página {page} de {totalPages}
          </span>
          <button
            type="button"
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="inline-flex min-h-11 items-center gap-1 rounded-lg border border-border px-4 text-sm font-medium hover:bg-muted disabled:cursor-not-allowed disabled:opacity-40"
          >
            Próxima
            <ChevronRight aria-hidden className="w-4 h-4" />
          </button>
        </nav>
      )}
    </div>
  );
}
