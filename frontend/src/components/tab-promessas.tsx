"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { fetchPromessas } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  cumprida: "bg-green-100 text-green-800",
  em_andamento: "bg-yellow-100 text-yellow-800",
  descumprida: "bg-red-100 text-red-800",
  impossivel_avaliar: "bg-gray-100 text-gray-800",
};

export function TabPromessas({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<
    { id: number; texto: string; categoria: string; status: string; fonte_url: string | null }[]
  >([]);

  useEffect(() => {
    fetchPromessas(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0) return <p className="py-4 text-gray-400">Nenhuma promessa registrada.</p>;

  return (
    <div className="space-y-3">
      {data.map((p) => (
        <div key={p.id} className="border rounded p-3">
          <p className="font-medium">{p.texto}</p>
          <div className="flex gap-2 mt-2">
            {p.categoria && <Badge variant="outline">{p.categoria}</Badge>}
            <Badge className={STATUS_COLORS[p.status] || ""}>
              {p.status.replace(/_/g, " ")}
            </Badge>
          </div>
        </div>
      ))}
    </div>
  );
}
