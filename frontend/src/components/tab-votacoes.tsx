"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { VotosBar, ResultadoBadge } from "@/components/votos-bar";
import { fetchVotacoes } from "@/lib/api";
import { VOTO_CONFIG, parseDescricao, formatDate } from "@/lib/votacao-utils";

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

  useEffect(() => {
    setLoading(true);
    fetchVotacoes(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading) return <p className="py-8 text-center text-gray-400">Carregando votações...</p>;

  if (data.length === 0)
    return <p className="py-8 text-center text-gray-400">Nenhuma votação registrada.</p>;

  return (
    <div className="space-y-3">
      <p className="text-sm text-gray-500 mb-4">{data.length} votação(ões) registrada(s)</p>
      {data.map((v) => {
        const votoKey = v.voto?.toLowerCase() || "";
        const config = VOTO_CONFIG[votoKey];
        const Icon = config?.icon;
        const { titulo, votos } = parseDescricao(v.descricao || "");

        return (
          <div
            key={v.id}
            className={`border border-l-4 rounded-lg p-4 hover:shadow-md transition-shadow bg-white ${config?.bgCard || "border-l-gray-300"}`}
          >
            {/* Header: título + voto badge */}
            <div className="flex items-start justify-between gap-4">
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-gray-900 leading-snug">
                  {v.resumo_simples || titulo}
                </p>
              </div>

              {config && (
                <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-semibold border shrink-0 ${config.color}`}>
                  {Icon && <Icon className="w-4 h-4" />}
                  {config.label}
                </div>
              )}

              {!config && v.voto && (
                <Badge variant="secondary" className="text-sm shrink-0">
                  {v.voto}
                </Badge>
              )}
            </div>

            {/* Barra de votos */}
            <div className="mt-3">
              <VotosBar votos={votos} />
            </div>

            {/* Footer: data, casa, resultado */}
            <div className="flex items-center gap-3 mt-3 pt-3 border-t border-gray-100 text-sm text-gray-500">
              <span>{formatDate(v.data)}</span>
              <Badge variant="outline" className="text-xs font-normal">
                {v.casa === "camara" ? "Câmara" : "Senado"}
              </Badge>
              <ResultadoBadge resultado={votos.resultado} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
