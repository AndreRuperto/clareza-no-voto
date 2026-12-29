import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TabEtica } from "./tab-etica";
import { fetchEtica, fetchProcessos } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchEtica: vi.fn(), fetchProcessos: vi.fn() }));

const etica = vi.mocked(fetchEtica);
const processos = vi.mocked(fetchProcessos);

const REGISTRO = { id: 1, tipo: "representação", descricao: "Representação no Conselho de Ética.", data: "2024-03-10", status: "em_andamento" };
const PROCESSO = {
  id: 7, politico_id: 1, numero_processo: "0001234-56.2024.1.00.0000", numero_formatado: null, tribunal: "STJ",
  classe: "Inquérito", assunto: null, orgao_julgador: null, data_ajuizamento: null, data_ultima_atualizacao: null,
  grau: null, polo: "passivo", descricao_movimentacao: null,
};

type Estado = "vazio" | "dados" | "erro";
const ESTADOS: Estado[] = ["vazio", "dados", "erro"];

function resposta<T>(estado: Estado, item: T) {
  if (estado === "erro") return Promise.reject(new Error("HTTP 502"));
  return Promise.resolve(estado === "dados" ? [item] : []);
}

beforeEach(() => {
  etica.mockReset();
  processos.mockReset();
});

describe("TabEtica: as nove combinações de ética × processos", () => {
  for (const e of ESTADOS) {
    for (const p of ESTADOS) {
      it(`ética ${e}, processos ${p}`, async () => {
        etica.mockReturnValue(resposta(e, REGISTRO) as never);
        processos.mockReturnValue(resposta(p, PROCESSO) as never);
        render(<TabEtica politicoId={1} />);
        await waitFor(() => expect(screen.queryByText("Carregando apontamentos...")).not.toBeInTheDocument());

        const texto = document.body.textContent ?? "";

        // Ausência só é afirmada para a fonte que respondeu
        if (e === "erro" && p === "erro") {
          expect(screen.getByText("Não foi possível consultar agora")).toBeInTheDocument();
          expect(screen.getByRole("button", { name: "Tentar novamente" })).toBeInTheDocument();
          expect(texto).not.toMatch(/Nenhum/);
          return;
        }

        if (e === "vazio" && p === "vazio") {
          expect(screen.getByText("Nenhum registro encontrado nesta consulta")).toBeInTheDocument();
          expect(texto).toMatch(/STJ, TSE, TRF1 e TRF3/);
          return;
        }

        expect(texto).not.toMatch(/Não foi possível consultar agora/);

        if (e === "erro") {
          expect(texto).toMatch(/Não foi possível consultar os registros de ética agora/);
          expect(texto).not.toMatch(/registros? de ética e Justiça/);
        }
        if (e === "dados") expect(screen.getByText("Representação no Conselho de Ética.")).toBeInTheDocument();
        if (e === "vazio") expect(texto).toMatch(/0 registros de ética e Justiça/);

        if (p === "erro") {
          expect(texto).toMatch(/Não foi possível consultar o DataJud agora/);
          expect(texto).not.toMatch(/Nenhum processo com identidade confirmada/);
        }
        if (p === "dados") expect(screen.getByText("Inquérito")).toBeInTheDocument();
        if (p === "vazio") expect(texto).toMatch(/Nenhum processo com identidade confirmada/);

        // Falha parcial oferece tentar de novo só a parte que falhou
        expect(screen.queryAllByRole("button", { name: "Tentar novamente" })).toHaveLength(
          e === "erro" || p === "erro" ? 1 : 0,
        );
      });
    }
  }
});

