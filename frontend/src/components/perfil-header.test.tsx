import { render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { PerfilHeader } from "./perfil-header";
import { fetchEtica } from "@/lib/api";

vi.mock("@/lib/auth", () => ({ useAuth: () => ({ token: null }) }));
vi.mock("@/lib/api", () => ({
  fetchEtica: vi.fn(),
  fetchRedesSociais: vi.fn(() => Promise.resolve([])),
  checkSeguindo: vi.fn(),
  seguirPolitico: vi.fn(),
  deixarDeSeguir: vi.fn(),
}));

const etica = vi.mocked(fetchEtica);
const POLITICO = {
  id: 1, nome: "Fulana de Tal", partido: "ABC", estado: "SP", municipio: null, cargo_atual: "deputado", foto_url: null,
};
const registros = (...status: string[]) =>
  etica.mockResolvedValue(status.map((s, i) => ({ id: i + 1, status: s })) as never);

beforeEach(() => etica.mockReset());

it("caso decidido sem condenação continua no topo, sem virar condenação nem andamento", async () => {
  registros("concluido", "encerrado_conselho");
  render(<PerfilHeader politico={POLITICO} />);
  expect(await screen.findByText("1 caso de ética concluído")).toBeInTheDocument();
  expect(screen.queryByText(/condenaç|em andamento/)).not.toBeInTheDocument();
});

it("caso sem desfecho localizado aparece no topo sem virar andamento", async () => {
  registros("sem_desfecho");
  render(<PerfilHeader politico={POLITICO} />);
  expect(await screen.findByText("1 caso sem desfecho localizado")).toBeInTheDocument();
  expect(screen.queryByText(/condenaç|em andamento/)).not.toBeInTheDocument();
});

it("registro de carga em massa conta no topo com o aviso de não conferido ao lado", async () => {
  etica.mockResolvedValue([
    { id: 1, status: "condenado", conferido: false },
    { id: 2, status: "em_andamento", conferido: true },
    { id: 3, status: "arquivado", conferido: false }, // arquivado não aparece no topo: não entra na conta
  ] as never);
  render(<PerfilHeader politico={POLITICO} />);
  expect(await screen.findByText("1 condenação registrada")).toBeInTheDocument();
  expect(screen.getByText("1 não conferido na fonte")).toBeInTheDocument();
});

it("sem registro de carga em massa, o aviso de não conferido não aparece", async () => {
  etica.mockResolvedValue([{ id: 1, status: "condenado", conferido: true }, { id: 2, status: "em_andamento" }] as never);
  render(<PerfilHeader politico={POLITICO} />);
  expect(await screen.findByText("1 condenação registrada")).toBeInTheDocument();
  expect(screen.queryByText(/não conferid/)).not.toBeInTheDocument();
});

it("só representações encerradas no Conselho ou arquivadas não geram selo no topo", async () => {
  registros("encerrado_conselho", "arquivado");
  render(<PerfilHeader politico={POLITICO} />);
  await vi.waitFor(() => expect(etica).toHaveBeenCalled());
  expect(screen.queryByText(/concluído|em andamento|condenaç/)).not.toBeInTheDocument();
});
