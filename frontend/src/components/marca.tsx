import { cn } from "@/lib/utils";

/**
 * Marca do Clareza no Voto (prancha "Identidade"): um ✓ sobre uma faixa de marca-texto,
 * num quadrado de tinta. Gesto de quem confere documento.
 * `clara` inverte o quadrado para usar sobre fundo escuro (faixa, rodapé).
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
      viewBox="0 0 180 180"
      className={cn("shrink-0", className)}
    >
      {/* No tema escuro o quadrado tinta sumiria no cabeçalho: inverte como a versão clara */}
      <rect width="180" height="180" rx="40" fill={clara ? "#FFFFFF" : "#14213D"} className={clara ? undefined : "dark:fill-white"} />
      <rect x="30" y="76" width="120" height="34" rx="4" fill="#FFD84D" transform="rotate(-4 90 93)" />
      <path
        d="M56 92 L80 116 L126 64"
        fill="none"
        stroke={clara ? "#14213D" : "#FFFFFF"}
        className={clara ? undefined : "dark:stroke-[#14213D]"}
        strokeWidth="18"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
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
