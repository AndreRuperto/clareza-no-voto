"use client";

import { useEffect, useState, useCallback } from "react";
import { EmptyState } from "@/components/empty-state";
import { FalhaConsulta } from "@/components/falha-consulta";
import { fetchNoticias } from "@/lib/api";
import { consultar } from "@/lib/consulta";
import { Newspaper, ExternalLink } from "lucide-react";

/**
 * O Google Notícias manda a descrição com o HTML já codificado (&lt;a href…).
 * Decodifica primeiro e só depois tira as tags; repete para o caso de codificação dupla.
 */
export function stripHtml(html: string): string {
  let texto = html;
  for (let i = 0; i < 3; i++) {
    const antes = texto;
    texto = texto
      .replace(/&nbsp;/g, " ")
      .replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">")
      .replace(/&quot;/g, '"')
      .replace(/&#39;/g, "'")
      .replace(/&amp;/g, "&")
      .replace(/<[^>]*>/g, " ");
    if (texto === antes) break;
  }
  return texto.replace(/\s+/g, " ").trim();
}

const semAcento = (t: string) => t.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

/** A notícia cita o parlamentar se trouxer o sobrenome (ou o nome inteiro) no título ou no resumo. */
function citaNome(texto: string, nome: string): boolean {
  const t = semAcento(texto);
  const partes = semAcento(nome).split(/\s+/).filter((p) => p.length >= 3);
  if (partes.length === 0) return true;
  const sobrenome = partes[partes.length - 1];
  return t.includes(semAcento(nome)) || t.split(/[^a-z0-9]+/).includes(sobrenome);
}

function cleanTitle(title: string, fonte: string | null): string {
  // Google News appends " - Source Name" to titles
  if (fonte && title.endsWith(` - ${fonte}`)) {
    return title.slice(0, -(` - ${fonte}`).length);
  }
  // Fallback: remove last " - Something"
  const dashIdx = title.lastIndexOf(" - ");
  if (dashIdx > title.length * 0.5) {
    return title.slice(0, dashIdx);
  }
  return title;
}

interface Noticia {
  id: number;
  titulo: string;
  descricao: string | null;
  fonte: string | null;
  url: string;
  data_publicacao: string | null;
}

function formatRelativeDate(dateStr: string): string {
  const date = new Date(dateStr + "T00:00:00");
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffDays === 0) return "Hoje";
  if (diffDays === 1) return "Ontem";
  if (diffDays < 7) return `Há ${diffDays} dias`;
  if (diffDays < 30) return `Há ${Math.floor(diffDays / 7)} semana${Math.floor(diffDays / 7) > 1 ? "s" : ""}`;
  return date.toLocaleDateString("pt-BR", { day: "2-digit", month: "short", year: "numeric" });
}

