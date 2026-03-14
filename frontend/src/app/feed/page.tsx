"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { FeedItem } from "@/components/feed-item";
import { Navbar } from "@/components/navbar";
import { useAuth } from "@/lib/auth";
import { fetchFeed } from "@/lib/api";

interface FeedEntry {
  data: string;
  politico_nome: string;
  politico_id: number;
  valor: string;
  descricao: string | null;
}

export default function FeedPage() {
  const { token, isAuthenticated } = useAuth();
  const router = useRouter();
  const [items, setItems] = useState<FeedEntry[]>([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
    }
  }, [isAuthenticated, router]);

  useEffect(() => {
    if (token) {
      fetchFeed(token, page)
        .then((data) => {
          if (data.length === 0) setHasMore(false);
          setItems((prev) => (page === 1 ? data : [...prev, ...data]));
        })
        .catch(() => {});
    }
  }, [token, page]);

  if (!isAuthenticated) return null;

  return (
    <>
      <Navbar />
      <div className="max-w-2xl mx-auto py-8 px-4">
        <h1 className="text-3xl font-bold mb-6">Feed de Atividades</h1>
        {items.length === 0 ? (
          <p className="text-gray-400 text-center py-8">
            Siga politicos para ver atividades aqui.
          </p>
        ) : (
          <div className="space-y-3">
            {items.map((item, i) => (
              <FeedItem key={i} {...item} />
            ))}
          </div>
        )}
        {hasMore && items.length > 0 && (
          <div className="text-center mt-6">
            <Button variant="outline" onClick={() => setPage((p) => p + 1)}>
              Carregar mais
            </Button>
          </div>
        )}
      </div>
    </>
  );
}
