"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { FalhaConsulta } from "@/components/falha-consulta";
import { fetchPromessas } from "@/lib/api";
import { consultar, type Consulta } from "@/lib/consulta";
import { ScrollText, ExternalLink } from "lucide-react";

const STATUS_CONFIG: Record<string, { label: string; border: string; badge: string; order: number }> = {
  cumprida: {
    label: "Cumprida",
    border: "",
    badge: "bg-azul-doc-claro text-azul-doc",
    order: 0,
  },
  em_andamento: {
    label: "Em Andamento",
    border: "",
    badge: "bg-marca-texto-claro text-tinta",
    order: 1,
  },
  parcialmente_cumprida: {
    label: "Parcialmente Cumprida",
    border: "",
    badge: "bg-marca-texto-claro text-tinta",
    order: 1,
  },
  nao_cumprida: {
    label: "Não Cumprida",
    border: "",
    badge: "bg-tijolo-claro text-tijolo",
    order: 3,
  },
  descumprida: {
    label: "Descumprida",
    border: "",
    badge: "bg-tijolo-claro text-tijolo",
    order: 3,
  },
  impossivel_avaliar: {
    label: "Impossível Avaliar",
    border: "",
    badge: "bg-muted/50 text-muted-foreground",
    order: 4,
  },
};

interface Promessa {
  id: number;
  texto: string;
  categoria: string;
  status: string;
  data_promessa?: string | null;
  fonte_url: string | null;
}

export function TabPromessas({ politicoId }: { politicoId: number }) {
  const [tentativa, setTentativa] = useState(0);
  // Carregando enquanto a última resposta não for a deste pedido
  const pedido = `${politicoId}:${tentativa}`;
  const [resposta, setResposta] = useState<{ pedido: string; r: Consulta<Promessa[]> } | null>(null);

  useEffect(() => {
    let ativo = true;
    consultar<Promessa[]>(fetchPromessas(politicoId)).then((r) => { if (ativo) setResposta({ pedido, r }); });
    return () => { ativo = false; };
  }, [politicoId, pedido]);

  if (resposta?.pedido !== pedido)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando promessas...
      </div>
    );

  if (!resposta.r.ok)
    return (
      <FalhaConsulta
        texto="As promessas não responderam. Isso não quer dizer que não haja nenhuma cadastrada."
        onTentar={() => setTentativa((t) => t + 1)}
      />
    );

  const data = resposta.r.dados;
  if (data.length === 0)
    return (
      <EmptyState
        icon={ScrollText}
        title="Nenhuma promessa cadastrada"
        description="Ainda não há promessas registradas para este político."
      />
    );

  // Sort by status order
  const sorted = [...data].sort((a, b) => {
    const oa = STATUS_CONFIG[a.status]?.order ?? 99;
    const ob = STATUS_CONFIG[b.status]?.order ?? 99;
    return oa - ob;
  });

  return (
    <div className="space-y-3">
      {sorted.map((p) => {
        const cfg = STATUS_CONFIG[p.status];
        return (
          <div
            key={p.id}
            className={`border border-filete rounded-xl p-4 bg-card card-hover ${cfg?.border || ""}`}
          >
            {/* Status badge + category */}
            <div className="flex items-center gap-2 flex-wrap mb-2">
              <span
                className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${cfg?.badge || "bg-muted/50 text-muted-foreground"}`}
              >
                {cfg?.label || p.status.replace(/_/g, " ")}
              </span>
              {p.categoria && (
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border border-muted-foreground/30 text-muted-foreground">
                  {p.categoria}
                </span>
              )}
            </div>

            {/* Promise text */}
            <p className="text-sm text-foreground leading-relaxed">{p.texto}</p>

            {/* Footer */}
            {(p.data_promessa || p.fonte_url) && (
              <div className="flex items-center gap-3 mt-3 pt-2 border-t border-muted/30 text-xs text-muted-foreground">
                {p.data_promessa && (
                  <span className="tabular-nums">
                    {p.data_promessa.split("-").reverse().join("/")}
                  </span>
                )}
                {p.fonte_url && (
                  <a
                    href={p.fonte_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-tinta hover:underline transition-colors"
                  >
                    <ExternalLink className="w-3 h-3" />
                    Fonte
                  </a>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
