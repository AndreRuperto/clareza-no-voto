"use client";

import { useEffect, useState } from "react";
import { fetchPresenca } from "@/lib/api";

export function TabPresenca({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<
    { id: number; data: string; presente: boolean; justificativa: string | null }[]
  >([]);

  useEffect(() => {
    fetchPresenca(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0) return <p className="py-4 text-gray-400">Nenhuma presenca registrada.</p>;

  const total = data.length;
  const presentes = data.filter((p) => p.presente).length;
  const pct = total > 0 ? Math.round((presentes / total) * 100) : 0;

  return (
    <div>
      <div className="flex gap-6 mb-4">
        <div>
          <p className="text-2xl font-bold text-green-600">{pct}%</p>
          <p className="text-sm text-gray-500">Presenca</p>
        </div>
        <div>
          <p className="text-2xl font-bold">{presentes}/{total}</p>
          <p className="text-sm text-gray-500">Sessoes</p>
        </div>
      </div>
      <div className="flex flex-wrap gap-1">
        {data.map((p) => (
          <div
            key={p.id}
            title={`${p.data} - ${p.presente ? "Presente" : "Ausente"}`}
            className={`w-3 h-3 rounded-sm ${
              p.presente ? "bg-green-500" : "bg-red-400"
            }`}
          />
        ))}
      </div>
    </div>
  );
}
