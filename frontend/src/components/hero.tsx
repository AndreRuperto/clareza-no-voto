"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Search } from "lucide-react";
import Image from "next/image";
import { Button } from "@/components/ui/button";
import { StatCounter } from "@/components/stat-counter";

export function Hero() {
  const [query, setQuery] = useState("");
  const router = useRouter();

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (query.trim().length >= 2) {
      router.push(`/busca?q=${encodeURIComponent(query.trim())}`);
    }
  }

  return (
    <section className="relative bg-civic-blue hero-pattern overflow-hidden">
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
          Saiba o que seu pol&iacute;tico faz{" "}
          <span className="text-civic-amber-light">de verdade.</span>
        </h1>

        {/* Subtitle */}
        <p
          className="animate-fade-in-up text-lg md:text-xl text-blue-200/80 mt-6 max-w-2xl"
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
            <input
              type="text"
              placeholder="Buscar pol&iacute;tico por nome..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full pl-12 pr-28 py-4 rounded-full bg-white text-foreground text-base shadow-lg border-0 focus:outline-none focus:ring-2 focus:ring-civic-amber/50 placeholder:text-muted-foreground"
            />
            <Button
              type="submit"
              className="absolute right-2 bg-civic-amber hover:bg-civic-amber/90 text-white rounded-full px-6"
            >
              Buscar
            </Button>
          </div>
        </form>

        {/* Stat counters */}
        <div
          className="animate-fade-in-up flex flex-wrap items-center justify-center gap-x-6 gap-y-2 mt-10 text-blue-200/70 text-sm"
          style={{ animationDelay: "0.35s" }}
        >
          <span className="flex items-center gap-1">
            <StatCounter
              end={513}
              suffix="+"
              className="font-bold text-white tabular-nums"
            />
            <span>deputados</span>
          </span>
          <span className="text-blue-400/40">&middot;</span>
          <span className="flex items-center gap-1">
            <StatCounter
              end={81}
              className="font-bold text-white tabular-nums"
            />
            <span>senadores</span>
          </span>
          <span className="text-blue-400/40">&middot;</span>
          <span className="flex items-center gap-1">
            <StatCounter
              end={68}
              suffix="k+"
              className="font-bold text-white tabular-nums"
            />
            <span>gastos rastreados</span>
          </span>
        </div>
      </div>
    </section>
  );
}
