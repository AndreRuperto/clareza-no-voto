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

type SortKey = "nome" | "partido" | "value";
type SortDir = "asc" | "desc";

const PER_PAGE = 20;

interface RankingTableProps {
  data: RankingItem[];
  valueKey: string;
  valueLabel: string;
  formatValue?: (val: unknown) => string;
}

function SortIcon({ active, dir }: { active: boolean; dir: SortDir }) {
  if (!active) return <ChevronsUpDown className="w-3.5 h-3.5 text-muted-foreground/50" />;
  return dir === "asc" ? (
    <ChevronUp className="w-3.5 h-3.5 text-civic-blue" />
  ) : (
    <ChevronDown className="w-3.5 h-3.5 text-civic-blue" />
  );
}

export function RankingTable({
  data,
  valueKey,
  valueLabel,
  formatValue = (v) => String(v),
}: RankingTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("value");
  const [sortDir, setSortDir] = useState<SortDir>("desc");
  const [page, setPage] = useState(1);

  function toggleSort(key: SortKey) {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir(key === "nome" || key === "partido" ? "asc" : "desc");
    }
    setPage(1);
  }

  const sorted = useMemo(() => {
    const arr = [...data];
    arr.sort((a, b) => {
      let cmp = 0;
      if (sortKey === "nome") {
        cmp = a.nome.localeCompare(b.nome, "pt-BR");
      } else if (sortKey === "partido") {
        cmp = (a.partido || "").localeCompare(b.partido || "", "pt-BR");
      } else {
        cmp = (Number(a[valueKey]) || 0) - (Number(b[valueKey]) || 0);
      }
      return sortDir === "asc" ? cmp : -cmp;
    });
    return arr;
  }, [data, sortKey, sortDir, valueKey]);

  const totalPages = Math.ceil(sorted.length / PER_PAGE);
  const paginated = sorted.slice((page - 1) * PER_PAGE, page * PER_PAGE);

  const thClass =
    "py-3 pr-3 cursor-pointer select-none hover:text-foreground transition-colors";

  return (
    <div className="animate-fade-in">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border text-left text-muted-foreground text-xs uppercase tracking-wider">
              <th className="py-3 pr-3 w-12">#</th>
              <th className={thClass} onClick={() => toggleSort("nome")}>
                <span className="inline-flex items-center gap-1">
                  Nome
                  <SortIcon active={sortKey === "nome"} dir={sortDir} />
                </span>
              </th>
              <th
                className={`${thClass} hidden sm:table-cell`}
                onClick={() => toggleSort("partido")}
              >
                <span className="inline-flex items-center gap-1">
                  Partido / UF
                  <SortIcon active={sortKey === "partido"} dir={sortDir} />
                </span>
              </th>
              <th className={`${thClass} text-right`} onClick={() => toggleSort("value")}>
                <span className="inline-flex items-center gap-1 justify-end">
                  {valueLabel}
                  <SortIcon active={sortKey === "value"} dir={sortDir} />
                </span>
              </th>
            </tr>
          </thead>
          <tbody>
            {paginated.map((item, i) => {
              const rank = (page - 1) * PER_PAGE + i + 1;
              return (
                <tr
                  key={item.id}
                  className={`border-b border-border/50 transition-colors hover:bg-civic-warm-50 ${
                    i % 2 === 0 ? "bg-white" : "bg-civic-warm-bg"
                  }`}
                >
                  <td className="py-3 pr-3">
                    <span className="flex items-center justify-center w-7 h-7 rounded-full bg-civic-blue-muted text-civic-blue text-xs font-bold">
                      {rank}
                    </span>
                  </td>
                  <td className="py-3 pr-3">
                    <div className="flex items-center gap-2.5">
                      {item.foto_url ? (
                        <img
                          src={item.foto_url as string}
                          alt={item.nome}
                          className="w-8 h-8 rounded-full object-cover shrink-0 ring-1 ring-border"
                        />
                      ) : (
                        <div className="w-8 h-8 rounded-full bg-civic-blue-muted flex items-center justify-center text-civic-blue font-semibold text-xs shrink-0">
                          {item.nome.charAt(0)}
                        </div>
                      )}
                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5">
                          <Link
                            href={`/politico/${item.id}`}
                            className="font-medium text-foreground hover:text-civic-blue-light hover:underline underline-offset-2 truncate"
                          >
                            {item.nome}
                          </Link>
                          {typeof item.cargo_atual === "string" && item.cargo_atual && (
                            <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-civic-blue-muted text-civic-blue shrink-0">
                              {item.cargo_atual.charAt(0).toUpperCase() + item.cargo_atual.slice(1)}
                            </span>
                          )}
                        </div>
                        <div className="flex gap-1.5 mt-0.5 sm:hidden">
                          <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-civic-blue-muted text-civic-blue">
                            {item.partido}
                          </span>
                          <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-civic-warm-100 text-muted-foreground">
                            {item.estado}
                          </span>
                        </div>
                      </div>
                    </div>
                  </td>
                  <td className="py-3 pr-3 hidden sm:table-cell">
                    <div className="flex gap-1.5">
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-civic-blue-muted text-civic-blue">
                        {item.partido}
                      </span>
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-civic-warm-100 text-muted-foreground">
                        {item.estado}
                      </span>
                    </div>
                  </td>
                  <td className="py-3 text-right font-semibold tabular-nums text-foreground">
                    {formatValue(item[valueKey])}
                  </td>
                </tr>
              );
            })}
            {data.length === 0 && (
              <tr>
                <td colSpan={4} className="py-12 text-center text-muted-foreground">
                  Sem dados disponíveis
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2 pt-4">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium border border-muted/40 hover:bg-muted/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <ChevronLeft className="w-4 h-4" />
            Anterior
          </button>
          <span className="text-sm text-muted-foreground tabular-nums px-3">
            {page} de {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium border border-muted/40 hover:bg-muted/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            Próximo
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
}
