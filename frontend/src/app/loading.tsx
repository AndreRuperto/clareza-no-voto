import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { Skeleton } from "@/components/skeleton";

// Estado de carregamento de todas as rotas: aparece enquanto a próxima página é carregada.
// Cada página ainda mostra o próprio esqueleto enquanto busca os dados na API.
export default function Carregando() {
  return (
    <div className="flex min-h-screen flex-col bg-papel">
      <Navbar />
      <main
        aria-busy="true"
        aria-label="Carregando a página"
        className="mx-auto w-full max-w-3xl flex-1 space-y-4 px-4 pb-16 pt-8"
      >
        <Skeleton className="h-8 w-56" />
        <Skeleton className="h-4 w-3/4" />
        <div className="space-y-3 pt-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-16 w-full rounded-xl" />
          ))}
        </div>
      </main>
      <Footer />
    </div>
  );
}
