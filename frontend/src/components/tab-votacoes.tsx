"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { VotosBar, ResultadoBadge } from "@/components/votos-bar";
import { EmptyState } from "@/components/empty-state";
import { FalhaConsulta } from "@/components/falha-consulta";
import { consultar } from "@/lib/consulta";
import { fetchVotacoes, type Pagina } from "@/lib/api";
import { OQueFoiVotado, type ObjetoVotacao } from "@/components/o-que-foi-votado";
import { configDoVoto, parseDescricao, formatDate, tituloDaVotacao } from "@/lib/votacao-utils";
import { Vote, ChevronLeft, ChevronRight } from "lucide-react";

const PER_PAGE = 10;

interface Votacao extends Partial<ObjetoVotacao> {
  id: number;
  descricao: string;
  resumo_simples?: string;
  data: string;
  casa: string;
  resultado: string;
  voto?: string;
}

interface ResumoVotos {
  por_voto: { sim: number; nao: number; abstencao: number; outro: number };
}

export function TabVotacoes({ politicoId }: { politicoId: number }) {
  // Cada resposta guarda de quem e de que página ela é: nada de um contexto aparece sob outro
  const [resposta, setResposta] = useState<{ politicoId: number; page: number; dados: Pagina<Votacao, ResumoVotos> } | null>(null);
  const [page, setPage] = useState(1);
  const [tentativa, setTentativa] = useState(0);
  const chave = `${politicoId}:${page}:${tentativa}`;
  // Última consulta terminada e se falhou (só vale se for a desta chave)
  const [fim, setFim] = useState<{ chave: string; erro: boolean } | null>(null);
  const loading = fim?.chave !== chave;
  const erro = !loading && fim.erro;
  const tentarDeNovo = () => setTentativa((t) => t + 1);

  // Trocou de parlamentar: volta para a primeira página
  const [politicoAnterior, setPoliticoAnterior] = useState(politicoId);
  if (politicoAnterior !== politicoId) {
    setPoliticoAnterior(politicoId);
    setPage(1);
  }

  useEffect(() => {
    let ativo = true;
    const atual = `${politicoId}:${page}:${tentativa}`;
    consultar(fetchVotacoes(politicoId, page, PER_PAGE)).then((r) => {
      if (!ativo) return;
      if (r.ok) setResposta({ politicoId, page, dados: r.dados });
      setFim({ chave: atual, erro: !r.ok });
    });
    return () => { ativo = false; };
  }, [politicoId, page, tentativa]);

  // Resumo e total valem para o parlamentar inteiro; os cartões, só para a página em que vieram
  const pagina = resposta?.politicoId === politicoId ? resposta.dados : null;
  const cartoesDaPagina = pagina && resposta?.page === page && !loading;

  if (!pagina && erro)
    return (
      <FalhaConsulta
        texto="As votações deste parlamentar não carregaram. Isso não quer dizer que ele não tenha votado."
        onTentar={tentarDeNovo}
      />
    );

  if (!pagina)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando votações...
      </div>
    );

  if (pagina.total === 0)
    return (
      <EmptyState
        icon={Vote}
        title="Nenhuma votação registrada"
        description="Ainda não há votações registradas para este político."
      />
    );

  // Contagem de todos os registros (vem do servidor), não só da página; "outro" é o que não é sim, não nem abstenção
  const voteCounts = pagina.resumo.por_voto;
  const totalVotos = pagina.total;
  const data = cartoesDaPagina ? pagina.itens : [];

  return (
    <div className="space-y-4">
      {/* Summary bar */}
      <div className="rounded-xl border border-muted/40 bg-card p-4">
        <p className="text-sm font-medium text-muted-foreground mb-2">
          <span className="text-lg font-bold text-foreground tabular-nums">{totalVotos}</span>{" "}
          {totalVotos === 1 ? "registro" : "registros"} no total
        </p>
        <div className="flex h-2.5 rounded-full overflow-hidden bg-muted/30">
          {voteCounts.sim > 0 && (
            <div
              className="bg-azul-doc transition-all duration-700"
              style={{ width: `${(voteCounts.sim / totalVotos) * 100}%` }}
            />
          )}
          {voteCounts.abstencao > 0 && (
            <div
              className="bg-muted-foreground transition-all duration-700"
              style={{ width: `${(voteCounts.abstencao / totalVotos) * 100}%` }}
            />
          )}
          {voteCounts.nao > 0 && (
            <div
              className="bg-tijolo transition-all duration-700"
              style={{ width: `${(voteCounts.nao / totalVotos) * 100}%` }}
            />
          )}
          {voteCounts.outro > 0 && (
            <div
              className="bg-muted-foreground/60 transition-all duration-700"
              style={{ width: `${(voteCounts.outro / totalVotos) * 100}%` }}
            />
          )}
        </div>
        <ul aria-label="Resumo dos registros" className="flex flex-wrap gap-x-4 gap-y-1 mt-2 text-xs text-muted-foreground">
          <li className="inline-flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-azul-doc" /> Sim: {voteCounts.sim}
          </li>
          <li className="inline-flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-tijolo" /> Não: {voteCounts.nao}
          </li>
          {voteCounts.abstencao > 0 && (
            <li className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-muted-foreground" /> Abstenção: {voteCounts.abstencao}
            </li>
          )}
          {voteCounts.outro > 0 && (
            <li className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-muted-foreground/60" /> Outros: {voteCounts.outro}
            </li>
          )}
        </ul>
        {voteCounts.outro > 0 && (
          <p className="mt-2 text-xs text-muted-foreground">
            &quot;Outros&quot; inclui voto secreto, presença sem voto, ausência, licença e missão oficial.
          </p>
        )}
      </div>

      {!cartoesDaPagina &&
        (erro ? (
          <FalhaConsulta
            titulo={`Não foi possível carregar a página ${page} agora`}
            texto="Os votos desta página não vieram. As outras páginas continuam disponíveis."
            onTentar={tentarDeNovo}
          />
        ) : (
          <div aria-busy="true" className="py-12 text-center text-muted-foreground animate-pulse-soft">
            Carregando votações...
          </div>
        ))}

      {/* Votacao cards (paginated) */}
      {data.map((v) => {
        const config = configDoVoto(v.voto);
        const Icon = config?.icon;
        const { titulo, votos } = parseDescricao(v.descricao || "");
        const tituloCartao = tituloDaVotacao(v.resumo_simples, v.em_votacao) ?? titulo;

        return (
          <div
            key={v.id}
            className={`border border-filete rounded-xl p-4 bg-card`}
          >
            {/* Header: description + date badge */}
            <div className="flex items-start justify-between gap-3">
              <p className="font-semibold text-foreground leading-snug flex-1 min-w-0">
                {tituloCartao}
              </p>
              <span className="shrink-0 text-xs font-medium text-muted-foreground bg-muted/50 px-2 py-0.5 rounded-full tabular-nums">
                {formatDate(v.data)}
              </span>
            </div>

            <OQueFoiVotado votacao={v} />

            {/* Vote badge */}
            <div className="flex items-center gap-2 mt-2">
              {config && (
                <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${config.color}`}>
                  {Icon && <Icon className="w-3.5 h-3.5" />}
                  {config.label}
                </span>
              )}
              <ResultadoBadge resultado={votos.resultado} />
            </div>

            {/* Votos bar */}
            <div className="mt-3">
              <VotosBar votos={votos} />
            </div>

            {/* Footer */}
            <div className="flex items-center gap-2 mt-3 pt-2 border-t border-muted/30 text-xs text-muted-foreground">
              <Badge variant="outline" className="text-xs font-normal">
                {v.casa === "camara" ? "Câmara" : "Senado"}
              </Badge>
            </div>
          </div>
        );
      })}

      {/* Pagination */}
      {totalVotos > PER_PAGE && (() => {
        const totalPages = Math.ceil(totalVotos / PER_PAGE);
        return (
          <div className="flex items-center justify-center gap-2 pt-4">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1 || loading}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium border border-muted/40 hover:bg-muted/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft className="w-4 h-4" />
              Anterior
            </button>
            <span className="text-sm text-muted-foreground tabular-nums px-3">
              {page} de {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages || loading}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium border border-muted/40 hover:bg-muted/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              Próximo
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        );
      })()}
    </div>
  );
}
