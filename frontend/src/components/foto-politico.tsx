"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";

/** As duas primeiras iniciais do nome, como nas listas da prancha. */
export function iniciaisDe(nome: string): string {
  return nome.split(" ").filter(Boolean).map((p) => p[0]).slice(0, 2).join("");
}

/**
 * Foto oficial em quadrado de 8 px de raio: ficha, não rede social (prancha "Lista").
 * Sem endereço, ou quando a fonte recusa a imagem (o TSE responde 403 a parte dos pedidos),
 * entram as iniciais: a lista nunca fica com imagem quebrada.
 */
export function FotoPolitico({
  url,
  nome,
  className,
}: {
  url?: string | null;
  nome: string;
  /** Tamanho da caixa e do texto das iniciais, ex.: "size-11 text-sm". */
  className?: string;
}) {
  // Guarda o endereço que falhou, não um booleano: se a linha passar a mostrar outra pessoa, a foto nova é tentada
  const [falhou, setFalhou] = useState<string | null>(null);

  if (url && falhou !== url) {
    return (
      // eslint-disable-next-line @next/next/no-img-element -- fotos oficiais de domínios externos variados
      <img
        src={url}
        alt=""
        loading="lazy"
        onError={() => setFalhou(url)}
        className={cn("shrink-0 rounded-lg bg-grafite-claro object-cover object-top", className)}
      />
    );
  }
  return (
    <span
      aria-hidden
      className={cn("flex shrink-0 items-center justify-center rounded-lg bg-grafite-claro font-bold text-tinta", className)}
    >
      {iniciaisDe(nome)}
    </span>
  );
}
