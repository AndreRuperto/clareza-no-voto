"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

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
    <section className="flex flex-col items-center justify-center min-h-[60vh] bg-gradient-to-b from-blue-900 to-blue-700 text-white px-4">
      <h1 className="text-4xl md:text-6xl font-bold text-center mb-4">
        Saiba o que seus políticos realmente fazem
      </h1>
      <p className="text-lg md:text-xl text-blue-100 mb-8 text-center max-w-2xl">
        Votações, gastos, promessas e impacto real — tudo num só lugar, em
        linguagem que você entende.
      </p>
      <form onSubmit={handleSearch} className="flex w-full max-w-md gap-2">
        <Input
          placeholder="Buscar político por nome..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="bg-white text-black"
        />
        <Button type="submit" variant="secondary">
          Buscar
        </Button>
      </form>
    </section>
  );
}
