import {
  ArrowDown,
  ArrowUp,
  Check,
  CheckCircle2,
  CircleDashed,
  Clock,
  Equal,
  FileX,
  Loader2,
  Scale,
  Split,
  TriangleAlert,
  XCircle,
  type LucideIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";

/**
 * Estados do domínio, sempre cor + ícone + palavra (prancha "Estados do domínio").
 * Azul só quer dizer "acima" e tijolo só "abaixo": posição entre colegas, nunca mérito.
 * Verde e vermelho existem só para o estado do sistema no /admin.
 */
export type TipoEstado =
  | "acima"
  | "faixa"
  | "abaixo"
  | "segue"
  | "diverge"
  | "fora-padrao"
  | "dentro-padrao"
  | "processos"
  | "sem-processos"
  | "insuficiente"
  | "indisponivel"
  | "nao-conferido"
  | "atualizando"
  | "concluido"
  | "rodando"
  | "com-erros"
  | "falhou";

const ESTADOS: Record<TipoEstado, { Icone: LucideIcon; rotulo: string; classe: string }> = {
  acima: { Icone: ArrowUp, rotulo: "Acima dos colegas", classe: "bg-azul-doc-claro text-azul-doc" },
  faixa: { Icone: Equal, rotulo: "Na faixa dos colegas", classe: "bg-grafite-claro text-tinta" },
  abaixo: { Icone: ArrowDown, rotulo: "Abaixo dos colegas", classe: "bg-tijolo-claro text-tijolo" },
  segue: { Icone: Check, rotulo: "Segue o partido", classe: "bg-azul-doc-claro text-azul-doc" },
  diverge: { Icone: Split, rotulo: "Diverge do partido", classe: "bg-tijolo-claro text-tijolo" },
  "fora-padrao": { Icone: TriangleAlert, rotulo: "Fora do padrão", classe: "bg-marca-texto text-tinta" },
  "dentro-padrao": { Icone: Equal, rotulo: "Dentro do padrão", classe: "bg-grafite-claro text-tinta" },
  processos: { Icone: Scale, rotulo: "Com processos", classe: "bg-ameixa-claro text-ameixa" },
  "sem-processos": { Icone: Scale, rotulo: "Nenhum confirmado", classe: "bg-grafite-claro text-tinta" },
  insuficiente: {
    Icone: CircleDashed,
    rotulo: "Poucos dados",
    classe: "border border-dashed border-grafite text-grafite",
  },
  // Registro publicado por carga em massa, ainda sem conferência na fonte (ADR 008)
  "nao-conferido": {
    Icone: CircleDashed,
    rotulo: "Não conferido",
    classe: "border border-dashed border-grafite text-grafite",
  },
  indisponivel: { Icone: FileX, rotulo: "A fonte não publica", classe: "bg-grafite-claro text-grafite" },
  atualizando: { Icone: Clock, rotulo: "Em atualização", classe: "bg-grafite-claro text-grafite" },
  concluido: { Icone: CheckCircle2, rotulo: "Concluído", classe: "bg-ok-claro text-ok" },
  rodando: { Icone: Loader2, rotulo: "Rodando", classe: "bg-azul-doc-claro text-azul-doc" },
  "com-erros": { Icone: TriangleAlert, rotulo: "Concluído com erros", classe: "bg-marca-texto text-tinta" },
  falhou: { Icone: XCircle, rotulo: "Falhou", classe: "bg-falha-claro text-falha" },
};

export function Estado({
  tipo,
  children,
  pequeno = false,
  className,
}: {
  tipo: TipoEstado;
  /** Troca a palavra padrão, ex.: "2 encontrados". */
  children?: React.ReactNode;
  pequeno?: boolean;
  className?: string;
}) {
  const { Icone, rotulo, classe } = ESTADOS[tipo];
  return (
    <span
      className={cn(
        "inline-flex w-fit items-center gap-1.5 rounded-full font-semibold leading-tight",
        pequeno ? "px-2 py-0.5 text-xs" : "py-1 pl-2 pr-2.5 text-[13px]",
        classe,
        className,
      )}
    >
      <Icone
        aria-hidden
        className={cn(pequeno ? "size-3" : "size-4", tipo === "rodando" && "motion-safe:animate-spin")}
        strokeWidth={2.25}
      />
      {children ?? rotulo}
    </span>
  );
}

/** Posição pelo percentil: faixa dos colegas = entre o 1º e o 3º quartil. */
export function estadoPorPercentil(percentil: number): "acima" | "faixa" | "abaixo" {
  if (percentil > 75) return "acima";
  if (percentil < 25) return "abaixo";
  return "faixa";
}
