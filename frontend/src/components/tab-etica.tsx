"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { fetchEtica } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  concluido: "bg-gray-100 text-gray-800",
  em_andamento: "bg-yellow-100 text-yellow-800",
  arquivado: "bg-gray-100 text-gray-600",
  condenado: "bg-red-100 text-red-800",
  absolvido: "bg-green-100 text-green-800",
};

interface Etica {
  id: number;
  tipo: string;
  descricao: string;
  data: string | null;
  status: string;
  fonte_url?: string | null;
}

export function TabEtica({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Etica[]>([]);

  useEffect(() => {
    fetchEtica(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0)
    return (
      <p className="py-4 text-gray-400">Nenhum apontamento ético.</p>
    );

  return (
    <div className="space-y-3">
      {data.map((a) => (
        <div key={a.id} className="border rounded p-3">
          <div className="flex gap-2 items-center flex-wrap">
            <Badge
              variant={
                a.status === "condenado" ? "destructive" : "secondary"
              }
            >
              {a.tipo}
            </Badge>
            <Badge
              className={STATUS_COLORS[a.status] || ""}
            >
              {a.status.replace(/_/g, " ")}
            </Badge>
          </div>
          {a.descricao && <p className="mt-2 text-sm">{a.descricao}</p>}
          <div className="flex gap-3 mt-1 items-center">
            {a.data && (
              <span className="text-xs text-gray-400">{a.data}</span>
            )}
            {a.fonte_url && (
              <a
                href={a.fonte_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-blue-500 hover:underline"
              >
                Ver fonte
              </a>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
