"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { fetchEtica } from "@/lib/api";

export function TabEtica({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<
    { id: number; tipo: string; descricao: string; data: string | null; status: string }[]
  >([]);

  useEffect(() => {
    fetchEtica(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0) return <p className="py-4 text-gray-400">Nenhum apontamento etico.</p>;

  return (
    <div className="space-y-3">
      {data.map((a) => (
        <div key={a.id} className="border rounded p-3">
          <div className="flex gap-2 items-center">
            <Badge variant={a.status === "concluido" ? "secondary" : "destructive"}>
              {a.tipo}
            </Badge>
            <Badge variant="outline">{a.status}</Badge>
          </div>
          {a.descricao && <p className="mt-2 text-sm">{a.descricao}</p>}
          {a.data && <p className="text-xs text-gray-400 mt-1">{a.data}</p>}
        </div>
      ))}
    </div>
  );
}
