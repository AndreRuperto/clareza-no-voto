"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Search } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { FeedItem, type FeedEntry } from "@/components/feed-item";
import { EmptyState } from "@/components/empty-state";
import { FalhaConsulta } from "@/components/falha-consulta";
import { Skeleton } from "@/components/skeleton";
import { useAuth } from "@/lib/auth";
import { fetchFeed } from "@/lib/api";

const POR_PAGINA = 20;
const GRUPOS = ["Hoje", "Ontem", "Esta semana", "Antes"] as const;

function grupoDaData(dateStr: string): (typeof GRUPOS)[number] {
  const dias = Math.floor((Date.now() - new Date(dateStr + "T00:00:00").getTime()) / 86_400_000);
  if (dias <= 0) return "Hoje";
  if (dias === 1) return "Ontem";
  if (dias < 7) return "Esta semana";
  return "Antes";
}

function agrupar(items: FeedEntry[]) {
  const grupos = new Map<string, FeedEntry[]>(GRUPOS.map((g) => [g, []]));
  for (const item of items) grupos.get(grupoDaData(item.data))!.push(item);
  return [...grupos].filter(([, lista]) => lista.length > 0);
}

function ListaCarregando() {
  return (
    <ul aria-busy="true" aria-label="Carregando atividades" className="overflow-hidden rounded-xl border border-filete bg-folha">
      {Array.from({ length: 5 }).map((_, i) => (
        <li key={i} className="flex gap-3 border-b border-grafite-claro px-4 py-3.5 last:border-b-0">
          <Skeleton className="size-10 rounded-lg" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-4 w-40" />
            <Skeleton className="h-4 w-3/4" />
          </div>
        </li>
      ))}
    </ul>
  );
}

export default function FeedPage() {
  const { token, isAuthenticated, pronto } = useAuth();
  const router = useRouter();
  const [items, setItems] = useState<FeedEntry[]>([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(true);
  const [carregandoMais, setCarregandoMais] = useState(false);
  // Falha não é ausência: sem resposta da API não dá para dizer que a pessoa não segue ninguém
  const [erro, setErro] = useState(false);
  const [tentativa, setTentativa] = useState(0);

  // Só decide mandar para o login depois de ler a sessão guardada no navegador
  useEffect(() => {
    if (pronto && !isAuthenticated) router.push("/login");
  }, [pronto, isAuthenticated, router]);

  useEffect(() => {
    if (!token) return;
    fetchFeed(token, 1)
      .then((data: FeedEntry[]) => {
        setItems(data);
        setHasMore(data.length >= POR_PAGINA);
      })
      .catch(() => {
        setItems([]);
        setErro(true);
      })
      .finally(() => setLoading(false));
  }, [token, tentativa]);

  function tentarDeNovo() {
    setErro(false);
    setLoading(true);
    setTentativa((t) => t + 1);
  }

  async function loadMore() {
    if (!token) return;
    setCarregandoMais(true);
    try {
      const data: FeedEntry[] = await fetchFeed(token, page + 1);
      setItems((prev) => [...prev, ...data]);
      setPage(page + 1);
      setHasMore(data.length >= POR_PAGINA);
    } catch {
      setHasMore(false);
    } finally {
      setCarregandoMais(false);
    }
  }

  if (!isAuthenticated) return null;

  return (
    <>
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 pb-16 pt-8">
        <h1 className="text-[32px] font-extrabold leading-tight tracking-tight text-tinta sm:text-[40px]">
          Acompanhando
        </h1>
        <p className="mt-2 max-w-prose text-base text-tinta-2">
          O que fizeram por último os parlamentares que você segue: votações, gastos da cota e apontamentos de ética.
        </p>

        <div className="mt-8" aria-live="polite">
          {loading ? (
            <ListaCarregando />
          ) : erro ? (
            <FalhaConsulta
              texto="O feed não respondeu. Isso não quer dizer que você não acompanhe ninguém."
              onTentar={tentarDeNovo}
            />
          ) : items.length === 0 ? (
            <EmptyState
              icon={Search}
              title="Você ainda não acompanha ninguém"
              description="Abra a ficha de um parlamentar e toque em Seguir para ver aqui o que ele fizer."
              action={{ label: "Buscar parlamentares", href: "/busca" }}
            />
          ) : (
            <>
              {agrupar(items).map(([grupo, lista]) => (
                <section key={grupo} aria-labelledby={`grupo-${grupo}`} className="mb-6">
                  <h2 id={`grupo-${grupo}`} className="mb-2 flex items-baseline gap-2 text-lg font-bold text-tinta">
                    {grupo}
                    <span className="num text-sm font-normal text-tinta-2 [font-stretch:100%]">{lista.length}</span>
                  </h2>
                  <ul className="overflow-hidden rounded-xl border border-filete bg-folha">
                    {lista.map((item, i) => (
                      <FeedItem key={item.id ?? `${grupo}-${i}`} {...item} />
                    ))}
                  </ul>
                </section>
              ))}

              {hasMore && (
                <div className="flex justify-center pt-2">
                  <button
                    type="button"
                    onClick={loadMore}
                    disabled={carregandoMais}
                    className="min-h-11 rounded-lg border-[1.5px] border-tinta bg-folha px-5 text-sm font-semibold text-tinta hover:bg-papel disabled:opacity-60"
                  >
                    {carregandoMais ? "Carregando…" : "Carregar mais"}
                  </button>
                </div>
              )}
              <p className="mt-6 text-xs text-tinta-2">Fontes: Câmara dos Deputados e Senado Federal (dados abertos).</p>
            </>
          )}
        </div>
      </main>
      <Footer />
    </>
  );
}
