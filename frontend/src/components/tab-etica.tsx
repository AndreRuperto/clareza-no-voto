"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchEtica, fetchProcessos } from "@/lib/api";
import { formatDate } from "@/lib/votacao-utils";
import {
  Scale,
  Gavel,
  AlertTriangle,
  FileText,
  ExternalLink,
} from "lucide-react";

interface Etica {
  id: number;
  tipo: string;
  descricao: string;
  data: string | null;
  status: string;
  fonte_url?: string | null;
}

interface Processo {
  id: number;
  politico_id: number;
  numero_processo: string;
  numero_formatado: string | null;
  tribunal: string | null;
  classe: string | null;
  assunto: string | null;
  orgao_julgador: string | null;
  data_ajuizamento: string | null;
  data_ultima_atualizacao: string | null;
  grau: string | null;
  polo: string | null;
  descricao_movimentacao: string | null;
}

const STATUS_CONFIG: Record<string, { label: string; border: string; badge: string; iconBg: string }> = {
  em_andamento: {
    label: "Em andamento",
    border: "border-l-civic-red",
    badge: "bg-civic-yellow-light text-civic-amber",
    iconBg: "bg-civic-yellow-light text-civic-amber",
  },
  concluido: {
    label: "Concluído",
    border: "border-l-civic-amber",
    badge: "bg-civic-yellow-light text-civic-amber",
    iconBg: "bg-civic-yellow-light text-civic-amber",
  },
  arquivado: {
    label: "Arquivado",
    border: "border-l-gray-400",
    badge: "bg-muted/50 text-muted-foreground",
    iconBg: "bg-muted/50 text-muted-foreground",
  },
  condenado: {
    label: "Condenado",
    border: "border-l-civic-red",
    badge: "bg-civic-red-light text-civic-red",
    iconBg: "bg-civic-red-light text-civic-red",
  },
  absolvido: {
    label: "Absolvido",
    border: "border-l-gray-400",
    badge: "bg-muted/50 text-muted-foreground",
    iconBg: "bg-muted/50 text-muted-foreground",
  },
};

const TIPO_ICON: Record<string, typeof Scale> = {
  "quebra de decoro": Scale,
  "condenação criminal": Gavel,
  "conduta incompatível": AlertTriangle,
  "representação": FileText,
  "processo disciplinar": FileText,
};

function getTipoIcon(tipo: string) {
  const key = tipo.toLowerCase();
  return TIPO_ICON[key] || FileText;
}

