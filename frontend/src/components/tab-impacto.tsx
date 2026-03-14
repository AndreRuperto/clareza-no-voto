"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchIndicadores } from "@/lib/api";

export function TabImpacto({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<
    { id: number; nome: string; valor: number; ano: number; uf: string; fonte: string | null }[]
  >([]);

  useEffect(() => {
    fetchIndicadores(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0) return <p className="py-4 text-gray-400">Nenhum indicador disponivel.</p>;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {data.map((ind) => (
        <Card key={ind.id}>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">{ind.nome}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{ind.valor}</p>
            <p className="text-sm text-gray-500">
              {ind.uf} — {ind.ano}
            </p>
            {ind.fonte && (
              <p className="text-xs text-gray-400 mt-1">Fonte: {ind.fonte}</p>
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
