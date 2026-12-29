import { ExternalLink } from "lucide-react";

/** O que a API diz sobre o que estava em votação: só frases da fonte (ADR 013). */
export interface ObjetoVotacao {
  casa: string;
  em_votacao: string | null;
  em_votacao_situacao: "informado" | "nao_informado" | "nao_coletado";
  registro_oficial: string | null;
  explicacao: string | null;
  fonte_url: string | null;
}

export function OQueFoiVotado({ votacao }: { votacao: Partial<ObjetoVotacao> & { casa: string } }) {
  const { em_votacao, em_votacao_situacao, registro_oficial, explicacao, fonte_url } = votacao;
  // API anterior a esta tela: sem a situação não há o que afirmar
  if (!em_votacao_situacao) return null;
  const naCasa = votacao.casa === "camara" ? "da Câmara" : "do Senado";
  // Na Câmara o registro já traz o resultado ("Aprovado o Projeto…"): "Em votação" na frente ficaria sem sentido
  const rotulo = votacao.casa === "camara" && em_votacao === registro_oficial ? "Registro oficial:" : "Em votação:";

  return (
    <div className="mt-3 max-w-prose space-y-1.5 text-[15px] leading-relaxed text-tinta-2">
      {em_votacao ? (
        <p className="[overflow-wrap:anywhere]">
          <span className="font-semibold text-tinta">{rotulo}</span> {em_votacao}
        </p>
      ) : (
        <p>
          <span className="font-semibold text-tinta">Em votação:</span>{" "}
          {em_votacao_situacao === "nao_coletado"
            ? "ainda não buscamos este texto na fonte."
            : `os dados abertos ${naCasa} não dizem o que estava em votação.`}
          {registro_oficial && <> O registro oficial diz só: “{registro_oficial}”</>}
        </p>
      )}
      {explicacao && (
        <p>
          <span className="font-semibold text-tinta">O que isso quer dizer:</span> {explicacao}
        </p>
      )}
      {fonte_url && (
        <a
          href={fonte_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex min-h-11 items-center gap-1.5 font-semibold text-azul-doc underline underline-offset-4 hover:decoration-2"
        >
          Ver na página oficial {naCasa}
          <ExternalLink aria-hidden className="size-4" />
        </a>
      )}
    </div>
  );
}
