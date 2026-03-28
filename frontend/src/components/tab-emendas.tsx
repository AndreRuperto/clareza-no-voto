"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchEmendas } from "@/lib/api";
import { Landmark, MapPin } from "lucide-react";

interface Emenda {
  id: number;
  ano: number;
  numero_emenda: string | null;
  situacao: string | null;
  valor_custeio: number;
  valor_investimento: number;
  valor_total: number;
  cnpj_beneficiario: string | null;
  nome_beneficiario: string | null;
  uf_beneficiario: string | null;
  area_politica_publica: string | null;
}

function formatBRL(value: number): string {
  return value.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function formatCompact(value: number): string {
  if (value >= 1_000_000) return `R$ ${(value / 1_000_000).toFixed(1).replace(".", ",")}M`;
  if (value >= 1_000) return `R$ ${(value / 1_000).toFixed(0)}mil`;
  return `R$ ${value.toFixed(0)}`;
}

const SITUACAO_BADGE: Record<string, string> = {
  executada: "bg-civic-green-light text-civic-green",
  "em execução": "bg-civic-yellow-light text-civic-amber",
  "em execucao": "bg-civic-yellow-light text-civic-amber",
  empenhada: "bg-civic-blue-muted text-civic-blue",
  paga: "bg-civic-green-light text-civic-green",
  cancelada: "bg-civic-red-light text-civic-red",
};

function getSituacaoBadge(situacao: string | null): string {
  if (!situacao) return "bg-muted/50 text-muted-foreground";
  return SITUACAO_BADGE[situacao.toLowerCase()] || "bg-muted/50 text-muted-foreground";
}

export function TabEmendas({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Emenda[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchEmendas(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando emendas parlamentares...
      </div>
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={Landmark}
        title="Nenhuma emenda parlamentar"
        description="Não encontramos emendas parlamentares registradas para este político."
      />
    );

  // Group by year
  const byYear = data.reduce<Record<number, Emenda[]>>((acc, e) => {
    (acc[e.ano] ||= []).push(e);
    return acc;
  }, {});
  const years = Object.keys(byYear).map(Number).sort((a, b) => b - a);

  const totalGeral = data.reduce((sum, e) => sum + e.valor_total, 0);

  return (
    <div className="animate-fade-in">
      {/* Summary */}
      <div className="flex items-baseline gap-3 mb-5">
        <span className="text-lg font-bold text-foreground tabular-nums">{data.length}</span>
        <span className="text-sm text-muted-foreground">
          emenda{data.length !== 1 ? "s" : ""} · Total: <strong className="text-foreground">{formatCompact(totalGeral)}</strong>
        </span>
      </div>

      {years.map((ano) => {
        const emendas = byYear[ano];
        const totalAno = emendas.reduce((sum, e) => sum + e.valor_total, 0);

        return (
          <div key={ano} className="mb-6">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-bold text-foreground">{ano}</h3>
              <span className="text-sm font-semibold text-civic-amber tabular-nums">
                {formatCompact(totalAno)}
              </span>
            </div>

            <div className="space-y-3">
              {emendas.map((e, i) => (
                <div
                  key={e.id}
                  className="border border-l-4 border-l-civic-blue rounded-xl p-4 bg-card card-hover animate-fade-in-up"
                  style={{ animationDelay: `${Math.min(i * 50, 300)}ms` }}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex-1 min-w-0">
                      {/* Beneficiary */}
                      <p className="font-semibold text-foreground text-sm truncate">
                        {e.nome_beneficiario || "Beneficiário não informado"}
                      </p>

                      {/* Area + UF */}
                      <div className="flex flex-wrap gap-2 mt-1.5">
                        {e.area_politica_publica && (
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-civic-warm-100 text-foreground/70">
                            {e.area_politica_publica}
                          </span>
                        )}
                        {e.uf_beneficiario && (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs bg-civic-warm-100 text-foreground/70">
                            <MapPin className="w-3 h-3" />
                            {e.uf_beneficiario}
                          </span>
                        )}
                        {e.situacao && (
                          <span
                            className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold capitalize ${getSituacaoBadge(e.situacao)}`}
                          >
                            {e.situacao}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Value */}
                    <div className="text-right shrink-0">
                      <p className="font-bold text-foreground tabular-nums">
                        {formatBRL(e.valor_total)}
                      </p>
                      {e.valor_custeio > 0 && e.valor_investimento > 0 && (
                        <p className="text-xs text-muted-foreground mt-0.5">
                          Custeio: {formatCompact(e.valor_custeio)} · Invest.: {formatCompact(e.valor_investimento)}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
