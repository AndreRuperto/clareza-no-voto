"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { FeedItem } from "@/components/feed-item";
import { Navbar } from "@/components/navbar";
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

  return (
    <>
      <Navbar />
      <div className="max-w-3xl mx-auto py-8 px-4">
        <h1 className="text-3xl font-bold mb-6">Feed de Atividades</h1>

        {loading ? (
          <p className="text-gray-400 text-center py-8">Carregando...</p>
        ) : items.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-gray-500 mb-4">
              Você não segue nenhum político ainda.
            </p>
            <Link href="/dashboard">
              <Button>Explorar políticos no Dashboard</Button>
            </Link>
          </div>
        ) : (
          <div className="space-y-4">
            {items.map((item, i) => (
              <FeedItem
                key={item.id ?? i}
                tipo={item.tipo}
                data={item.data}
                politico_nome={item.politico_nome}
                politico_id={item.politico_id}
                valor={item.valor}
                descricao={item.descricao}
                casa={item.casa}
              />
            ))}

            {hasMore && (
              <div className="flex justify-center pt-4">
                <Button variant="outline" onClick={loadMore}>
                  Carregar mais
                </Button>
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}
