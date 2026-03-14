"use client";

import { useEffect, useState } from "react";
import { fetchPresenca } from "@/lib/api";

interface PresencaItem {
  id: number;
  data: string;
  presente: boolean;
  justificativa: string | null;
}

export function TabPresenca({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<PresencaItem[]>([]);

  useEffect(() => {
    fetchPresenca(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0)
    return (
      <p className="py-4 text-gray-400">Nenhuma presença registrada.</p>
    );

  const total = data.length;
  const presentes = data.filter((p) => p.presente).length;
  const pct = total > 0 ? Math.round((presentes / total) * 100) : 0;

  return (
    <div>
      {/* Summary */}
      <div className="flex gap-6 mb-6">
        <div>
          <p className="text-2xl font-bold text-green-600">{pct}%</p>
          <p className="text-sm text-gray-500">Presença</p>
        </div>
        <div>
          <p className="text-2xl font-bold">
            {presentes}/{total}
          </p>
          <p className="text-sm text-gray-500">Sessões</p>
        </div>
      </div>

      {/* Visual grid */}
      <div className="flex flex-wrap gap-1 mb-6">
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

      {/* Detail list */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-gray-500">
              <th className="py-2">Data</th>
              <th className="py-2">Status</th>
              <th className="py-2">Justificativa</th>
            </tr>
          </thead>
          <tbody>
            {data.map((p) => (
              <tr key={p.id} className="border-b">
                <td className="py-2">{p.data}</td>
                <td className="py-2">
                  {p.presente ? (
                    <span className="text-green-600 font-medium">Presente</span>
                  ) : (
                    <span className="text-red-500 font-medium">Ausente</span>
                  )}
                </td>
                <td className="py-2 text-gray-500">
                  {p.justificativa || "-"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
