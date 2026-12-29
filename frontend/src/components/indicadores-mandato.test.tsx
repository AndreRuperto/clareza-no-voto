import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { IndicadoresMandato } from "./indicadores-mandato";
import { fetchIndicadoresMandato } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchIndicadoresMandato: vi.fn() }));

const buscar = vi.mocked(fetchIndicadoresMandato);

function resposta(chave: string, legislatura: number | null, detalhe: Record<string, unknown> = {}) {
  return {
    casa: "camara",
    periodo: { chave, inicio: "2023-02-01", fim: "2027-01-31", legislatura },
    indicadores: [
      {
        chave: "presenca", titulo: "Presença em plenário", unidade: "%", status: "ok", valor: 90, mediana: 80,
        percentil: 60, n_pares: 3, distribuicao: [70, 80, 90], fonte_url: "https://dadosabertos.camara.leg.br",
        detalhe: { sessoes: 20, presencas: 18, ...detalhe },
      },
    ],
  };
}

// Só o relógio do Date é falso: os temporizadores do testing-library continuam de verdade
const hoje = (ano: number, mes: number, dia: number) => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(ano, mes - 1, dia, 12));
};

beforeEach(() => {
  buscar.mockReset();
  window.history.replaceState(null, "", "/politico/1");
});
afterEach(() => vi.useRealTimers());

describe("IndicadoresMandato: períodos na troca de legislatura", () => {
  it("em 31/01/2027 ainda há um mandato só", async () => {
    hoje(2027, 1, 31);
    buscar.mockResolvedValue(resposta("mandato", 57) as never);
    render(<IndicadoresMandato politicoId={1} />);
    expect(await screen.findByRole("button", { name: "Mandato" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.queryByRole("button", { name: /2027 a 2030/ })).not.toBeInTheDocument();
  });

  it("em 01/02/2027 mostra os dois mandatos e marca o que a API usou", async () => {
    hoje(2027, 2, 1);
    buscar.mockResolvedValue(resposta("mandato", 57) as never);
    render(<IndicadoresMandato politicoId={1} />);
    expect(await screen.findByText(/mandato mais recente com sessões suficientes/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Mandato 2023 a 2026" })).toHaveAttribute("aria-pressed", "true");

    buscar.mockResolvedValue(resposta("legislatura:58", 58) as never);
    await userEvent.click(screen.getByRole("button", { name: "Mandato 2027 a 2030" }));
    expect(buscar).toHaveBeenLastCalledWith(1, "legislatura:58");
    expect(screen.getByRole("button", { name: "Mandato 2027 a 2030" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.queryByText(/mandato mais recente com sessões suficientes/)).not.toBeInTheDocument();
    expect(window.location.search).toBe("?periodo=legislatura%3A58");
  });

  it("fora do Congresso não há legislatura: segue um botão só de mandato", async () => {
    hoje(2027, 2, 1);
    buscar.mockResolvedValue(resposta("mandato", null) as never);
    render(<IndicadoresMandato politicoId={1} congresso={false} />);
    expect(await screen.findByRole("button", { name: "Mandato" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.queryByRole("button", { name: /2027 a 2030/ })).not.toBeInTheDocument();
  });
});

describe("IndicadoresMandato: fidelidade ao partido", () => {
  it("avisa que usa o partido atual e que a troca de partido distorce o número", async () => {
    const r = resposta("mandato", 57, { votos_iguais: 18, votos_comparaveis: 20 });
    r.indicadores[0].chave = "fidelidade_partido";
    r.indicadores[0].titulo = "Fidelidade ao partido";
    buscar.mockResolvedValue(r as never);
    render(<IndicadoresMandato politicoId={1} />);
    await userEvent.click(await screen.findByRole("button", { name: "Ver de onde vem" }));
    expect(screen.getByText(/usa o partido atual/)).toHaveTextContent(/quem trocou de partido, o número sai distorcido/);
  });
});

describe("IndicadoresMandato: motivo da falta", () => {
  it("Câmara: conta as faltas e diz que a fonte não informa o motivo", async () => {
    buscar.mockResolvedValue(
      resposta("mandato", 57, { faltas: 2, faltas_justificadas: null, faltas_nao_justificadas: null }) as never,
    );
    render(<IndicadoresMandato politicoId={1} />);
    await userEvent.click(await screen.findByRole("button", { name: "Ver de onde vem" }));
    expect(screen.getByText("Faltas: 2. A fonte que usamos não informa o motivo.")).toBeInTheDocument();
    expect(screen.queryByText(/sem justificativa/i)).not.toBeInTheDocument();
  });

  it("Senado: separa as justificadas das outras", async () => {
    buscar.mockResolvedValue(
      { ...resposta("mandato", 57, { faltas: 2, faltas_justificadas: 1, faltas_nao_justificadas: 1 }), casa: "senado" } as never,
    );
    render(<IndicadoresMandato politicoId={1} />);
    await userEvent.click(await screen.findByRole("button", { name: "Ver de onde vem" }));
    expect(screen.getByText("Faltas justificadas: 1")).toBeInTheDocument();
    expect(screen.getByText("Faltas sem justificativa: 1")).toBeInTheDocument();
  });
});

describe("IndicadoresMandato: quem ficou fora da mediana", () => {
  it.each([
    [2, "2 ficaram de fora: sem dado não conta como zero."],
    [1, "1 ficou de fora: sem dado não conta como zero."],
    [0, "Ninguém ficou de fora."],
  ])("com %i sem dado, diz quantos", async (n_sem_dado, texto) => {
    const r = resposta("mandato", 57);
    buscar.mockResolvedValue({ ...r, indicadores: [{ ...r.indicadores[0], n_sem_dado }] } as never);
    render(<IndicadoresMandato politicoId={1} />);
    await userEvent.click(await screen.findByRole("button", { name: "Ver de onde vem" }));
    expect(screen.getByText(/A mediana usa 3 parlamentares/)).toHaveTextContent(texto);
  });
});
