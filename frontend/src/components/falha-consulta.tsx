import { AlertTriangle, RotateCw } from "lucide-react";
import { cn } from "@/lib/utils";

const BOTAO =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border-[1.5px] border-tinta bg-folha px-4 text-sm font-semibold text-tinta hover:bg-grafite-claro";

/** A fonte não respondeu: a seção não sabe se há ou não registros, e diz isso. */
export function FalhaConsulta({
  titulo = "Não foi possível consultar agora",
  texto,
  onTentar,
  className,
}: {
  titulo?: string;
  texto: string;
  onTentar: () => void;
  className?: string;
}) {
  return (
    <div
      role="status"
      className={cn(
        "flex flex-col items-center justify-center rounded-xl border border-filete bg-folha px-6 py-10 text-center",
        className,
      )}
    >
      <AlertTriangle aria-hidden className="mb-3 size-8 text-tijolo" strokeWidth={1.75} />
      <h3 className="mb-1 font-sans text-base font-semibold text-tinta [font-stretch:100%]">{titulo}</h3>
      <p className="max-w-sm text-sm text-tinta-2">{texto}</p>
      <button type="button" onClick={onTentar} className={cn(BOTAO, "mt-5")}>
        <RotateCw aria-hidden className="size-4" />
        Tentar novamente
      </button>
    </div>
  );
}

/** Uma das fontes falhou e as outras responderam: mostra o que veio e marca o que ficou pendente. */
export function AvisoFontePendente({ texto, onTentar }: { texto: string; onTentar: () => void }) {
  return (
    <div role="status" className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg border border-filete bg-folha px-4 py-3">
      <AlertTriangle aria-hidden className="size-4 shrink-0 text-tijolo" />
      <p className="min-w-[12rem] flex-1 text-sm text-tinta">{texto}</p>
      <button type="button" onClick={onTentar} className={BOTAO}>
        <RotateCw aria-hidden className="size-4" />
        Tentar novamente
      </button>
    </div>
  );
}
