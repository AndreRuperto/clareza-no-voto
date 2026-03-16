import Link from "next/link";
import { Receipt, Vote } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardAction,
  CardDescription,
} from "@/components/ui/card";

interface FeedItemProps {
  tipo: string;
  data: string;
  politico_nome: string;
  politico_id: number;
  valor: string;
  descricao: string | null;
}

function formatDate(dateStr: string) {
  const date = new Date(dateStr + "T00:00:00");
  return date.toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function formatCurrency(value: string) {
  return `R$ ${Number(value).toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
  })}`;
}

function VotoLabel({ voto }: { voto: string }) {
  const lower = voto.toLowerCase();
  if (lower === "sim") {
    return (
      <Badge className="bg-emerald-100 text-emerald-700 border-emerald-200">
        Votou SIM
      </Badge>
    );
  }
  if (lower === "não" || lower === "nao") {
    return (
      <Badge className="bg-red-100 text-red-700 border-red-200">
        Votou NAO
      </Badge>
    );
  }
  return (
    <Badge variant="outline">{voto}</Badge>
  );
}

export function FeedItem({
  tipo,
  data,
  politico_nome,
  politico_id,
  valor,
  descricao,
}: FeedItemProps) {
  const isGasto = tipo === "gasto";

  return (
    <Card size="sm">
      <CardHeader>
        <div className="flex items-center gap-2">
          <div
            className={`flex items-center justify-center w-8 h-8 rounded-full ${
              isGasto
                ? "bg-amber-100 text-amber-600"
                : "bg-blue-100 text-blue-600"
            }`}
          >
            {isGasto ? (
              <Receipt className="w-4 h-4" />
            ) : (
              <Vote className="w-4 h-4" />
            )}
          </div>
          <div>
            <CardTitle>
              <Link
                href={`/politico/${politico_id}`}
                className="hover:underline"
              >
                {politico_nome}
              </Link>
            </CardTitle>
            <CardDescription>
              {formatDate(data)}
            </CardDescription>
          </div>
        </div>
        <CardAction>
          {isGasto ? (
            <span className="text-base font-semibold text-amber-600">
              {formatCurrency(valor)}
            </span>
          ) : (
            <VotoLabel voto={valor} />
          )}
        </CardAction>
      </CardHeader>
      {descricao && (
        <CardContent>
          <p className="text-sm text-muted-foreground leading-relaxed">
            {isGasto
              ? descricao.charAt(0).toUpperCase() +
                descricao.slice(1).toLowerCase()
              : descricao}
          </p>
        </CardContent>
      )}
    </Card>
  );
}
