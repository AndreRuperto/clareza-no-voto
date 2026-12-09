import { cn } from "@/lib/utils";

/**
 * Marca do Clareza no Voto (docs/marca/MARCA.md): colchetes de revisão com o trecho grifado dentro.
 * Gesto de quem confere documento e marca o que importa.
 * Sem placa: os colchetes e a linha seguem a cor do texto (currentColor), o grifo segue o
 * --marca-texto do tema (amarelo no claro, âmbar no escuro); a linha por cima é sempre "texto sobre grifo".
 * `clara` é para fundo escuro fixo (faixa, rodapé): colchetes brancos, grifo amarelo e linha tinta.
 */
export function IconeMarca({
  tamanho = 32,
  clara = false,
  className,
}: {
  tamanho?: number;
  clara?: boolean;
  className?: string;
}) {
  return (
    <svg
      aria-hidden="true"
      width={tamanho}
      height={tamanho}
      viewBox="0 0 64 64"
      className={cn("shrink-0", clara ? "text-white" : "text-tinta", className)}
    >
      <path d="M4 6h15v7h-8v38h8v7H4z M60 6H45v7h8v38h-8v7h15z" fill="currentColor" />
      <g transform="rotate(-4 32 32)">
        <rect x="18" y="24" width="28" height="16" rx="2" fill={clara ? "#FFD84D" : "var(--marca-texto)"} />
        <rect x="23" y="30" width="18" height="4" rx="2" fill={clara ? "#14213D" : "currentColor"} />
      </g>
    </svg>
  );
}

export function Marca({ clara = false, className }: { clara?: boolean; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <IconeMarca tamanho={28} clara={clara} />
      <span
        className={cn(
          "font-display text-[19px] font-extrabold tracking-[-0.3px] [font-stretch:87.5%]",
          clara ? "text-white" : "text-tinta",
        )}
      >
        Clareza no Voto
      </span>
    </span>
  );
}
