"use client";

import Link from "next/link";

export interface RankingItem {
  id: number;
  nome: string;
  partido: string;
  estado: string;
  foto_url?: string;
  [key: string]: unknown;
}

interface RankingTableProps {
  data: RankingItem[];
  valueKey: string;
  valueLabel: string;
  formatValue?: (val: unknown) => string;
}

export function RankingTable({
  data,
  valueKey,
  valueLabel,
  formatValue = (v) => String(v),
}: RankingTableProps) {
  return (
    <div className="overflow-x-auto animate-fade-in">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left text-muted-foreground text-xs uppercase tracking-wider">
            <th className="py-3 pr-3 w-12">#</th>
            <th className="py-3 pr-3">Nome</th>
            <th className="py-3 pr-3 hidden sm:table-cell">Partido / UF</th>
            <th className="py-3 text-right">{valueLabel}</th>
          </tr>
        </thead>
        <tbody>
          {data.map((item, i) => (
            <tr
              key={item.id}
              className={`border-b border-border/50 transition-colors hover:bg-civic-warm-50 ${
                i % 2 === 0 ? "bg-white" : "bg-civic-warm-bg"
              }`}
              style={{ animationDelay: `${i * 30}ms` }}
            >
              {/* Rank */}
              <td className="py-3 pr-3">
                <span className="flex items-center justify-center w-7 h-7 rounded-full bg-civic-blue-muted text-civic-blue text-xs font-bold">
                  {i + 1}
                </span>
              </td>

              {/* Name + avatar */}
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
                    <Link
                      href={`/politico/${item.id}`}
                      className="font-medium text-foreground hover:text-civic-blue-light hover:underline underline-offset-2 truncate block"
                    >
                      {item.nome}
                    </Link>
                    {/* Party/UF inline on mobile */}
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

              {/* Party / UF badges (desktop) */}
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

              {/* Value */}
              <td className="py-3 text-right font-semibold tabular-nums text-foreground">
                {formatValue(item[valueKey])}
              </td>
            </tr>
          ))}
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
  );
}
