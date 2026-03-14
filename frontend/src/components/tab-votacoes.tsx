"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { fetchVotacoes } from "@/lib/api";
import { CheckCircle2, XCircle, MinusCircle, AlertCircle } from "lucide-react";

const VOTO_CONFIG: Record<string, { label: string; color: string; icon: typeof CheckCircle2 }> = {
  sim: { label: "Sim", color: "bg-green-100 text-green-700 border-green-200", icon: CheckCircle2 },
  "não": { label: "Não", color: "bg-red-100 text-red-700 border-red-200", icon: XCircle },
  nao: { label: "Não", color: "bg-red-100 text-red-700 border-red-200", icon: XCircle },
  abstencao: { label: "Abstenção", color: "bg-gray-100 text-gray-600 border-gray-200", icon: MinusCircle },
  "abstenção": { label: "Abstenção", color: "bg-gray-100 text-gray-600 border-gray-200", icon: MinusCircle },
  ausente: { label: "Ausente", color: "bg-amber-50 text-amber-700 border-amber-200", icon: AlertCircle },
  obstrução: { label: "Obstrução", color: "bg-purple-100 text-purple-700 border-purple-200", icon: MinusCircle },
};

interface Votacao {
  id: number;
  descricao: string;
  resumo_simples?: string;
  data: string;
  casa: string;
  resultado: string;
  voto?: string;
  votacao_id?: number;
}

function formatDate(dateStr: string) {
  const d = new Date(dateStr + "T00:00:00");
  return d.toLocaleDateString("pt-BR", { day: "2-digit", month: "short", year: "numeric" });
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
    <div className="space-y-2">
      <p className="text-sm text-gray-500 mb-4">{data.length} votação(ões) registrada(s)</p>
      {data.map((v) => {
        const votoKey = v.voto?.toLowerCase() || "";
        const config = VOTO_CONFIG[votoKey];
        const Icon = config?.icon;

        return (
          <div
            key={v.id}
            className="border rounded-lg p-4 hover:shadow-sm transition-shadow bg-white"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="flex-1 min-w-0">
                <p className="font-medium text-gray-900 leading-snug">
                  {v.resumo_simples || v.descricao || "Votação sem descrição"}
                </p>
                <div className="flex items-center gap-3 mt-2 text-sm text-gray-500">
                  <span>{formatDate(v.data)}</span>
                  <Badge variant="outline" className="text-xs font-normal">
                    {v.casa === "camara" ? "Câmara" : "Senado"}
                  </Badge>
                </div>
              </div>

              {config && (
                <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium border ${config.color}`}>
                  {Icon && <Icon className="w-4 h-4" />}
                  {config.label}
                </div>
              )}

              {!config && v.voto && (
                <Badge variant="secondary" className="text-sm">
                  {v.voto}
                </Badge>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
