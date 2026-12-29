import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { OQueFoiVotado, type ObjetoVotacao } from "./o-que-foi-votado";
import { tituloDaVotacao } from "@/lib/votacao-utils";

const base: ObjetoVotacao = {
  casa: "camara",
  em_votacao: null,
  em_votacao_situacao: "nao_informado",
  registro_oficial: "Rejeitado o Requerimento.",
  explicacao: "Requerimento é um pedido feito por parlamentares.",
  fonte_url: "https://www.camara.leg.br/propostas-legislativas/2234260",
};

describe("OQueFoiVotado", () => {
  it("mostra o texto da fonte, a explicação e o link oficial", () => {
    render(<OQueFoiVotado votacao={{ ...base, em_votacao: "Votação do DTQ 1.", em_votacao_situacao: "informado" }} />);
    expect(screen.getByText(/Votação do DTQ 1\./)).toBeInTheDocument();
    expect(screen.getByText(/pedido feito por parlamentares/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /página oficial da Câmara/ })).toHaveAttribute("href", base.fonte_url);
    expect(screen.queryByText(/não dizem/)).not.toBeInTheDocument();
  });

  it("quando só há o registro do resultado, chama de registro oficial", () => {
    const registro = "Aprovado o Projeto de Lei nº 4.035, de 2023.";
    render(<OQueFoiVotado votacao={{ ...base, em_votacao: registro, registro_oficial: registro, em_votacao_situacao: "informado" }} />);
    expect(screen.getByText("Registro oficial:")).toBeInTheDocument();
    expect(screen.queryByText("Em votação:")).not.toBeInTheDocument();
  });

  it("fonte sem o texto: diz isso e mostra só o registro oficial", () => {
    render(<OQueFoiVotado votacao={base} />);
    expect(screen.getByText(/dados abertos da Câmara não dizem o que estava em votação/)).toHaveTextContent(
      "O registro oficial diz só: “Rejeitado o Requerimento.”",
    );
  });

  it("texto ainda não buscado não vira 'a fonte não informa'", () => {
    render(<OQueFoiVotado votacao={{ ...base, em_votacao_situacao: "nao_coletado" }} />);
    expect(screen.getByText(/ainda não buscamos este texto/)).toBeInTheDocument();
    expect(screen.queryByText(/não dizem/)).not.toBeInTheDocument();
  });

  it("sem endereço da fonte não inventa link", () => {
    render(<OQueFoiVotado votacao={{ ...base, casa: "senado", fonte_url: null }} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });
});

describe("tituloDaVotacao", () => {
  it("tira do título o que já aparece em 'Em votação' (Senado)", () => {
    expect(tituloDaVotacao("PLP 342/2026: Votação nominal do PLP.", "Votação nominal do PLP.")).toBe("PLP 342/2026");
  });
  it("mantém a ementa do projeto (Câmara)", () => {
    expect(tituloDaVotacao("PL 1/2026: Altera a lei.", "Votação do DTQ 1.")).toBe("PL 1/2026: Altera a lei.");
  });
});
