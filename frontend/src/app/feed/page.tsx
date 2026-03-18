"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Search } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { FeedItem } from "@/components/feed-item";
import { EmptyState } from "@/components/empty-state";
import { Skeleton } from "@/components/skeleton";
import { useAuth } from "@/lib/auth";
import { fetchFeed } from "@/lib/api";

interface FeedEntry {
  id?: number;
  tipo: string;
  data: string;
  politico_nome: string;
  politico_id: number;
  valor: string;
  descricao: string | null;
  casa: string;
}

function getDateGroup(dateStr: string): string {
  const d = new Date(dateStr + "T00:00:00");
  const now = new Date();
  const diffMs = now.getTime() - d.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
  if (diffDays === 0) return "Hoje";
  if (diffDays === 1) return "Ontem";
  if (diffDays < 7) return "Esta semana";
  return "Anteriores";
}

function groupItems(items: FeedEntry[]): Map<string, FeedEntry[]> {
  const groups = new Map<string, FeedEntry[]>();
  const order = ["Hoje", "Ontem", "Esta semana", "Anteriores"];
  for (const key of order) groups.set(key, []);
  for (const item of items) {
    const group = getDateGroup(item.data);
    const list = groups.get(group) || [];
    list.push(item);
    groups.set(group, list);
  }
  // Remove empty groups
  for (const [key, val] of groups) {
    if (val.length === 0) groups.delete(key);
  }
  return groups;
}

function SkeletonFeedItem() {
  return (
    <div className="flex gap-4">
      <div className="flex flex-col items-center shrink-0">
        <Skeleton className="w-3 h-3 rounded-full mt-1.5" />
        <Skeleton className="w-px flex-1 mt-1" />
      </div>
      <div className="flex-1 rounded-xl ring-1 ring-border p-4 mb-4 space-y-3">
        <div className="flex items-center gap-3">
          <Skeleton className="w-8 h-8 rounded-full" />
          <Skeleton className="h-4 w-32" />
          <Skeleton className="h-3 w-16 ml-auto" />
        </div>
        <Skeleton className="h-4 w-3/4" />
        <Skeleton className="h-4 w-1/2" />
      </div>
    </div>
  );
}

export default function FeedPage() {
  const { token, isAuthenticated } = useAuth();
  const router = useRouter();
  const [items, setItems] = useState<FeedEntry[]>([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
    }
  }, [isAuthenticated, router]);

  useEffect(() => {
    if (token) {
      setLoading(true);
      fetchFeed(token, 1)
        .then((data: FeedEntry[]) => {
          setItems(data);
          setHasMore(data.length >= 20);
          setLoading(false);
        })
        .catch(() => {
          setItems([]);
          setLoading(false);
        });
    }
  }, [token]);

  async function loadMore() {
    if (!token) return;
    const nextPage = page + 1;
    try {
      const data: FeedEntry[] = await fetchFeed(token, nextPage);
      setItems((prev) => [...prev, ...data]);
      setPage(nextPage);
      setHasMore(data.length >= 20);
    } catch {
      setHasMore(false);
    }
  }

  if (!isAuthenticated) return null;

  const grouped = groupItems(items);

  return (
    <>
      <Navbar />
      <main className="max-w-3xl mx-auto py-8 px-4">
        {/* Header */}
        <div className="animate-fade-in mb-8">
          <h1 className="text-3xl font-bold text-foreground tracking-tight">
            Seu Feed
          </h1>
          <p className="text-muted-foreground mt-1">
            Acompanhe seus políticos
          </p>
        </div>

        {/* Content */}
        {loading ? (
          <div className="space-y-2">
            <SkeletonFeedItem />
            <SkeletonFeedItem />
            <SkeletonFeedItem />
            <SkeletonFeedItem />
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            icon={Search}
            title="Você não segue nenhum político ainda"
            description="Busque e siga políticos para ver suas atividades aqui."
            action={{ label: "Buscar políticos", href: "/busca" }}
          />
        ) : (
          <div>
            {Array.from(grouped.entries()).map(([groupLabel, groupItems]) => (
              <div key={groupLabel} className="animate-fade-in">
                {/* Date group header */}
                <div className="flex items-center gap-3 mb-4 mt-6 first:mt-0">
                  <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    {groupLabel}
                  </span>
                  <div className="flex-1 h-px bg-border" />
                </div>

                {/* Timeline items */}
                {groupItems.map((item, i) => (
                  <FeedItem
                    key={item.id ?? `${groupLabel}-${i}`}
                    tipo={item.tipo}
                    data={item.data}
                    politico_nome={item.politico_nome}
                    politico_id={item.politico_id}
                    valor={item.valor}
                    descricao={item.descricao}
                    casa={item.casa}
                  />
                ))}
              </div>
            ))}

            {/* Load more */}
            {hasMore && (
              <div className="flex justify-center pt-6">
                <button
                  onClick={loadMore}
                  className="px-6 py-2.5 text-sm font-medium rounded-lg border border-border text-civic-blue hover:bg-civic-blue-muted transition-colors"
                >
                  Carregar mais
                </button>
              </div>
            )}
          </div>
        )}
      </main>
    </>
  );
}
