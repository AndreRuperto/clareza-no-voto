"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchProcessos } from "@/lib/api";
import { formatDate } from "@/lib/votacao-utils";
import { Gavel, Scale, AlertTriangle, FileText, ShieldAlert } from "lucide-react";

interface Processo {
  id: number;
  numero_processo: string;
  numero_formatado: string | null;
  tribunal: string;
  classe: string | null;
  assunto: string | null;
  orgao_julgador: string | null;
  data_ajuizamento: string | null;
  data_ultima_atualizacao: string | null;
  grau: string | null;
  polo: string | null;
  descricao_movimentacao: string | null;
}

const POLO_CONFIG: Record<string, { label: string; badge: string; icon: typeof Scale }> = {
  passivo: {
    label: "Réu",
    badge: "bg-civic-red-light text-civic-red",
    icon: ShieldAlert,
  },
  ativo: {
    label: "Autor",
    badge: "bg-civic-blue-muted text-civic-blue",
    icon: Scale,
  },
};

const TRIBUNAL_LABELS: Record<string, string> = {
  STJ: "Superior Tribunal de Justiça",
  STF: "Supremo Tribunal Federal",
  TSE: "Tribunal Superior Eleitoral",
  TRF1: "Tribunal Regional Federal - 1ª Região",
  TRF3: "Tribunal Regional Federal - 3ª Região",
};

export function TabProcessos({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Processo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchProcessos(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando processos judiciais...
      </div>
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={Gavel}
        title="Nenhum processo judicial encontrado"
        description="Não encontramos processos judiciais registrados para este político nos tribunais consultados."
      />
    );

  const comoReu = data.filter((p) => p.polo === "passivo").length;

  return (
    <div className="animate-fade-in">
      {/* Summary */}
      <div className="flex items-baseline gap-3 mb-5">
        <span className="text-lg font-bold text-foreground tabular-nums">{data.length}</span>
        <span className="text-sm text-muted-foreground">
          processo{data.length !== 1 ? "s" : ""}
          {comoReu > 0 && (
            <> · <strong className="text-civic-red">{comoReu} como réu</strong></>
          )}
        </span>
      </div>

      {/* Timeline */}
      <div className="relative">
        <div className="absolute left-5 top-0 bottom-0 w-px bg-muted/40" />

        <div className="space-y-4">
          {data.map((p, i) => {
            const poloCfg = POLO_CONFIG[p.polo || ""] || {
              label: p.polo || "—",
              badge: "bg-muted/50 text-muted-foreground",
              icon: FileText,
            };
            const Icon = poloCfg.icon;

            return (
              <div
                key={p.id}
                className="relative pl-12 animate-fade-in-up"
                style={{ animationDelay: `${Math.min(i * 60, 500)}ms` }}
              >
                {/* Timeline dot */}
                <div
                  className={`absolute left-2.5 top-4 w-5 h-5 rounded-full flex items-center justify-center ${
                    p.polo === "passivo"
                      ? "bg-civic-red-light text-civic-red"
                      : "bg-civic-blue-muted text-civic-blue"
                  }`}
                >
                  <Icon className="w-3 h-3" />
                </div>

                {/* Card */}
                <div
                  className={`border border-l-4 rounded-xl p-4 bg-card card-hover ${
                    p.polo === "passivo" ? "border-l-civic-red" : "border-l-civic-blue"
                  }`}
                >
                  {/* Header: tribunal + polo */}
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex-1 min-w-0">
                      <div className="flex flex-wrap items-center gap-2 mb-1">
                        <span className="px-2 py-0.5 rounded text-xs font-bold bg-foreground/10 text-foreground">
                          {p.tribunal}
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${poloCfg.badge}`}>
                          {poloCfg.label}
                        </span>
                        {p.grau && (
                          <span className="text-xs text-muted-foreground">
                            {p.grau}
                          </span>
                        )}
                      </div>

                      {/* Classe + assunto */}
                      {p.classe && (
                        <p className="font-semibold text-sm text-foreground">
                          {p.classe}
                        </p>
                      )}
                      {p.assunto && (
                        <p className="text-sm text-muted-foreground mt-0.5">
                          {p.assunto}
                        </p>
                      )}
                    </div>
                  </div>

                  {/* Orgao julgador */}
                  {p.orgao_julgador && (
                    <p className="text-xs text-muted-foreground mt-2">
                      <Gavel className="w-3 h-3 inline mr-1" />
                      {p.orgao_julgador}
                    </p>
                  )}

                  {/* Last movement */}
                  {p.descricao_movimentacao && (
                    <div className="mt-3 p-2.5 rounded-lg bg-muted/20 text-xs text-muted-foreground leading-relaxed">
                      <AlertTriangle className="w-3 h-3 inline mr-1" />
                      Última movimentação: {p.descricao_movimentacao}
                    </div>
                  )}

                  {/* Footer: dates + process number */}
                  <div className="flex flex-wrap items-center gap-3 mt-3 pt-2 border-t border-muted/30 text-xs text-muted-foreground">
                    <span className="font-mono tabular-nums">
                      {p.numero_formatado || p.numero_processo}
                    </span>
                    {p.data_ajuizamento && (
                      <span>Ajuizado: {formatDate(p.data_ajuizamento)}</span>
                    )}
                    {p.data_ultima_atualizacao && (
                      <span>Atualizado: {formatDate(p.data_ultima_atualizacao)}</span>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