describe("TabEtica: registro de carga em massa (ADR 008)", () => {
  it("mostra o selo e o aviso só no registro não conferido", async () => {
    etica.mockResolvedValue([
      { ...REGISTRO, descricao: "Registro em lote.", conferido: false },
      { ...REGISTRO, id: 2, descricao: "Registro conferido.", conferido: true },
      { ...REGISTRO, id: 3, descricao: "Resposta antiga, sem o campo." },
    ] as never);
    processos.mockResolvedValue([] as never);
    render(<TabEtica politicoId={1} />);

    const selo = await screen.findByText("Não conferido");
    expect(screen.getAllByText("Não conferido")).toHaveLength(1);
    expect(selo.querySelector("svg")).not.toBeNull(); // cor + ícone + palavra
    const cartao = screen.getByText("Registro em lote.").parentElement!;
    expect(cartao).toContainElement(selo);
    expect(cartao).toHaveTextContent("ainda não conferido na fonte");
  });
});

it("o resumo conta os casos concluídos", async () => {
  etica.mockResolvedValue([
    { ...REGISTRO, status: "concluido" }, { ...REGISTRO, id: 2, status: "encerrado_conselho" },
  ] as never);
  processos.mockResolvedValue([] as never);
  render(<TabEtica politicoId={1} />);
  expect(await screen.findByText(/registros de ética e Justiça/)).toHaveTextContent(
    "2 registros de ética e Justiça: 1 concluído, 1 encerrado no Conselho",
  );
});

it("sem decisão final achada, o cartão diz isso em vez de afirmar que o caso está em andamento", async () => {
  etica.mockResolvedValue([{ ...REGISTRO, status: "sem_desfecho" }] as never);
  processos.mockResolvedValue([] as never);
  render(<TabEtica politicoId={1} />);
  expect(await screen.findByText("Desfecho não localizado")).toBeInTheDocument();
  expect(screen.getByText(/Não encontramos a decisão final/)).toBeInTheDocument();
  expect(screen.getByText(/registro de ética e Justiça/)).toHaveTextContent("1 registro de ética e Justiça: 1 sem desfecho localizado");
  expect(screen.queryByText(/em andamento/i)).not.toBeInTheDocument();
});

describe("TabEtica: tentar de novo e troca de parlamentar", () => {
  it("tentar novamente refaz as consultas e mostra o resultado novo", async () => {
    etica.mockRejectedValueOnce(new Error("HTTP 502")).mockResolvedValue([REGISTRO] as never);
    processos.mockRejectedValueOnce(new Error("HTTP 502")).mockResolvedValue([] as never);
    render(<TabEtica politicoId={1} />);

    await userEvent.click(await screen.findByRole("button", { name: "Tentar novamente" }));

    expect(await screen.findByText("Representação no Conselho de Ética.")).toBeInTheDocument();
    expect(etica).toHaveBeenCalledTimes(2);
    expect(processos).toHaveBeenCalledTimes(2);
  });

  it("resposta atrasada do parlamentar anterior não aparece sob o novo", async () => {
    let soltarAntigo: (v: unknown) => void = () => {};
    etica.mockImplementation((id: number) =>
      id === 1
        ? (new Promise((r) => { soltarAntigo = r; }) as never)
        : (Promise.resolve([]) as never),
    );
    processos.mockResolvedValue([] as never);

    const { rerender } = render(<TabEtica politicoId={1} />);
    rerender(<TabEtica politicoId={2} />);
    await screen.findByText("Nenhum registro encontrado nesta consulta");

    await act(async () => { soltarAntigo([REGISTRO]); });

    expect(screen.queryByText("Representação no Conselho de Ética.")).not.toBeInTheDocument();
    expect(screen.getByText("Nenhum registro encontrado nesta consulta")).toBeInTheDocument();
  });

  it("mostra o papel da fonte ou o polo, nunca \"Réu\" presumido", async () => {
    etica.mockResolvedValue([] as never);
    processos.mockResolvedValue([PROCESSO, { ...PROCESSO, id: 8, papel: "Impetrado" }] as never);
    render(<TabEtica politicoId={1} />);
    expect(await screen.findByText("Polo passivo")).toBeInTheDocument();
    expect(screen.getByText("Impetrado")).toBeInTheDocument();
    expect(screen.queryByText(/réu/i)).not.toBeInTheDocument();
  });
});
