"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchFinanciamento } from "@/lib/api";
import { Banknote, ExternalLink } from "lucide-react";

interface FinanciamentoCampanha {
  id: number;
  politico_id: number;
  ano_eleicao: number;
  cargo_disputado: string;
  numero_candidato: number | null;
  total_receitas: number | null;
  total_despesas: number | null;
  doacoes_pf: number | null;
  doacoes_pj: number | null;
  fundo_partidario: number | null;
  fundo_eleitoral: number | null;
  limite_gastos: number | null;
  divida_campanha: number | null;
  bens_declarados: number | null;
  situacao_candidatura: string | null;
  fonte_url: string | null;
}

function formatBRL(value: number | null): string {
  if (value == null) return "—";
  return value.toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

const SITUACAO_BADGE: Record<string, string> = {
  deferido: "bg-civic-green-light text-civic-green",
  eleito: "bg-civic-green-light text-civic-green",
  "2o turno": "bg-civic-yellow-light text-civic-amber",
  indeferido: "bg-civic-red-light text-civic-red",
  "nao eleito": "bg-civic-red-light text-civic-red",
  cassado: "bg-civic-red-light text-civic-red",
  renunciou: "bg-muted/50 text-muted-foreground",
};

function getSituacaoBadge(situacao: string | null): string {
  if (!situacao) return "bg-muted/50 text-muted-foreground";
  const key = situacao.toLowerCase().replace(/[áàã]/g, "a").replace(/[éê]/g, "e").replace(/[í]/g, "i").replace(/[óô]/g, "o").replace(/[ú]/g, "u");
  return SITUACAO_BADGE[key] || "bg-muted/50 text-muted-foreground";
}

interface BarSegment {
  label: string;
  value: number;
  color: string;
  bgClass: string;
}

function RevenueBar({ data }: { data: FinanciamentoCampanha }) {
  const segments: BarSegment[] = [
    { label: "Doações PF", value: data.doacoes_pf ?? 0, color: "#22c55e", bgClass: "bg-civic-green" },
    { label: "Doações PJ", value: data.doacoes_pj ?? 0, color: "#3b82f6", bgClass: "bg-civic-blue" },
    { label: "Fundo Partidário", value: data.fundo_partidario ?? 0, color: "#f59e0b", bgClass: "bg-civic-amber" },
    { label: "Fundo Eleitoral", value: data.fundo_eleitoral ?? 0, color: "#a855f7", bgClass: "bg-purple-500" },
  ].filter((s) => s.value > 0);

  const total = segments.reduce((sum, s) => sum + s.value, 0);
  if (total === 0) return null;

  return (
    <div className="mt-4 space-y-2">
      {/* Bar */}
      <div className="flex h-3 rounded-full overflow-hidden bg-muted/30">
        {segments.map((s) => (
          <div
            key={s.label}
            className="h-full transition-all duration-500"
            style={{
              width: `${(s.value / total) * 100}%`,
              backgroundColor: s.color,
            }}
            title={`${s.label}: ${formatBRL(s.value)}`}
          />
        ))}
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
        {segments.map((s) => (
          <span key={s.label} className="inline-flex items-center gap-1.5">
            <span
              className="inline-block w-2.5 h-2.5 rounded-full"
              style={{ backgroundColor: s.color }}
            />
            {s.label}: {formatBRL(s.value)}
          </span>
        ))}
      </div>
    </div>
  );
}

export function TabFinanciamento({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<FinanciamentoCampanha[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchFinanciamento(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando financiamento de campanha...
      </div>
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={Banknote}
        title="Nenhum dado de financiamento"
        description="Ainda não há dados de financiamento de campanha registrados para este político."
      />
    );

  const sorted = [...data].sort((a, b) => b.ano_eleicao - a.ano_eleicao);

  return (
    <div className="space-y-4 animate-fade-in">
      {sorted.map((f, i) => (
        <div
          key={f.id}
          className="border border-l-4 border-l-civic-amber rounded-xl p-5 bg-card card-hover animate-fade-in-up"
          style={{ animationDelay: `${Math.min(i * 80, 400)}ms` }}
        >
          {/* Header */}
          <div className="flex items-center gap-2 flex-wrap mb-4">
            <h3 className="font-bold text-lg text-foreground tabular-nums">
              {f.ano_eleicao}
            </h3>
            <span className="text-sm text-muted-foreground">
              {f.cargo_disputado}
            </span>
            {f.situacao_candidatura && (
              <span
                className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${getSituacaoBadge(f.situacao_candidatura)}`}
              >
                {f.situacao_candidatura}
              </span>
            )}
          </div>

          {/* Main KPIs */}
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div className="text-center p-3 rounded-lg bg-muted/20">
              <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">
                Total Receitas
              </p>
              <p className="text-xl font-bold text-civic-green tabular-nums">
                {formatBRL(f.total_receitas)}
              </p>
            </div>
            <div className="text-center p-3 rounded-lg bg-muted/20">
              <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">
                Total Despesas
              </p>
              <p className="text-xl font-bold text-civic-red tabular-nums">
                {formatBRL(f.total_despesas)}
              </p>
            </div>
          </div>

          {/* Revenue breakdown bar */}
          <RevenueBar data={f} />

          {/* Secondary stats */}
          {(f.bens_declarados != null || f.limite_gastos != null || f.divida_campanha != null) && (
            <div className="grid grid-cols-3 gap-3 mt-4 pt-4 border-t border-muted/30">
              {f.bens_declarados != null && (
                <div>
                  <p className="text-xs text-muted-foreground">Bens Declarados</p>
                  <p className="text-sm font-semibold text-foreground tabular-nums">
                    {formatBRL(f.bens_declarados)}
                  </p>
                </div>
              )}
              {f.limite_gastos != null && (
                <div>
                  <p className="text-xs text-muted-foreground">Limite de Gastos</p>
                  <p className="text-sm font-semibold text-foreground tabular-nums">
                    {formatBRL(f.limite_gastos)}
                  </p>
                </div>
              )}
              {f.divida_campanha != null && (
                <div>
                  <p className="text-xs text-muted-foreground">Dívida de Campanha</p>
                  <p className="text-sm font-semibold text-foreground tabular-nums">
                    {formatBRL(f.divida_campanha)}
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Source link */}
          {f.fonte_url && (
            <div className="mt-3 pt-2 border-t border-muted/30">
              <a
                href={f.fonte_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs text-civic-blue hover:underline transition-colors"
              >
                <ExternalLink className="w-3 h-3" />
                Ver fonte
              </a>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
