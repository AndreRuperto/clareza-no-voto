"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchIndicadores } from "@/lib/api";

interface Indicador {
  id: number;
  nome: string;
  valor: number;
  ano: number;
  uf: string;
  fonte: string | null;
}

export function TabImpacto({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Indicador[]>([]);

  useEffect(() => {
    fetchIndicadores(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0)
    return (
      <p className="py-4 text-gray-400">Nenhum indicador disponivel.</p>
    );

  // Group by indicator name
  const grouped: Record<string, Indicador[]> = {};
  for (const ind of data) {
    if (!grouped[ind.nome]) grouped[ind.nome] = [];
    grouped[ind.nome].push(ind);
  }

  return (
    <div className="space-y-6">
      {Object.entries(grouped).map(([nome, indicators]) => (
        <div key={nome}>
          <h3 className="text-base font-semibold mb-3">{nome}</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {indicators
              .sort((a, b) => b.ano - a.ano)
              .map((ind) => (
                <Card key={ind.id} size="sm">
                  <CardHeader className="pb-1">
                    <CardTitle className="text-sm text-gray-500">
                      {ind.uf} - {ind.ano}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-xl font-bold">{ind.valor}</p>
                    {ind.fonte && (
                      <p className="text-xs text-gray-400 mt-1">
                        Fonte: {ind.fonte}
                      </p>
                    )}
                  </CardContent>
                </Card>
              ))}
          </div>
        </div>
      ))}
    </div>
  );
}
