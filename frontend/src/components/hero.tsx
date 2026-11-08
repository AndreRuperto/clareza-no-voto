"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import Image from "next/image";
import { Button } from "@/components/ui/button";
import { StatCounter } from "@/components/stat-counter";
import { fetchResumoDados } from "@/lib/api";

export function Hero() {
  const [query, setQuery] = useState("");
  const [resumo, setResumo] = useState<{ deputados: number; senadores: number; gastos: number } | null>(null);
  useEffect(() => {
    fetchResumoDados().then(setResumo).catch(() => setResumo(null));
  }, []);
  const router = useRouter();

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (query.trim().length >= 2) {
      router.push(`/busca?q=${encodeURIComponent(query.trim())}`);
    }
  }

  return (
    <section className="relative bg-civic-faixa hero-pattern overflow-hidden">
      <div className="max-w-5xl mx-auto px-4 py-20 md:py-28 flex flex-col items-center text-center">
        {/* Logo */}
        <Image
          src="/logo_improved.png"
          alt="Clareza no Voto"
          width={150}
          height={150}
          className="animate-fade-in-up rounded-2xl mb-6"
          priority
        />

        {/* Title */}
        <h1 className="animate-fade-in-up text-4xl md:text-6xl font-extrabold tracking-tight text-white leading-tight max-w-4xl">
          Saiba o que seu pol&iacute;tico faz de verdade.
        </h1>

        {/* Subtitle */}
        <p
          className="animate-fade-in-up text-lg md:text-xl text-civic-faixa-suave mt-6 max-w-2xl"
          style={{ animationDelay: "0.1s" }}
        >
          Vota&ccedil;&otilde;es, gastos, presen&ccedil;a e &eacute;tica &mdash; tudo num s&oacute; lugar, em
          linguagem que voc&ecirc; entende.
        </p>

        {/* Search bar */}
        <form
          onSubmit={handleSearch}
          className="animate-fade-in-up w-full max-w-xl mt-10"
          style={{ animationDelay: "0.2s" }}
        >
          <div className="relative flex items-center">
            <Search className="absolute left-4 w-5 h-5 text-muted-foreground pointer-events-none" />
            <label htmlFor="busca-hero" className="sr-only">Buscar pol&iacute;tico por nome</label>
            <input
              id="busca-hero"
              type="search"
              placeholder="Buscar pol&iacute;tico por nome..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full pl-12 pr-28 py-4 rounded-full bg-card text-foreground text-base shadow-lg border-0 focus:outline-none focus:ring-2 focus:ring-civic-amber placeholder:text-muted-foreground"
            />
            <Button
              type="submit"
              className="absolute right-2 h-10 bg-civic-acao hover:bg-civic-acao/90 text-white rounded-full px-6"
            >
              Buscar
            </Button>
          </div>
        </form>

        {/* Stat counters */}
        <div
          className="animate-fade-in-up flex flex-wrap items-center justify-center gap-x-8 gap-y-2 mt-10 text-civic-faixa-suave text-sm"
          style={{ animationDelay: "0.35s" }}
        >
          {resumo && <span className="flex items-center gap-1">
            <StatCounter
              end={resumo.deputados}
              className="font-bold text-white tabular-nums"
            />
            <span>deputados</span>
          </span>}
          {resumo && <span className="flex items-center gap-1">
            <StatCounter
              end={resumo.senadores}
              className="font-bold text-white tabular-nums"
            />
            <span>senadores</span>
          </span>}
          {resumo && <span className="flex items-center gap-1">
            <StatCounter
              end={resumo.gastos}
              className="font-bold text-white tabular-nums"
            />
            <span>gastos rastreados</span>
          </span>}
        </div>
      </div>
    </section>
  );
}
