import Link from "next/link";
import { Receipt, Scale, Vote, type LucideIcon } from "lucide-react";
import { VotosBar } from "@/components/votos-bar";
import { Numero } from "@/components/ui/numero";
import { VOTO_CONFIG, parseDescricao, formatDate } from "@/lib/votacao-utils";
import { cn } from "@/lib/utils";

export interface FeedEntry {
  id?: number;
  tipo: string;
  data: string;
  politico_nome: string;
  politico_id: number;
  valor: string;
  descricao: string | null;
  casa: string;
}

/** Cada tipo de atividade com ícone, palavra e cor da prancha (ética em ameixa: não é condenação). */
const TIPOS: Record<string, { Icone: LucideIcon; rotulo: string; classe: string }> = {
  votacao: { Icone: Vote, rotulo: "Votação", classe: "bg-azul-doc-claro text-azul-doc" },
  gasto: { Icone: Receipt, rotulo: "Gasto da cota", classe: "bg-grafite-claro text-tinta" },
  etica: { Icone: Scale, rotulo: "Ética", classe: "bg-ameixa-claro text-ameixa" },
};

const STATUS_ETICA: Record<string, string> = {
  em_andamento: "Em andamento",
  sem_desfecho: "Desfecho não localizado",
  condenado: "Condenado",
  absolvido: "Absolvido",
  arquivado: "Arquivado",
  concluido: "Concluído",
  encerrado_conselho: "Encerrado no Conselho",
  prejudicado: "Prejudicado",
  retirado: "Retirado pelo autor",
};

function dataCurta(dateStr: string) {
  const dias = Math.floor((Date.now() - new Date(dateStr + "T00:00:00").getTime()) / 86_400_000);
  if (dias <= 0) return "Hoje";
  if (dias === 1) return "Ontem";
  if (dias < 7) return `há ${dias} dias`;
  return formatDate(dateStr);
}

function reais(valor: string) {
  return `R$ ${Number(valor).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function frase(texto: string | null) {
  if (!texto) return "Despesa";
  const t = texto.trim().replace(/\.$/, "");
  return t.charAt(0).toUpperCase() + t.slice(1).toLowerCase();
}

export function FeedItem({ tipo, data, politico_nome, politico_id, valor, descricao, casa }: FeedEntry) {
  const t = TIPOS[tipo] ?? TIPOS.gasto;
  const casaNome = casa === "camara" ? "Câmara" : casa === "senado" ? "Senado" : null;

  return (
    <li className="flex gap-3 border-b border-grafite-claro px-4 py-3.5 last:border-b-0">
      <span aria-hidden className={cn("mt-0.5 flex size-10 shrink-0 items-center justify-center rounded-lg", t.classe)}>
        <t.Icone className="size-5" strokeWidth={2} />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
          <Link
            href={`/politico/${politico_id}`}
            className="text-[15px] font-semibold text-tinta underline-offset-2 hover:underline"
          >
            {politico_nome}
          </Link>
          <span className="text-[13px] text-tinta-2">
            {t.rotulo}
            {tipo === "votacao" && casaNome && <> · {casaNome}</>}
          </span>
          <time dateTime={data} className="num ml-auto text-xs text-tinta-2">
            {dataCurta(data)}
          </time>
        </div>

        {tipo === "votacao" && <Votacao valor={valor} descricao={descricao} />}
        {tipo === "gasto" && (
          <div className="mt-1 flex items-start justify-between gap-3">
            <p className="text-sm text-tinta-2">{frase(descricao)}</p>
            <span className="num shrink-0 text-[15px] font-semibold text-tinta">
              <Numero>{reais(valor)}</Numero>
            </span>
          </div>
        )}
        {tipo === "etica" && (
          <>
            <p className="mt-1 text-sm text-tinta">{descricao}</p>
            <span className="mt-2 inline-flex w-fit items-center gap-1.5 rounded-full bg-ameixa-claro px-2 py-0.5 text-xs font-semibold text-ameixa">
              <Scale aria-hidden className="size-3" strokeWidth={2.25} />
              {STATUS_ETICA[valor?.toLowerCase()] ?? valor}
              {casa && <span className="font-normal capitalize">· {casa}</span>}
            </span>
          </>
        )}
      </div>
    </li>
  );
}

function Votacao({ valor, descricao }: { valor: string; descricao: string | null }) {
  const config = VOTO_CONFIG[valor?.toLowerCase() || ""];
  const { titulo, votos } = parseDescricao(descricao || "");
  return (
    <>
      <p className="mt-1 text-sm leading-snug text-tinta">{titulo}</p>
      <span
        className={cn(
          "mt-2 inline-flex w-fit items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-semibold",
          config?.color ?? "border-filete bg-grafite-claro text-tinta",
        )}
      >
        {config && <config.icon aria-hidden className="size-3" strokeWidth={2.25} />}
        {config?.label ?? valor}
      </span>
      {(votos.sim != null || votos.nao != null) && (
        <div className="mt-2">
          <VotosBar votos={votos} />
        </div>
      )}
    </>
  );
}
