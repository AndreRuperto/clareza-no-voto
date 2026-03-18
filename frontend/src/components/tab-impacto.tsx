"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchIndicadores } from "@/lib/api";
import { TrendingUp } from "lucide-react";

interface Indicador {
  id: number;
  nome: string;
  valor: number;
  ano: number;
  uf: string;
  fonte: string | null;
}

function formatValue(nome: string, valor: number): string {
  const lower = nome.toLowerCase();
  if (lower.includes("pib") || lower.includes("renda") || lower.includes("salario")) {
    return `R$ ${valor.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }
  if (lower.includes("taxa") || lower.includes("percentual") || lower.includes("%")) {
    return `${valor.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;
  }
  return valor.toLocaleString("pt-BR", { maximumFractionDigits: 2 });
}

export function TabImpacto({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Indicador[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchIndicadores(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando indicadores...
      </div>
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={TrendingUp}
        title="Nenhum indicador disponivel"
        description="Ainda nao ha indicadores de impacto para este politico."
      />
    );

  // Group by indicator name
  const grouped: Record<string, Indicador[]> = {};
  for (const ind of data) {
    if (!grouped[ind.nome]) grouped[ind.nome] = [];
    grouped[ind.nome].push(ind);
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {Object.entries(grouped).map(([nome, indicators]) => (
        <div key={nome}>
          <h3 className="text-base font-bold text-foreground mb-3">{nome}</h3>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
            {indicators
              .sort((a, b) => b.ano - a.ano)
              .map((ind, i) => (
                <div
                  key={ind.id}
                  className="border-l-4 border-l-civic-blue rounded-xl border border-muted/40 bg-card p-4 card-hover animate-fade-in-up"
                  style={{ animationDelay: `${i * 50}ms` }}
                >
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium bg-civic-blue-light text-civic-blue mb-2 tabular-nums">
                    {ind.uf} {ind.ano}
                  </span>
                  <p className="text-xl font-bold tabular-nums text-foreground">
                    {formatValue(nome, ind.valor)}
                  </p>
                  {ind.fonte && (
                    <p className="text-[10px] text-muted-foreground mt-1 truncate" title={ind.fonte}>
                      {ind.fonte}
                    </p>
                  )}
                </div>
              ))}
          </div>
        </div>
      ))}
    </div>
  );
}
