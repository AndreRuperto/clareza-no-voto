"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { fetchVotacoes } from "@/lib/api";

export function TabVotacoes({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<
    { id: number; descricao: string; data: string; casa: string; resultado: string }[]
  >([]);

  useEffect(() => {
    fetchVotacoes(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0) return <p className="py-4 text-gray-400">Nenhuma votacao registrada.</p>;

  return (
    <div className="space-y-3">
      {data.map((v) => (
        <div key={v.id} className="border rounded p-3">
          <p className="font-medium">{v.descricao || "Votacao sem descricao"}</p>
          <div className="flex gap-2 mt-1 text-sm text-gray-500">
            <span>{v.data}</span>
            <Badge variant="outline">{v.casa}</Badge>
            {v.resultado && <Badge variant="secondary">{v.resultado}</Badge>}
          </div>
        </div>
      ))}
    </div>
  );
}
