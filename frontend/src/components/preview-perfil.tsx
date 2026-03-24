"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { RaioXCard } from "@/components/raio-x-card";
import { SkeletonRaioX } from "@/components/skeleton";
import { fetchPoliticos } from "@/lib/api";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  cargo_atual: string;
  foto_url: string | null;
}

export function PreviewPerfil() {
  const [politicos, setPoliticos] = useState<Politico[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPoliticos("cargo=deputado&per_page=3")
      .then((data: Politico[]) => {
        setPoliticos(Array.isArray(data) ? data.slice(0, 3) : []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="py-20 px-4 bg-civic-warm-50">
      <div className="max-w-6xl mx-auto">
        {/* Section title */}
        <div className="text-center mb-4">
          <h2 className="text-3xl font-bold text-civic-blue">
            Veja um perfil
          </h2>
          <div className="w-12 h-1 bg-civic-amber rounded-full mx-auto mt-3" />
        </div>
        <p className="text-center text-muted-foreground mb-10 max-w-lg mx-auto">
          Cada político tem um raio-x completo com presença, gastos e histórico
          ético atualizado.
        </p>

        {/* Cards grid */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <SkeletonRaioX />
            <SkeletonRaioX />
            <SkeletonRaioX />
          </div>
        ) : politicos.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {politicos.map((p, i) => (
              <div
                key={p.id}
                className="animate-fade-in"
                style={{ animationDelay: `${0.1 + i * 0.1}s` }}
              >
                <RaioXCard
                  politicoId={p.id}
                  nome={p.nome}
                  partido={p.partido}
                  estado={p.estado}
                  cargo_atual={p.cargo_atual}
                  foto_url={p.foto_url}
                />
              </div>
            ))}
          </div>
        ) : (
          <p className="text-center text-muted-foreground py-8">
            Nenhum político disponível no momento.
          </p>
        )}

        {/* CTA */}
        <div className="text-center mt-10">
          <Link href="/busca">
            <Button
              variant="outline"
              className="border-civic-blue/20 text-civic-blue hover:bg-civic-blue-muted/50 gap-2"
            >
              Explorar todos os políticos
              <ArrowRight className="w-4 h-4" />
            </Button>
          </Link>
        </div>
      </div>
    </section>
  );
}
