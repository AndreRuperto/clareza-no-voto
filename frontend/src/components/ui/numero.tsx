import { Fragment } from "react";

/**
 * Número em IBM Plex Mono sem o "buraco" da vírgula e do ponto.
 * Na fonte mono cada sinal ocupa a largura de um dígito, então "93,7%" aparecia como "93 ,7%".
 * Aqui só a vírgula e o ponto encolhem; os dígitos continuam alinhados como numa tabela.
 */
export function Numero({ children }: { children: string }) {
  const partes = children.split(/([.,])/);
  return (
    <>
      {partes.map((p, i) =>
        p === "," || p === "." ? (
          <span key={i} className="-mx-[0.17em]">
            {p}
          </span>
        ) : (
          <Fragment key={i}>{p}</Fragment>
        ),
      )}
    </>
  );
}
