"use client";

import { useEffect, useState, useCallback } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchNoticias } from "@/lib/api";
import { Newspaper, ExternalLink } from "lucide-react";

function stripHtml(html: string): string {
  return html
    .replace(/<[^>]*>/g, "")
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/\s+/g, " ")
    .trim();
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

export function TabNoticias({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Noticia[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);

  useEffect(() => {
    setLoading(true);
    setData([]);
    setPage(1);
    setHasMore(true);
    fetchNoticias(politicoId, 1)
      .then((items: Noticia[]) => {
        setData(items);
        if (items.length < 20) setHasMore(false);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [politicoId]);

  const loadMore = useCallback(async () => {
    if (loadingMore || !hasMore) return;
    setLoadingMore(true);
    const nextPage = page + 1;
    try {
      const items: Noticia[] = await fetchNoticias(politicoId, nextPage);
      setData((prev) => [...prev, ...items]);
      setPage(nextPage);
      if (items.length < 20) setHasMore(false);
    } catch {
      // ignore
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

  if (data.length === 0)
    return (
      <EmptyState
        icon={Newspaper}
        title="Nenhuma notícia encontrada"
        description="Ainda não há notícias registradas para este político."
      />
    );

  return (
    <div className="animate-fade-in">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {data.map((n, i) => {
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
          className="flex flex-col border border-l-4 border-l-civic-blue rounded-xl p-4 bg-card card-hover animate-fade-in-up group"
          style={{ animationDelay: `${Math.min(i * 50, 400)}ms` }}
        >
          {/* Title */}
          <h3 className="font-semibold text-sm text-foreground leading-snug group-hover:text-civic-blue transition-colors">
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
            <span className="ml-auto inline-flex items-center gap-1 text-civic-blue opacity-0 group-hover:opacity-100 transition-opacity">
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
          <button
            onClick={(e) => {
              e.preventDefault();
              loadMore();
            }}
            disabled={loadingMore}
            className="px-6 py-2 text-sm font-medium border border-civic-blue/20 text-civic-blue rounded-full hover:bg-civic-blue-muted/50 transition-colors disabled:opacity-50"
          >
            {loadingMore ? "Carregando..." : "Carregar mais"}
          </button>
        </div>
      )}
    </div>
  );
}
