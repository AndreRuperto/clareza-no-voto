"use client";

import { useEffect, useState, useRef } from "react";
import { CircularProgress } from "@/components/circular-progress";
import { EmptyState } from "@/components/empty-state";
import { FalhaConsulta } from "@/components/falha-consulta";
import { Calendar } from "lucide-react";
import { fetchPresenca, type Pagina } from "@/lib/api";
import { consultar, type Consulta } from "@/lib/consulta";

const POR_PAGINA = 1000;

/** O mapa precisa de todas as sessões: junta as páginas (um mandato cabe em uma ou duas). */
async function buscarTodasPresencas(politicoId: number): Promise<PresencaItem[]> {
  const itens: PresencaItem[] = [];
  for (let page = 1; page <= 20; page++) {
    const p: Pagina<PresencaItem, unknown> = await fetchPresenca(politicoId, page, POR_PAGINA);
    itens.push(...p.itens);
    if (itens.length >= p.total || p.itens.length === 0) break;
  }
  return itens;
}

interface PresencaItem {
  id: number;
  data: string;
  presente: boolean;
}

function groupByMonth(items: PresencaItem[]): Record<string, PresencaItem[]> {
  const grouped: Record<string, PresencaItem[]> = {};
  for (const item of items) {
    const month = item.data?.substring(0, 7) || "desconhecido";
    if (!grouped[month]) grouped[month] = [];
    grouped[month].push(item);
  }
  for (const key of Object.keys(grouped)) {
    grouped[key].sort((a, b) => a.data.localeCompare(b.data));
  }
  return grouped;
}

function formatMonth(ym: string): string {
  const [year, month] = ym.split("-");
  const names = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"];
  const m = parseInt(month, 10);
  return `${names[m - 1] || month}/${year}`;
}

function formatDate(dateStr: string): string {
  const [year, month, day] = dateStr.split("-");
  return `${day}/${month}/${year}`;
}

function PresencaDot({ item }: { item: PresencaItem }) {
  const [show, setShow] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  return (
    <div className="relative" ref={ref}>
      <div
        onMouseEnter={() => setShow(true)}
        onMouseLeave={() => setShow(false)}
        className={`w-3.5 h-3.5 rounded-sm cursor-pointer transition-transform hover:scale-150 ${
          item.presente ? "bg-azul-doc" : "bg-tijolo"
        }`}
      />
      {show && (
        <div className="absolute z-50 bottom-full left-1/2 -translate-x-1/2 mb-2 pointer-events-none">
          <div className="bg-foreground text-background text-xs rounded-lg px-3 py-2 shadow-lg whitespace-nowrap">
            <p className="font-semibold">{formatDate(item.data)}</p>
            <p>
              {item.presente ? "Presente" : "Ausente"}
            </p>
          </div>
          <div className="w-2 h-2 bg-foreground rotate-45 mx-auto -mt-1" />
        </div>
      )}
    </div>
  );
}

export function TabPresenca({ politicoId }: { politicoId: number }) {
  const [tentativa, setTentativa] = useState(0);
  // Carregando enquanto a última resposta não for a deste pedido
  const pedido = `${politicoId}:${tentativa}`;
  const [resposta, setResposta] = useState<{ pedido: string; r: Consulta<PresencaItem[]> } | null>(null);

  useEffect(() => {
    let ativo = true;
    consultar(buscarTodasPresencas(politicoId)).then((r) => { if (ativo) setResposta({ pedido, r }); });
    return () => { ativo = false; };
  }, [politicoId, pedido]);

  if (resposta?.pedido !== pedido)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando presença...
      </div>
    );

  if (!resposta.r.ok)
    return (
      <FalhaConsulta
        texto="Os registros de presença não responderam. Isso não quer dizer que não haja registros."
        onTentar={() => setTentativa((t) => t + 1)}
      />
    );

  const data = resposta.r.dados;
  if (data.length === 0)
    return (
      <EmptyState
        icon={Calendar}
        title="Nenhuma presença registrada"
        description="Ainda não há registros de presença para este político."
      />
    );

  const total = data.length;
  const presentes = data.filter((p) => p.presente).length;
  const faltas = total - presentes;
  const pct = total > 0 ? Math.round((presentes / total) * 100) : 0;

  const byMonth = groupByMonth(data);
  const months = Object.keys(byMonth).sort().reverse();

  return (
    <div className="space-y-6">
      {/* Summary row */}
      <div className="flex flex-col sm:flex-row items-center gap-6 rounded-xl border border-muted/40 bg-card p-5">
        <CircularProgress value={pct} size={140} strokeWidth={7} />
        <div className="flex gap-6 text-center sm:text-left">
          <div>
            <p className="text-2xl font-bold text-foreground tabular-nums">
              {presentes} de {total}
            </p>
            <p className="text-sm text-muted-foreground">sessões</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-foreground tabular-nums">{faltas}</p>
            <p className="text-sm text-muted-foreground">faltas</p>
          </div>
        </div>
      </div>

      {/* Heatmap grid */}
      <div className="rounded-xl border border-muted/40 bg-card p-5">
        <h3 className="text-sm font-semibold text-muted-foreground mb-4">Mapa de presença</h3>
        <div className="space-y-3">
          {months.map((month) => (
            <div key={month} className="flex items-center gap-2">
              <span className="text-xs text-muted-foreground w-16 shrink-0 tabular-nums">
                {formatMonth(month)}
              </span>
              <div className="flex flex-wrap gap-1">
                {byMonth[month].map((p) => (
                  <PresencaDot key={p.id} item={p} />
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
