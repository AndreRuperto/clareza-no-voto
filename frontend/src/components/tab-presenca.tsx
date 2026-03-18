"use client";

import { useEffect, useState } from "react";
import { CircularProgress } from "@/components/circular-progress";
import { EmptyState } from "@/components/empty-state";
import { Calendar } from "lucide-react";
import { fetchPresenca } from "@/lib/api";

interface PresencaItem {
  id: number;
  data: string;
  presente: boolean;
  justificativa: string | null;
}

function groupByMonth(items: PresencaItem[]): Record<string, PresencaItem[]> {
  const grouped: Record<string, PresencaItem[]> = {};
  for (const item of items) {
    const month = item.data?.substring(0, 7) || "desconhecido";
    if (!grouped[month]) grouped[month] = [];
    grouped[month].push(item);
  }
  return grouped;
}

function formatMonth(ym: string): string {
  const [year, month] = ym.split("-");
  const names = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"];
  const m = parseInt(month, 10);
  return `${names[m - 1] || month}/${year}`;
}

export function TabPresenca({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<PresencaItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchPresenca(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando presenca...
      </div>
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={Calendar}
        title="Nenhuma presenca registrada"
        description="Ainda nao ha registros de presenca para este politico."
      />
    );

  const total = data.length;
  const presentes = data.filter((p) => p.presente).length;
  const faltas = total - presentes;
  const pct = total > 0 ? Math.round((presentes / total) * 100) : 0;

  const byMonth = groupByMonth(data);
  const months = Object.keys(byMonth).sort();

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Summary row */}
      <div className="flex flex-col sm:flex-row items-center gap-6 rounded-xl border border-muted/40 bg-card p-5">
        <CircularProgress value={pct} size={96} strokeWidth={5} />
        <div className="flex gap-6 text-center sm:text-left">
          <div>
            <p className="text-2xl font-bold text-foreground tabular-nums">
              {presentes} de {total}
            </p>
            <p className="text-sm text-muted-foreground">sessoes</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-civic-red tabular-nums">{faltas}</p>
            <p className="text-sm text-muted-foreground">faltas</p>
          </div>
        </div>
      </div>

      {/* Heatmap grid */}
      <div className="rounded-xl border border-muted/40 bg-card p-5">
        <h3 className="text-sm font-semibold text-muted-foreground mb-4">Mapa de presenca</h3>
        <div className="space-y-3">
          {months.map((month) => (
            <div key={month} className="flex items-center gap-2">
              <span className="text-xs text-muted-foreground w-16 shrink-0 tabular-nums">
                {formatMonth(month)}
              </span>
              <div className="flex flex-wrap gap-1">
                {byMonth[month].map((p, i) => (
                  <div
                    key={p.id}
                    title={`${p.data} - ${p.presente ? "Presente" : "Ausente"}`}
                    className={`w-3 h-3 rounded-sm animate-fade-in ${
                      p.presente ? "bg-civic-green" : "bg-civic-red"
                    }`}
                    style={{ animationDelay: `${i * 20}ms` }}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Detail table */}
      <div className="rounded-xl border border-muted/40 bg-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-muted/40 text-left text-muted-foreground text-xs uppercase tracking-wider">
                <th className="py-3 px-4">Data</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Justificativa</th>
              </tr>
            </thead>
            <tbody>
              {data.map((p, i) => (
                <tr
                  key={p.id}
                  className={`border-b border-muted/20 transition-colors hover:bg-muted/10 ${
                    i % 2 === 0 ? "bg-transparent" : "bg-muted/5"
                  }`}
                >
                  <td className="py-2.5 px-4 tabular-nums">{p.data}</td>
                  <td className="py-2.5 px-4">
                    {p.presente ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-green-light text-civic-green">
                        Presente
                      </span>
                    ) : (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-red-light text-civic-red">
                        Ausente
                      </span>
                    )}
                  </td>
                  <td className="py-2.5 px-4 text-muted-foreground">
                    {p.justificativa || "-"}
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
