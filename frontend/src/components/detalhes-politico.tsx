"use client";

import { useEffect, useId, useState, type ComponentType } from "react";
import {
  Banknote,
  Calendar,
  ChevronDown,
  Landmark,
  Newspaper,
  Receipt,
  Scale,
  ScrollText,
  Vote,
  type LucideIcon,
} from "lucide-react";
import { fetchPromessas } from "@/lib/api";
import { TabVotacoes } from "@/components/tab-votacoes";
import { TabNoticias } from "@/components/tab-noticias";
import { TabGastos } from "@/components/tab-gastos";
import { TabPresenca } from "@/components/tab-presenca";
import { TabPromessas } from "@/components/tab-promessas";
import { TabFinanciamento } from "@/components/tab-financiamento";
import { TabImpacto } from "@/components/tab-impacto";
import { TabEtica } from "@/components/tab-etica";

interface Secao {
  chave: string;
  titulo: string;
  descricao: string;
  Icone: LucideIcon;
  Conteudo: ComponentType<{ politicoId: number; nome?: string }>;
  /** Também aparece para vereadores (só há dados de campanha, atuação e ética). */
  vereador?: boolean;
}

const SECOES: Secao[] = [
  { chave: "votacoes", titulo: "Votações", descricao: "Como votou em cada votação nominal do plenário.", Icone: Vote, Conteudo: TabVotacoes },
  { chave: "gastos", titulo: "Despesas da cota", descricao: "Cada nota paga com a cota parlamentar, com as fora do padrão marcadas.", Icone: Receipt, Conteudo: TabGastos },
  { chave: "presenca", titulo: "Presença dia a dia", descricao: "Sessões do plenário em que esteve ou faltou.", Icone: Calendar, Conteudo: TabPresenca },
  { chave: "impacto", titulo: "Emendas e atuação", descricao: "Planos de emendas Pix, projetos e números do mandato.", Icone: Landmark, Conteudo: TabImpacto, vereador: true },
  { chave: "financiamento", titulo: "Campanha", descricao: "Receitas e despesas declaradas ao TSE.", Icone: Banknote, Conteudo: TabFinanciamento, vereador: true },
  { chave: "etica", titulo: "Ética e processos", descricao: "Conselho de Ética e processos com identidade confirmada no DataJud. Processo não é condenação.", Icone: Scale, Conteudo: TabEtica, vereador: true },
  { chave: "noticias", titulo: "Notícias", descricao: "O que saiu na imprensa recentemente.", Icone: Newspaper, Conteudo: TabNoticias },
  { chave: "promessas", titulo: "Promessas", descricao: "Promessas de campanha e como estão.", Icone: ScrollText, Conteudo: TabPromessas },
];

function ItemDetalhe({ secao, politicoId, nome, inicial }: { secao: Secao; politicoId: number; nome?: string; inicial: boolean }) {
  const [aberto, setAberto] = useState(inicial);
  // Depois de aberta uma vez, a seção fica montada: fechar e abrir não busca os dados de novo
  const [montado, setMontado] = useState(inicial);
  const idPainel = useId();
  const { Icone, Conteudo } = secao;

  function alternar() {
    setAberto((a) => !a);
    setMontado(true);
  }

  return (
    <li id={`secao-${secao.chave}`} className="border-b border-filete last:border-b-0">
      <h3 className="m-0 font-sans text-base [font-stretch:100%]">
        <button
          type="button"
          aria-expanded={aberto}
          aria-controls={idPainel}
          onClick={alternar}
          className="flex w-full items-center gap-3 px-4 py-3.5 text-left hover:bg-papel sm:px-5"
        >
          <Icone aria-hidden className="size-[22px] shrink-0 text-tinta" strokeWidth={1.75} />
          <span className="flex min-w-0 flex-1 flex-col">
            <span className="text-[15px] font-semibold text-tinta">{secao.titulo}</span>
            <span className="text-[13px] leading-snug text-tinta-2">{secao.descricao}</span>
          </span>
          <ChevronDown
            aria-hidden
            className={`size-5 shrink-0 text-tinta-2 transition-transform duration-[var(--dur-medio)] ${aberto ? "rotate-180" : ""}`}
          />
        </button>
      </h3>
      {montado && (
        <div id={idPainel} hidden={!aberto} className="border-t border-grafite-claro bg-papel/60 px-4 py-5 sm:px-5">
          {/* A key remonta a seção ao trocar de político: ela recomeça em "carregando", sem os dados do anterior */}
          <Conteudo key={politicoId} politicoId={politicoId} nome={nome} />
        </div>
      )}
    </li>
  );
}

export function DetalhesPolitico({ politicoId, vereador, nome }: { politicoId: number; vereador: boolean; nome?: string }) {
  // Promessas só aparecem quando existem: a maioria dos parlamentares não tem nenhuma cadastrada
  const [temPromessas, setTemPromessas] = useState(false);
  useEffect(() => {
    if (vereador) return;
    let vivo = true;
    fetchPromessas(politicoId)
      .then((r: unknown[]) => vivo && setTemPromessas(Array.isArray(r) && r.length > 0))
      // Sem resposta não dá para dizer que não há promessas: a seção aparece e avisa da falha ao abrir
      .catch(() => vivo && setTemPromessas(true));
    return () => {
      vivo = false;
    };
  }, [politicoId, vereador]);

  const secoes = SECOES.filter((s) => (vereador ? s.vereador : true)).filter(
    (s) => s.chave !== "promessas" || temPromessas,
  );

  return (
    <section aria-labelledby="detalhes-titulo" className="mt-8">
      <h2 id="detalhes-titulo" className="text-2xl font-extrabold tracking-tight text-tinta">
        Detalhes
      </h2>
      <p className="mt-1 text-base text-tinta-2">Os registros que formam os números acima, um por um.</p>
      <ul className="mt-3 overflow-hidden rounded-xl border border-filete bg-folha">
        {secoes.map((s) => (
          <ItemDetalhe
            key={s.chave}
            secao={s}
            politicoId={politicoId}
            nome={nome}
            // Vereador só tem estas seções: abre a campanha, que costuma ser o dado mais completo
            inicial={vereador && s.chave === "financiamento"}
          />
        ))}
      </ul>
    </section>
  );
}
