import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { FotoPolitico, iniciaisDe } from "./foto-politico";
import { RankingTable } from "./ranking-table";

describe("FotoPolitico", () => {
  it("mostra a foto quando há endereço", () => {
    const { container } = render(<FotoPolitico url="https://fonte.example/foto.jpg" nome="Maria Silva" />);
    expect(container.querySelector("img")).toHaveAttribute("src", "https://fonte.example/foto.jpg");
    expect(screen.queryByText("MS")).not.toBeInTheDocument();
  });

  it("sem endereço, mostra as iniciais", () => {
    const { container } = render(<FotoPolitico url={null} nome="Maria Silva" />);
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText("MS")).toBeInTheDocument();
  });

  it("quando a fonte recusa a imagem (403 do TSE), troca pela caixa de iniciais", () => {
    const { container } = render(<FotoPolitico url="https://fonte.example/foto.jpg" nome="Maria Silva" />);
    fireEvent.error(container.querySelector("img")!);
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText("MS")).toBeInTheDocument();
  });

  it("se a mesma linha passa a mostrar outra pessoa, a foto nova é tentada", () => {
    const { container, rerender } = render(<FotoPolitico url="https://fonte.example/a.jpg" nome="Maria Silva" />);
    fireEvent.error(container.querySelector("img")!);
    rerender(<FotoPolitico url="https://fonte.example/b.jpg" nome="João Souza" />);
    expect(container.querySelector("img")).toHaveAttribute("src", "https://fonte.example/b.jpg");
  });

  it("iniciais ignoram espaços repetidos", () => {
    expect(iniciaisDe("Ana  Paula de Souza")).toBe("AP");
  });
});

describe("as três listas usam FotoPolitico", () => {
  it("ranking: foto que falha vira iniciais", () => {
    const { container } = render(
      <RankingTable
        data={[{ id: 1, nome: "Maria Silva", partido: "X", estado: "SP", total: 1, foto_url: "https://fonte.example/foto.jpg" }]}
        valueKey="total"
        valueLabel="Total"
      />,
    );
    fireEvent.error(container.querySelector("img")!);
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText("MS")).toBeInTheDocument();
  });

  // Trava: foto de político em lista passa sempre pelo componente, que é quem trata a falha.
  // Se este teste falhar, troque o <img> por <FotoPolitico url={...} nome={...} />.
  it.each(["app/busca/page.tsx", "app/vereadores/page.tsx", "components/ranking-table.tsx"])(
    "%s não tem <img> solto e usa FotoPolitico",
    (arquivo) => {
      const fonte = readFileSync(join(process.cwd(), "src", arquivo), "utf-8");
      expect(fonte).toContain("<FotoPolitico");
      expect(fonte).not.toMatch(/<img\b/);
    },
  );
});
