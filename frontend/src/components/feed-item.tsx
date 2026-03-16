import Link from "next/link";
import { Receipt, Scale } from "lucide-react";
import { Badge } from "@/components/ui/badge";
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

export function FeedItem({
  tipo,
  data,
  politico_nome,
  politico_id,
  valor,
  descricao,
  casa,
}: FeedItemProps) {
  if (tipo === "etica") {
    const statusStyles: Record<string, string> = {
      em_andamento: "bg-yellow-100 text-yellow-800 border-yellow-300",
      condenado: "bg-red-100 text-red-800 border-red-300",
      absolvido: "bg-green-100 text-green-800 border-green-300",
      arquivado: "bg-gray-100 text-gray-600 border-gray-300",
    };
    const statusLabels: Record<string, string> = {
      em_andamento: "Em andamento",
      condenado: "Condenado",
      absolvido: "Absolvido",
      arquivado: "Arquivado",
    };
    const status = valor?.toLowerCase() || "";
    const borderColor = status === "condenado" ? "border-l-red-500" : "border-l-yellow-500";

    return (
      <div className={`border border-l-4 ${borderColor} rounded-lg p-4 bg-white hover:shadow-md transition-shadow`}>
        <div className="flex items-start gap-3">
          <div className="flex items-center justify-center w-8 h-8 rounded-full bg-red-100 text-red-600 shrink-0">
            <Scale className="w-4 h-4" />
          </div>
          <div className="flex-1 min-w-0">
            <Link
              href={`/politico/${politico_id}`}
              className="font-semibold text-gray-900 hover:underline"
            >
              {politico_nome}
            </Link>
            <p className="text-sm text-gray-700 mt-1">{descricao}</p>
            <div className="flex items-center gap-2 mt-2">
              {statusStyles[status] && (
                <Badge className={`text-xs border ${statusStyles[status]}`}>
                  {statusLabels[status] || status}
                </Badge>
              )}
              {casa && (
                <Badge variant="outline" className="text-xs font-normal capitalize">
                  {casa}
                </Badge>
              )}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-3 mt-3 pt-3 border-t border-gray-100 text-sm text-gray-500">
          <span>{formatDate(data)}</span>
          <Badge variant="outline" className="text-xs font-normal">Ética</Badge>
        </div>
      </div>
    );
  }

  if (tipo === "gasto") {
    return (
      <div className="border border-l-4 border-l-amber-400 rounded-lg p-4 bg-white hover:shadow-md transition-shadow">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center w-8 h-8 rounded-full bg-amber-100 text-amber-600 shrink-0">
              <Receipt className="w-4 h-4" />
            </div>
            <div>
              <Link
                href={`/politico/${politico_id}`}
                className="font-semibold text-gray-900 hover:underline"
              >
                {politico_nome}
              </Link>
              <p className="text-sm text-muted-foreground">
                {descricao
                  ? descricao.charAt(0).toUpperCase() + descricao.slice(1).toLowerCase()
                  : "Despesa"}
              </p>
            </div>
          </div>
          <span className="text-base font-semibold text-amber-600 shrink-0">
            {formatCurrency(valor)}
          </span>
        </div>
        <div className="flex items-center gap-3 mt-3 pt-3 border-t border-gray-100 text-sm text-gray-500">
          <span>{formatDate(data)}</span>
          <Badge variant="outline" className="text-xs font-normal">Gasto</Badge>
        </div>
      </div>
    );
  }

  // Votação
  const votoKey = valor?.toLowerCase() || "";
  const config = VOTO_CONFIG[votoKey];
  const Icon = config?.icon;
  const { titulo, votos } = parseDescricao(descricao || "");

  return (
    <div
      className={`border border-l-4 rounded-lg p-4 bg-white hover:shadow-md transition-shadow ${config?.bgCard || "border-l-gray-300"}`}
    >
      {/* Politician name */}
      <div className="mb-2">
        <Link
          href={`/politico/${politico_id}`}
          className="text-sm font-medium text-blue-600 hover:underline"
        >
          {politico_nome}
        </Link>
      </div>

      {/* Title + vote badge */}
      <div className="flex items-start justify-between gap-4">
        <p className="font-semibold text-gray-900 leading-snug flex-1 min-w-0">
          {titulo}
        </p>
        {config && (
          <div
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-semibold border shrink-0 ${config.color}`}
          >
            {Icon && <Icon className="w-4 h-4" />}
            {config.label}
          </div>
        )}
        {!config && valor && (
          <Badge variant="secondary" className="text-sm shrink-0">
            {valor}
          </Badge>
        )}
      </div>

      {/* Vote bar */}
      <div className="mt-3">
        <VotosBar votos={votos} />
      </div>

      {/* Footer */}
      <div className="flex items-center gap-3 mt-3 pt-3 border-t border-gray-100 text-sm text-gray-500">
        <span>{formatDate(data)}</span>
        {casa && (
          <Badge variant="outline" className="text-xs font-normal">
            {casa === "camara" ? "Câmara" : "Senado"}
          </Badge>
        )}
        <ResultadoBadge resultado={votos.resultado} />
      </div>
    </div>
  );
}
