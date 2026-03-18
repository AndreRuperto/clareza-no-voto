"use client";

import Link from "next/link";
import { Receipt, Scale, Vote } from "lucide-react";
import { VotosBar, ResultadoBadge } from "@/components/votos-bar";
import { VOTO_CONFIG, parseDescricao, formatDate } from "@/lib/votacao-utils";

interface FeedItemProps {
  tipo: string;
  data: string;
  politico_nome: string;
  politico_id: number;
  valor: string;
  descricao: string | null;
  casa: string;
}

function formatCurrency(value: string) {
  return `R$ ${Number(value).toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
  })}`;
}

function relativeDate(dateStr: string) {
  const d = new Date(dateStr + "T00:00:00");
  const now = new Date();
  const diffMs = now.getTime() - d.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
  if (diffDays === 0) return "Hoje";
  if (diffDays === 1) return "Ontem";
  if (diffDays < 7) return `${diffDays} dias atrás`;
  return formatDate(dateStr);
}

export function FeedItem({
  tipo,
  data,
  politico_nome,
  politico_id,
  valor,
  descricao,
  casa,
}: FeedItemProps) {
  // Determine icon and color based on type
  let IconComponent = Receipt;
  let dotColor = "bg-civic-blue";
  let iconBg = "bg-civic-blue-muted text-civic-blue";

  if (tipo === "etica") {
    IconComponent = Scale;
    const status = valor?.toLowerCase() || "";
    dotColor = status === "condenado" ? "bg-civic-red" : "bg-civic-amber";
    iconBg =
      status === "condenado"
        ? "bg-civic-red-light text-civic-red"
        : "bg-civic-yellow-light text-civic-amber";
  } else if (tipo === "votacao") {
    IconComponent = Vote;
    const votoKey = valor?.toLowerCase() || "";
    const isPositive = votoKey === "sim";
    dotColor = isPositive ? "bg-civic-green" : "bg-civic-red";
    iconBg = isPositive
      ? "bg-civic-green-light text-civic-green"
      : "bg-civic-red-light text-civic-red";
  }

  return (
    <div className="flex gap-4 animate-fade-in">
      {/* Timeline connector */}
      <div className="flex flex-col items-center shrink-0">
        {/* Dot indicator */}
        <div
          className={`w-3 h-3 rounded-full ${dotColor} ring-4 ring-white mt-1.5`}
        />
        {/* Vertical line */}
        <div className="w-px flex-1 bg-border mt-1" />
      </div>

      {/* Card */}
      <div className="card-hover flex-1 min-w-0 rounded-xl bg-white ring-1 ring-border p-4 mb-4">
        {/* Header: icon + politician */}
        <div className="flex items-center gap-3 mb-3">
          <div
            className={`flex items-center justify-center w-8 h-8 rounded-full shrink-0 ${iconBg}`}
          >
            <IconComponent className="w-4 h-4" />
          </div>
          <div className="flex-1 min-w-0">
            <Link
              href={`/politico/${politico_id}`}
              className="font-semibold text-sm text-foreground hover:text-civic-blue-light hover:underline underline-offset-2"
            >
              {politico_nome}
            </Link>
          </div>
          {/* Timestamp */}
          <span className="text-xs text-muted-foreground shrink-0">
            {relativeDate(data)}
          </span>
        </div>

        {/* Content varies by type */}
        {tipo === "etica" && <EticaContent valor={valor} descricao={descricao} casa={casa} />}
        {tipo === "gasto" && <GastoContent valor={valor} descricao={descricao} />}
        {tipo === "votacao" && <VotacaoContent valor={valor} descricao={descricao} casa={casa} />}
      </div>
    </div>
  );
}

/* ---------- Etica sub-content ---------- */
function EticaContent({
  valor,
  descricao,
  casa,
}: {
  valor: string;
  descricao: string | null;
  casa: string;
}) {
  const statusStyles: Record<string, string> = {
    em_andamento: "bg-civic-yellow-light text-civic-yellow",
    condenado: "bg-civic-red-light text-civic-red",
    absolvido: "bg-civic-green-light text-civic-green",
    arquivado: "bg-civic-warm-100 text-muted-foreground",
  };
  const statusLabels: Record<string, string> = {
    em_andamento: "Em andamento",
    condenado: "Condenado",
    absolvido: "Absolvido",
    arquivado: "Arquivado",
  };
  const status = valor?.toLowerCase() || "";

  return (
    <>
      <p className="text-sm text-foreground/80">{descricao}</p>
      <div className="flex flex-wrap items-center gap-2 mt-2">
        {statusStyles[status] && (
          <span
            className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${statusStyles[status]}`}
          >
            {statusLabels[status] || status}
          </span>
        )}
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-civic-red-light text-civic-red">
          Ética
        </span>
        {casa && (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-muted-foreground capitalize">
            {casa}
          </span>
        )}
      </div>
    </>
  );
}

/* ---------- Gasto sub-content ---------- */
function GastoContent({
  valor,
  descricao,
}: {
  valor: string;
  descricao: string | null;
}) {
  return (
    <div className="flex items-start justify-between gap-3">
      <p className="text-sm text-foreground/80">
        {descricao
          ? descricao.charAt(0).toUpperCase() + descricao.slice(1).toLowerCase()
          : "Despesa"}
      </p>
      <span className="text-base font-semibold text-civic-amber tabular-nums shrink-0">
        {formatCurrency(valor)}
      </span>
    </div>
  );
}

/* ---------- Votacao sub-content ---------- */
function VotacaoContent({
  valor,
  descricao,
  casa,
}: {
  valor: string;
  descricao: string | null;
  casa: string;
}) {
  const votoKey = valor?.toLowerCase() || "";
  const config = VOTO_CONFIG[votoKey];
  const Icon = config?.icon;
  const { titulo, votos } = parseDescricao(descricao || "");

  return (
    <>
      {/* Title + vote badge */}
      <div className="flex items-start justify-between gap-3 mb-2">
        <p className="font-medium text-sm text-foreground leading-snug flex-1 min-w-0">
          {titulo}
        </p>
        {config && (
          <div
            className={`flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold border shrink-0 ${config.color}`}
          >
            {Icon && <Icon className="w-3.5 h-3.5" />}
            {config.label}
          </div>
        )}
        {!config && valor && (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-muted-foreground">
            {valor}
          </span>
        )}
      </div>

      {/* Vote bar */}
      <VotosBar votos={votos} />

      {/* Footer badges */}
      <div className="flex items-center gap-2 mt-2 pt-2 border-t border-border/50">
        {casa && (
          <span className="text-xs text-muted-foreground">
            {casa === "camara" ? "Câmara" : "Senado"}
          </span>
        )}
        <ResultadoBadge resultado={votos.resultado} />
      </div>
    </>
  );
}
