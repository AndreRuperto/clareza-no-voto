"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { VotosBar, ResultadoBadge } from "@/components/votos-bar";
import { EmptyState } from "@/components/empty-state";
import { fetchVotacoes } from "@/lib/api";
import { VOTO_CONFIG, parseDescricao, formatDate } from "@/lib/votacao-utils";
import { Vote, ChevronLeft, ChevronRight } from "lucide-react";

const PER_PAGE = 10;

interface Votacao {
  id: number;
  descricao: string;
  resumo_simples?: string;
  data: string;
  casa: string;
  resultado: string;
  voto?: string;
}

export function TabVotacoes({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Votacao[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);

  useEffect(() => {
    setLoading(true);
    fetchVotacoes(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando votações...
      </div>
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={Vote}
        title="Nenhuma votação registrada"
        description="Ainda não há votações registradas para este político."
      />
    );

  // Compute summary counts
  const voteCounts = { sim: 0, nao: 0, abstencao: 0, outro: 0 };
  for (const v of data) {
    const k = v.voto?.toLowerCase() || "";
    if (k === "sim") voteCounts.sim++;
    else if (k === "nao" || k === "não") voteCounts.nao++;
    else if (k === "abstencao" || k === "abstenção") voteCounts.abstencao++;
    else voteCounts.outro++;
  }
  const totalVotos = data.length;

  return (
    <div className="space-y-4 animate-fade-in">
      {/* Summary bar */}
      <div className="rounded-xl border border-muted/40 bg-card p-4">
        <p className="text-sm font-medium text-muted-foreground mb-2">
          <span className="text-lg font-bold text-foreground tabular-nums">{totalVotos}</span>{" "}
          votos no total
        </p>
        <div className="flex h-2.5 rounded-full overflow-hidden bg-muted/30">
          {voteCounts.sim > 0 && (
            <div
              className="bg-civic-green transition-all duration-700"
              style={{ width: `${(voteCounts.sim / totalVotos) * 100}%` }}
            />
          )}
          {voteCounts.abstencao > 0 && (
            <div
              className="bg-gray-400 transition-all duration-700"
              style={{ width: `${(voteCounts.abstencao / totalVotos) * 100}%` }}
            />
          )}
          {voteCounts.nao > 0 && (
            <div
              className="bg-civic-red transition-all duration-700"
              style={{ width: `${(voteCounts.nao / totalVotos) * 100}%` }}
            />
          )}
          {voteCounts.outro > 0 && (
            <div
              className="bg-gray-300 transition-all duration-700"
              style={{ width: `${(voteCounts.outro / totalVotos) * 100}%` }}
            />
          )}
        </div>
        <div className="flex gap-4 mt-2 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-civic-green" /> Sim: {voteCounts.sim}
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-civic-red" /> Não: {voteCounts.nao}
          </span>
          {voteCounts.abstencao > 0 && (
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-gray-400" /> Abstenção: {voteCounts.abstencao}
            </span>
          )}
        </div>
      </div>

      {/* Votacao cards (paginated) */}
      {data.slice((page - 1) * PER_PAGE, page * PER_PAGE).map((v, i) => {
        const votoKey = v.voto?.toLowerCase() || "";
        const config = VOTO_CONFIG[votoKey];
        const Icon = config?.icon;
        const { titulo, votos } = parseDescricao(v.descricao || "");

        const borderColor = votoKey === "sim"
          ? "border-l-civic-green"
          : votoKey === "nao" || votoKey === "não"
            ? "border-l-civic-red"
            : votoKey === "abstencao" || votoKey === "abstenção"
              ? "border-l-civic-yellow"
              : "border-l-gray-300";

        return (
          <div
            key={v.id}
            className={`border border-l-4 rounded-xl p-4 bg-card card-hover animate-fade-in-up ${borderColor}`}
            style={{ animationDelay: `${Math.min(i * 50, 500)}ms` }}
          >
            {/* Header: description + date badge */}
            <div className="flex items-start justify-between gap-3">
              <p className="font-semibold text-foreground leading-snug flex-1 min-w-0">
                {v.resumo_simples || titulo}
              </p>
              <span className="shrink-0 text-xs font-medium text-muted-foreground bg-muted/50 px-2 py-0.5 rounded-full tabular-nums">
                {formatDate(v.data)}
              </span>
            </div>

            {/* Vote badge */}
            <div className="flex items-center gap-2 mt-2">
              {config && (
                <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${config.color}`}>
                  {Icon && <Icon className="w-3.5 h-3.5" />}
                  {config.label}
                </span>
              )}
              {!config && v.voto && (
                <Badge variant="secondary" className="text-xs">{v.voto}</Badge>
              )}
              <ResultadoBadge resultado={votos.resultado} />
            </div>

            {/* Votos bar */}
            <div className="mt-3">
              <VotosBar votos={votos} />
            </div>

            {/* Footer */}
            <div className="flex items-center gap-2 mt-3 pt-2 border-t border-muted/30 text-xs text-muted-foreground">
              <Badge variant="outline" className="text-[10px] font-normal">
                {v.casa === "camara" ? "Câmara" : "Senado"}
              </Badge>
            </div>
          </div>
        );
      })}

      {/* Pagination */}
      {data.length > PER_PAGE && (() => {
        const totalPages = Math.ceil(data.length / PER_PAGE);
        return (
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
        );
      })()}
    </div>
  );
}
