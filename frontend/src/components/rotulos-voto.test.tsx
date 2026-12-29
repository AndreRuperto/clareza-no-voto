import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { TabVotacoes } from "./tab-votacoes";
import { FeedItem } from "./feed-item";
import { fetchVotacoes } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchVotacoes: vi.fn() }));

afterEach(cleanup);

/**
 * O que os workers gravam em votos_politicos.voto -> o que o leitor tem de ler.
 * Senado: saídas de _normalize_voto; sigla fora do mapa entra em minúsculas e cortada em 20 letras.
 * Significados: https://legis.senado.leg.br/dadosabertos/plenario/lista/tiposComparecimento
 * Câmara: tipoVoto em minúsculas ("Artigo 17" é o artigo do regimento sobre quem preside).
 */
const GRAVADOS: [string, string][] = [
  // Senado, traduzidos pelo worker
  ["sim", "Votou SIM"], ["nao", "Votou NÃO"], ["abstencao", "Abstenção"], ["obstrucao", "Obstrução"],
  ["ausente", "Ausente"], ["presente_nao_votou", "Presente, não votou"], ["ausente_missao", "Em missão oficial"],
  ["ausente_atividade", "Em atividade parlamentar"], ["licenca", "Licença particular"],
  // Senado, vistos na API e gravados como vêm
  ["votou", "Votou (voto secreto)"], ["ls", "Licença saúde"], ["lap", "Licença paternidade ou adotante"],
  ["na", "Não votou, motivo não informado"], ["presidente (art. 51 ", "Presidiu a sessão"],
  // Câmara
  ["não", "Votou NÃO"], ["abstenção", "Abstenção"], ["obstrução", "Obstrução"], ["artigo 17", "Presidiu a sessão"],
];

// As demais siglas da tabela oficial do Senado, que o worker gravaria sem traduzir
const OUTRAS_SIGLAS = (
  "afo aus cas dis dj ep epr fal gr il imp l1 l2 l3 l4 l5 l6 l7 la laf lc lcs leg lg lga ll ln lpa lsp " +
  "mer nh nr ob p-od per pr ps psf ren rep ret rr sf si ter vo vs"
).split(" ");

async function naAba(voto: string) {
  vi.mocked(fetchVotacoes).mockResolvedValue({
    itens: [{ id: 1, descricao: "Matéria X", resumo_simples: "Matéria X", data: "2026-05-01", casa: "senado", resultado: "aprovado", voto }],
    total: 1,
    resumo: { por_voto: { sim: 0, nao: 0, abstencao: 0, outro: 1 } },
  } as never);
  render(<TabVotacoes politicoId={1} />);
  await screen.findByText("Matéria X");
}

function noFeed(voto: string) {
  render(<FeedItem tipo="votacao" data="2026-05-01" politico_nome="Fulana" politico_id={1} valor={voto} descricao="Matéria X" casa="senado" />);
}

const TELAS = [["aba Votações", naAba], ["feed", noFeed]] as const;

describe.each(TELAS)("rótulo do voto: %s", (_, mostrar) => {
  it.each(GRAVADOS)("'%s' aparece como '%s'", async (voto, rotulo) => {
    await mostrar(voto);
    expect(screen.getByText(rotulo)).toBeInTheDocument();
    if (voto !== rotulo.toLowerCase()) expect(screen.queryByText(voto.trim())).not.toBeInTheDocument();
  });

  it.each(OUTRAS_SIGLAS)("sigla '%s' não aparece crua nem como desconhecida", async (voto) => {
    await mostrar(voto);
    expect(screen.queryByText(voto)).not.toBeInTheDocument();
    expect(screen.queryByText("Outro registro")).not.toBeInTheDocument();
  });

  it.each(["codigo_novo", "constructor"])("valor desconhecido '%s' vira texto legível", async (voto) => {
    await mostrar(voto);
    expect(screen.getByText("Outro registro")).toBeInTheDocument();
    expect(screen.queryByText(voto)).not.toBeInTheDocument();
  });
});
