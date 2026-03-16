"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { fetchEtica } from "@/lib/api";
import { formatDate } from "@/lib/votacao-utils";
import {
  Scale,
  Gavel,
  AlertTriangle,
  FileText,
  ExternalLink,
} from "lucide-react";

interface Etica {
  id: number;
  tipo: string;
  descricao: string;
  data: string | null;
  status: string;
  fonte_url?: string | null;
}

const STATUS_CONFIG: Record<string, { label: string; border: string; badge: string }> = {
  em_andamento: {
    label: "Em andamento",
    border: "border-l-yellow-400",
    badge: "bg-yellow-100 text-yellow-800 border-yellow-300",
  },
  concluido: {
    label: "Concluido",
    border: "border-l-gray-400",
    badge: "bg-gray-100 text-gray-700 border-gray-300",
  },
  arquivado: {
    label: "Arquivado",
    border: "border-l-gray-300",
    badge: "bg-gray-50 text-gray-500 border-gray-200",
  },
  condenado: {
    label: "Condenado",
    border: "border-l-red-500",
    badge: "bg-red-100 text-red-800 border-red-300",
  },
  absolvido: {
    label: "Absolvido",
    border: "border-l-green-500",
    badge: "bg-green-100 text-green-800 border-green-300",
  },
};

const TIPO_ICON: Record<string, typeof Scale> = {
  "quebra de decoro": Scale,
  "condenação criminal": Gavel,
  "conduta incompatível": AlertTriangle,
  "representação": FileText,
  "processo disciplinar": FileText,
};

function getTipoIcon(tipo: string) {
  const key = tipo.toLowerCase();
  return TIPO_ICON[key] || FileText;
}

function capitalize(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function TabEtica({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Etica[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchEtica(politicoId)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  if (loading)
    return <p className="py-8 text-center text-gray-400">Carregando apontamentos...</p>;

  if (data.length === 0)
    return (
      <p className="py-8 text-center text-gray-400">Nenhum apontamento ético.</p>
    );

  return (
    <div className="space-y-3">
      <p className="text-sm text-gray-500 mb-4">
        {data.length} apontamento(s) registrado(s)
      </p>
      {data.map((a) => {
        const statusCfg = STATUS_CONFIG[a.status];
        const Icon = getTipoIcon(a.tipo);

        return (
          <div
            key={a.id}
            className={`border border-l-4 rounded-lg p-4 hover:shadow-md transition-shadow bg-white ${statusCfg?.border || "border-l-gray-300"}`}
          >
            {/* Header: tipo icon + badges */}
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-2 flex-1 min-w-0">
                <Icon className="w-5 h-5 text-gray-500 shrink-0" />
                <Badge variant="outline" className="text-sm font-medium shrink-0">
                  {capitalize(a.tipo)}
                </Badge>
              </div>

              {statusCfg && (
                <div
                  className={`px-3 py-1 rounded-full text-sm font-semibold border shrink-0 ${statusCfg.badge}`}
                >
                  {statusCfg.label}
                </div>
              )}

              {!statusCfg && a.status && (
                <Badge variant="secondary" className="text-sm shrink-0">
                  {a.status.replace(/_/g, " ")}
                </Badge>
              )}
            </div>

            {/* Description */}
            {a.descricao && (
              <p className="mt-3 text-sm text-gray-700 leading-relaxed">
                {a.descricao}
              </p>
            )}

            {/* Footer: date + source link */}
            <div className="flex items-center gap-3 mt-3 pt-3 border-t border-gray-100 text-sm text-gray-500">
              {a.data && <span>{formatDate(a.data)}</span>}
              {a.fonte_url && (
                <a
                  href={a.fonte_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-800 hover:underline transition-colors"
                >
                  <ExternalLink className="w-3.5 h-3.5" />
                  Ver fonte
                </a>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
