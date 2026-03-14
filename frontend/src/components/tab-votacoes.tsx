"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { fetchVotacoes } from "@/lib/api";

const VOTO_COLORS: Record<string, string> = {
  sim: "bg-green-100 text-green-800",
  nao: "bg-red-100 text-red-800",
  abstencao: "bg-gray-100 text-gray-800",
  ausente: "bg-yellow-100 text-yellow-800",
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

export function TabVotacoes({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Votacao[]>([]);

  useEffect(() => {
    fetchVotacoes(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0)
    return <p className="py-4 text-gray-400">Nenhuma votação registrada.</p>;

  return (
    <div className="space-y-3">
      {data.map((v) => (
        <div key={v.id} className="border rounded p-3">
          <p className="font-medium">
            {v.resumo_simples || v.descricao || "Votação sem descrição"}
          </p>
          <div className="flex gap-2 mt-2 text-sm text-gray-500 flex-wrap items-center">
            <span>{v.data}</span>
            <Badge variant="outline">{v.casa}</Badge>
            {v.voto && (
              <Badge className={VOTO_COLORS[v.voto.toLowerCase()] || ""}>
                {v.voto}
              </Badge>
            )}
            {v.resultado && !v.voto && (
              <Badge variant="secondary">{v.resultado}</Badge>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