function capitalize(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function TabEtica({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Etica[]>([]);
  const [processos, setProcessos] = useState<Processo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      fetchEtica(politicoId).catch(() => [] as Etica[]),
      fetchProcessos(politicoId).catch(() => [] as Processo[]),
    ])
      .then(([eticaData, processosData]) => {
        setData(eticaData);
        setProcessos(processosData);
      })
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando apontamentos...
      </div>
    );

  if (data.length === 0 && processos.length === 0)
    return (
      <EmptyState
        icon={Scale}
        title="Nenhum apontamento ético ou processo judicial registrado"
        description="Não há apontamentos éticos ou processos judiciais para este político."
      />
    );

  return (
    <div className="animate-fade-in">
      <p className="text-sm text-muted-foreground mb-5">
        <span className="text-lg font-bold text-foreground tabular-nums">{data.length}</span>{" "}
        apontamento{data.length !== 1 ? "s" : ""} ético{data.length !== 1 ? "s" : ""}
        {" · "}
        <span className="text-lg font-bold text-foreground tabular-nums">{processos.length}</span>{" "}
        processo{processos.length !== 1 ? "s" : ""} judicia{processos.length !== 1 ? "is" : "l"}
      </p>

      {/* Ethics Timeline layout */}
      {data.length > 0 && (
        <div className="relative">
          {/* Vertical line */}
          <div className="absolute left-5 top-0 bottom-0 w-px bg-muted/40" />

          <div className="space-y-4">
            {data.map((a, i) => {
              const statusCfg = STATUS_CONFIG[a.status];
              const Icon = getTipoIcon(a.tipo);

              return (
                <div
                  key={a.id}
                  className="relative pl-12 animate-fade-in-up"
                  style={{ animationDelay: `${Math.min(i * 60, 500)}ms` }}
                >
                  {/* Timeline dot with icon */}
                  <div
                    className={`absolute left-2.5 top-4 w-5 h-5 rounded-full flex items-center justify-center ${statusCfg?.iconBg || "bg-muted/50 text-muted-foreground"}`}
                  >
                    <Icon className="w-3 h-3" />
                  </div>

                  {/* Card */}
                  <div
                    className={`border border-l-4 rounded-xl p-4 bg-card card-hover ${statusCfg?.border || "border-l-gray-300"}`}
                  >
                    {/* Header: type + status badge */}
                    <div className="flex items-start justify-between gap-3">
                      <span className="text-sm font-semibold text-foreground">
                        {capitalize(a.tipo)}
                      </span>
                      {statusCfg && (
                        <span
                          className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold shrink-0 ${statusCfg.badge}`}
                        >
                          {statusCfg.label}
                        </span>
                      )}
                      {!statusCfg && a.status && (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-muted/50 text-muted-foreground shrink-0">
                          {a.status.replace(/_/g, " ")}
                        </span>
                      )}
                    </div>

                    {/* Description */}
                    {a.descricao && (
                      <p className="mt-2 text-sm text-muted-foreground leading-relaxed">
                        {a.descricao}
                      </p>
                    )}

                    {/* Footer: date + source */}
                    <div className="flex items-center gap-3 mt-3 pt-2 border-t border-muted/30 text-xs text-muted-foreground">
                      {a.data && (
                        <span className="tabular-nums">{formatDate(a.data)}</span>
                      )}
                      {a.fonte_url && (
                        <a
                          href={a.fonte_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-civic-blue text-white hover:opacity-80 transition-colors"
                        >
                          <ExternalLink className="w-3 h-3" />
                          Ver fonte
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Processos Judiciais section */}
      {processos.length > 0 && (
        <div className="mt-8">
          <h3 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
            <Gavel className="w-4 h-4" />
            Processos Judiciais
          </h3>

          <div className="relative">
            {/* Vertical line */}
            <div className="absolute left-5 top-0 bottom-0 w-px bg-muted/40" />

            <div className="space-y-4">
              {processos.map((p, i) => (
                <div
                  key={p.id}
                  className="relative pl-12 animate-fade-in-up"
                  style={{ animationDelay: `${Math.min(i * 60, 500)}ms` }}
                >
                  {/* Timeline dot with icon */}
                  <div className="absolute left-2.5 top-4 w-5 h-5 rounded-full flex items-center justify-center bg-purple-100 text-purple-600 dark:bg-purple-900/40 dark:text-purple-400">
                    <Gavel className="w-3 h-3" />
                  </div>

                  {/* Card */}
                  <div className="border border-l-4 border-l-purple-500 rounded-xl p-4 bg-card card-hover">
                    {/* Header: numero + tribunal badge */}
                    <div className="flex items-start justify-between gap-3">
                      <span className="text-sm font-semibold text-foreground font-mono">
                        {p.numero_formatado || p.numero_processo}
                      </span>
                      {p.tribunal && (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold shrink-0 bg-purple-100 text-purple-700 dark:bg-purple-900/40 dark:text-purple-300">
                          {p.tribunal}
                        </span>
                      )}
                    </div>

                    {/* Classe & Assunto */}
                    <div className="mt-2 space-y-1">
                      {p.classe && (
                        <p className="text-sm text-foreground/80">
                          <span className="font-medium">Classe:</span> {p.classe}
                        </p>
                      )}
                      {p.assunto && (
                        <p className="text-sm text-foreground/80">
                          <span className="font-medium">Assunto:</span> {p.assunto}
                        </p>
                      )}
                      {p.orgao_julgador && (
                        <p className="text-sm text-muted-foreground">
                          <span className="font-medium">Orgao julgador:</span> {p.orgao_julgador}
                        </p>
                      )}
                    </div>

                    {/* Polo & Movimentacao */}
                    {p.polo && (
                      <p className="mt-2 text-sm text-muted-foreground">
                        <span className="font-medium">Polo:</span> {p.polo}
                      </p>
                    )}
                    {p.descricao_movimentacao && (
                      <p className="mt-2 text-sm text-muted-foreground leading-relaxed">
                        {p.descricao_movimentacao}
                      </p>
                    )}

                    {/* Footer: dates */}
                    <div className="flex items-center gap-3 mt-3 pt-2 border-t border-muted/30 text-xs text-muted-foreground">
                      {p.data_ajuizamento && (
                        <span className="tabular-nums">
                          Ajuizado em {formatDate(p.data_ajuizamento)}
                        </span>
                      )}
                      {p.data_ultima_atualizacao && (
                        <span className="tabular-nums">
                          Atualizado em {formatDate(p.data_ultima_atualizacao)}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