export function TabNoticias({ politicoId, nome }: { politicoId: number; nome?: string }) {
  const [data, setData] = useState<Noticia[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [todas, setTodas] = useState(false);
  const [falhou, setFalhou] = useState(false);
  const [falhouMais, setFalhouMais] = useState(false);
  const [tentativa, setTentativa] = useState(0);

  useEffect(() => {
    let ativo = true;
    consultar<Noticia[]>(fetchNoticias(politicoId, 1)).then((r) => {
      if (!ativo) return;
      setFalhou(!r.ok);
      if (r.ok) {
        setData(r.dados);
        setHasMore(r.dados.length >= 20);
      }
      setLoading(false);
    });
    return () => { ativo = false; };
  }, [politicoId, tentativa]);

  const loadMore = useCallback(async () => {
    if (loadingMore || !hasMore) return;
    setLoadingMore(true);
    setFalhouMais(false);
    const nextPage = page + 1;
    try {
      const items: Noticia[] = await fetchNoticias(politicoId, nextPage);
      setData((prev) => [...prev, ...items]);
      setPage(nextPage);
      if (items.length < 20) setHasMore(false);
    } catch {
      setFalhouMais(true);
    } finally {
      setLoadingMore(false);
    }
  }, [politicoId, page, loadingMore, hasMore]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando notícias...
      </div>
    );

  if (falhou)
    return (
      <FalhaConsulta
        texto="As notícias não responderam. Isso não quer dizer que não haja nenhuma."
        onTentar={() => {
          setLoading(true);
          setTentativa((t) => t + 1);
        }}
      />
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={Newspaper}
        title="Nenhuma notícia encontrada"
        description="Ainda não há notícias registradas para este político."
      />
    );

  // A busca do Google traz notícias de outros políticos que só citam o partido ou o tema.
  // Por padrão ficam só as que citam o nome; se nenhuma citar, mostra todas.
  const citam = nome ? data.filter((n) => citaNome(`${n.titulo} ${n.descricao ?? ""}`, nome)) : data;
  const filtrar = !!nome && !todas && citam.length > 0 && citam.length < data.length;
  const lista = filtrar ? citam : data;

  return (
    <div>
      {nome && citam.length > 0 && citam.length < data.length && (
        <div className="mb-4 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
          <span>
            <span className="font-semibold text-foreground tabular-nums">{citam.length}</span> de{" "}
            <span className="tabular-nums">{data.length}</span> notícias carregadas citam {nome}.
          </span>
          <button
            type="button"
            onClick={() => setTodas((v) => !v)}
            className="min-h-9 font-semibold text-azul-doc underline-offset-4 hover:underline"
          >
            {todas ? `Mostrar só as que citam ${nome}` : "Mostrar todas da busca"}
          </button>
        </div>
      )}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {lista.map((n) => {
        const title = cleanTitle(n.titulo, n.fonte);
        const desc = n.descricao ? stripHtml(n.descricao) : "";
        // Hide description if it's essentially the same as the title
        const showDesc = desc && !title.startsWith(desc.slice(0, 40));

        return (
        <a
          key={n.id}
          href={n.url}
          target="_blank"
          rel="noopener noreferrer"
          className="flex flex-col border border-filete  rounded-xl p-4 bg-card card-hover group"
        >
          {/* Title */}
          <h3 className="font-semibold text-sm text-foreground leading-snug group-hover:text-tinta transition-colors">
            {title}
          </h3>

          {/* Description snippet */}
          {showDesc && (
            <p className="text-xs text-muted-foreground mt-1.5 line-clamp-2 leading-relaxed">
              {desc}
            </p>
          )}

          {/* Footer: source + date */}
          <div className="flex items-center gap-3 mt-auto pt-3 border-t border-muted/30 text-xs text-muted-foreground">
            {n.fonte && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-muted/50 font-medium">
                <Newspaper className="w-3 h-3" />
                {n.fonte}
              </span>
            )}
            {n.data_publicacao && (
              <span className="tabular-nums">
                {formatRelativeDate(n.data_publicacao)}
              </span>
            )}
            <span className="ml-auto inline-flex items-center gap-1 text-tinta opacity-0 group-hover:opacity-100 transition-opacity">
              <ExternalLink className="w-3 h-3" />
              Ler
            </span>
          </div>
        </a>
        );
      })}
      </div>

      {/* Load more */}
      {hasMore && (
        <div className="text-center pt-4">
          {falhouMais && (
            <p role="status" className="mb-3 text-sm text-tinta">
              Não foi possível carregar mais notícias agora. Tente de novo.
            </p>
          )}
          <button
            onClick={(e) => {
              e.preventDefault();
              loadMore();
            }}
            disabled={loadingMore}
            className="px-6 py-2 text-sm font-medium border border-tinta/20 text-tinta rounded-full hover:bg-azul-doc-claro/50 transition-colors disabled:opacity-50"
          >
            {loadingMore ? "Carregando..." : "Carregar mais"}
          </button>
        </div>
      )}
    </div>
  );
}
