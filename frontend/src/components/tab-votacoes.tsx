"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { fetchVotacoes } from "@/lib/api";
import { CheckCircle2, XCircle, MinusCircle, AlertCircle, ThumbsUp, ThumbsDown } from "lucide-react";

const VOTO_CONFIG: Record<string, { label: string; color: string; bgCard: string; icon: typeof CheckCircle2 }> = {
  sim: { label: "Votou SIM", color: "bg-green-100 text-green-700 border-green-300", bgCard: "border-l-green-500", icon: CheckCircle2 },
  "não": { label: "Votou NÃO", color: "bg-red-100 text-red-700 border-red-300", bgCard: "border-l-red-500", icon: XCircle },
  nao: { label: "Votou NÃO", color: "bg-red-100 text-red-700 border-red-300", bgCard: "border-l-red-500", icon: XCircle },
  abstencao: { label: "Abstenção", color: "bg-gray-100 text-gray-600 border-gray-300", bgCard: "border-l-gray-400", icon: MinusCircle },
  "abstenção": { label: "Abstenção", color: "bg-gray-100 text-gray-600 border-gray-300", bgCard: "border-l-gray-400", icon: MinusCircle },
  ausente: { label: "Ausente", color: "bg-amber-50 text-amber-700 border-amber-300", bgCard: "border-l-amber-400", icon: AlertCircle },
  "obstrução": { label: "Obstrução", color: "bg-purple-100 text-purple-700 border-purple-300", bgCard: "border-l-purple-400", icon: MinusCircle },
};

interface Votacao {
  id: number;
  descricao: string;
  resumo_simples?: string;
  data: string;
  casa: string;
  resultado: string;
  voto?: string;
}

interface ParsedVotos {
  sim?: number;
  nao?: number;
  abstencao?: number;
  total?: number;
  resultado?: string;
}

function formatDate(dateStr: string) {
  const d = new Date(dateStr + "T00:00:00");
  return d.toLocaleDateString("pt-BR", { day: "2-digit", month: "short", year: "numeric" });
}

function parseDescricao(descricao: string): { titulo: string; votos: ParsedVotos } {
  // Try to extract the main action (before vote counts)
  // Pattern: "Mantido o texto. Sim: 213; Não: 152; ..."
  // Pattern: "Rejeitado o Requerimento. Sim: 60; Não: 337; ..."
  // Pattern: "Resultado: 20 votos "Sim", 22 votos "Não", ..."

  const votos: ParsedVotos = {};

  // Extract vote counts - format "Sim: 213"
  const simMatch = descricao.match(/Sim[:\s]+(\d+)/i);
  const naoMatch = descricao.match(/N[aã]o[:\s]+(\d+)/i);
  const abstMatch = descricao.match(/Absten[çc][aã]o[:\s]*(\d+)/i);
  const totalMatch = descricao.match(/Total[:\s]+(\d+)/i);

  if (simMatch) votos.sim = parseInt(simMatch[1]);
  if (naoMatch) votos.nao = parseInt(naoMatch[1]);
  if (abstMatch) votos.abstencao = parseInt(abstMatch[1]);
  if (totalMatch) votos.total = parseInt(totalMatch[1]);

  // Extract the result/action part
  const resultadoPatterns = [
    /^(Mantido[^.]*)\./i,
    /^(Rejeitado[^.]*)\./i,
    /^(Aprovado[^.]*)\./i,
    /^(Retirado[^.]*)\./i,
  ];

  let titulo = descricao;
  for (const pattern of resultadoPatterns) {
    const match = descricao.match(pattern);
    if (match) {
      titulo = match[1];
      votos.resultado = titulo.toLowerCase().includes("rejeitado") ? "Rejeitado"
        : titulo.toLowerCase().includes("mantido") ? "Mantido"
        : titulo.toLowerCase().includes("aprovado") ? "Aprovado"
        : titulo.toLowerCase().includes("retirado") ? "Retirado"
        : undefined;
      break;
    }
  }

  // If titulo still equals full descricao, try to cut before "Sim:" or "Resultado:"
  if (titulo === descricao) {
    const cutIdx = descricao.search(/\s*(Sim[:\s]|Resultado[:\s])/i);
    if (cutIdx > 10) {
      titulo = descricao.substring(0, cutIdx).replace(/[.\s]+$/, "");
    }
  }

  return { titulo, votos };
}

function VotosBar({ votos }: { votos: ParsedVotos }) {
  const total = votos.total || (votos.sim || 0) + (votos.nao || 0) + (votos.abstencao || 0);
  if (!total) return null;

  const simPct = ((votos.sim || 0) / total) * 100;
  const naoPct = ((votos.nao || 0) / total) * 100;
  const abstPct = ((votos.abstencao || 0) / total) * 100;

  return (
    <div className="mt-3 space-y-1.5">
      {/* Bar */}
      <div className="flex h-2.5 rounded-full overflow-hidden bg-gray-100">
        {simPct > 0 && (
          <div className="bg-green-500 transition-all" style={{ width: `${simPct}%` }} />
        )}
        {abstPct > 0 && (
          <div className="bg-gray-400 transition-all" style={{ width: `${abstPct}%` }} />
        )}
        {naoPct > 0 && (
          <div className="bg-red-500 transition-all" style={{ width: `${naoPct}%` }} />
        )}
      </div>

      {/* Numbers */}
      <div className="flex items-center gap-4 text-xs">
        {votos.sim != null && (
          <div className="flex items-center gap-1">
            <ThumbsUp className="w-3 h-3 text-green-600" />
            <span className="text-green-700 font-medium">{votos.sim}</span>
          </div>
        )}
        {votos.abstencao != null && votos.abstencao > 0 && (
          <div className="flex items-center gap-1">
            <MinusCircle className="w-3 h-3 text-gray-400" />
            <span className="text-gray-500 font-medium">{votos.abstencao}</span>
          </div>
        )}
        {votos.nao != null && (
          <div className="flex items-center gap-1">
            <ThumbsDown className="w-3 h-3 text-red-600" />
            <span className="text-red-700 font-medium">{votos.nao}</span>
          </div>
        )}
        {votos.total != null && (
          <span className="text-gray-400 ml-auto">Total: {votos.total}</span>
        )}
      </div>
    </div>
  );
}

function ResultadoBadge({ resultado }: { resultado?: string }) {
  if (!resultado) return null;

  const styles: Record<string, string> = {
    Aprovado: "bg-green-50 text-green-700 border-green-200",
    Mantido: "bg-blue-50 text-blue-700 border-blue-200",
    Rejeitado: "bg-red-50 text-red-700 border-red-200",
    Retirado: "bg-gray-50 text-gray-600 border-gray-200",
  };

  return (
    <Badge variant="outline" className={`text-xs font-medium ${styles[resultado] || ""}`}>
      {resultado}
    </Badge>
  );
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
            <VotosBar votos={votos} />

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
