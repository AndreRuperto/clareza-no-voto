"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { Receipt, AlertTriangle, FileText } from "lucide-react";
import { fetchGastos } from "@/lib/api";

interface Gasto {
  id: number;
  data: string;
  valor: number;
  categoria: string;
  fornecedor: string;
  flag_atipico?: boolean;
  documento_url?: string | null;
}

const reais = (v: number) =>
  v.toLocaleString("pt-BR", { style: "currency", currency: "BRL", minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** "PASSAGEM AÉREA - SIGEPA" → "Passagem aérea"; mantém siglas curtas como estão. */
export function nomeCategoria(cat: string): string {
  const limpo = cat.replace(/\s*-\s*(SIGEPA|RPA|RRF)\s*$/i, "").trim();
  if (limpo !== limpo.toUpperCase()) return limpo;
  const minusculo = limpo.toLocaleLowerCase("pt-BR");
  return minusculo.charAt(0).toLocaleUpperCase("pt-BR") + minusculo.slice(1);
}

export function TabGastos({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Gasto[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchGastos(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando gastos...
      </div>
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={Receipt}
        title="Nenhum gasto registrado"
        description="Ainda não há gastos da cota registrados para este parlamentar."
      />
    );

  const total = data.reduce((s, g) => s + g.valor, 0);
  const months = new Set(data.map((g) => g.data?.substring(0, 7))).size || 1;
  const monthlyAvg = total / months;

  // Category breakdown
  const byCategory: Record<string, number> = {};
  for (const g of data) {
    const cat = g.categoria ? nomeCategoria(g.categoria) : "Outros";
    byCategory[cat] = (byCategory[cat] || 0) + g.valor;
  }
  const categories = Object.entries(byCategory).sort((a, b) => b[1] - a[1]);
  const maxCatValue = categories.length > 0 ? categories[0][1] : 1;

  return (
    <div className="space-y-6">
      {/* Summary */}
      <div className="rounded-xl border border-muted/40 bg-card p-5">
        <p className="text-3xl font-extrabold tracking-tight text-foreground tabular-nums">
          {reais(total)}
        </p>
        <p className="text-sm text-muted-foreground mt-1">
          Média por mês com gasto:{" "}
          <span className="font-semibold text-foreground tabular-nums whitespace-nowrap">
            {reais(monthlyAvg)}
          </span>
        </p>
      </div>

      {/* Category breakdown with visual bars */}
      {categories.length > 1 && (
        <div className="rounded-xl border border-muted/40 bg-card p-5">
          <h3 className="text-sm font-semibold text-muted-foreground mb-4">
            Gastos por categoria
          </h3>
          <div className="space-y-3">
            {categories.map(([cat, val]) => (
              <div key={cat} className="space-y-1">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-foreground font-medium truncate mr-3" title={cat}>
                    {cat}
                  </span>
                  <span className="text-muted-foreground tabular-nums shrink-0 whitespace-nowrap">
                    {reais(val)}
                  </span>
                </div>
                <div className="h-3 bg-muted/30 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-700 ease-out bg-azul-doc`}
                    style={{ width: `${(val / maxCatValue) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Detail table */}
      <div className="rounded-xl border border-muted/40 bg-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-muted/40 text-left text-muted-foreground text-xs uppercase tracking-wider">
                <th className="py-3 px-4">Data</th>
                <th className="py-3 px-4">Categoria</th>
                <th className="py-3 px-4">Fornecedor</th>
                <th className="py-3 px-4 text-right">Valor</th>
                <th className="py-3 px-4 text-right">Nota</th>
              </tr>
            </thead>
            <tbody>
              {data.map((g, i) => (
                <tr
                  key={g.id}
                  className={`border-b border-muted/20 transition-colors hover:bg-muted/10 ${
                    i % 2 === 0 ? "bg-transparent" : "bg-muted/5"
                  } ${g.flag_atipico ? "bg-marca-texto-claro" : ""}`}
                >
                  <td className="py-2.5 px-4 tabular-nums text-muted-foreground">{g.data ? g.data.split("-").reverse().join("/") : "-"}</td>
                  <td className="py-2.5 px-4">{g.categoria ? nomeCategoria(g.categoria) : "-"}</td>
                  <td className="py-2.5 px-4 text-muted-foreground">{g.fornecedor || "-"}</td>
                  <td className={`py-2.5 px-4 text-right tabular-nums whitespace-nowrap ${g.flag_atipico ? "font-semibold" : ""}`}>
                    {g.flag_atipico && (
                      <span className="mr-1.5 inline-flex items-center gap-1 rounded-full bg-marca-texto px-1.5 py-0.5 align-middle text-[11px] font-semibold text-[#14213D]">
                        <AlertTriangle aria-hidden className="size-3" />
                        Fora do padrão
                      </span>
                    )}
                    {reais(g.valor)}
                  </td>
                  <td className="py-2.5 px-4 text-right">
                    {g.documento_url ? (
                      <a
                        href={g.documento_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        aria-label={`Nota fiscal de ${g.fornecedor || "fornecedor"} em PDF (abre em outra aba)`}
                        className="inline-flex items-center gap-1 font-semibold text-azul-doc hover:underline"
                      >
                        <FileText aria-hidden className="size-3.5" />
                        PDF
                      </a>
                    ) : (
                      <span className="text-muted-foreground" aria-label="Sem nota digitalizada">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
