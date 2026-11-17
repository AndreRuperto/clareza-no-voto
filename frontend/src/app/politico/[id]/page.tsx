"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { PerfilHeader } from "@/components/perfil-header";
import { IndicadoresMandato } from "@/components/indicadores-mandato";
import { DetalhesPolitico } from "@/components/detalhes-politico";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { SkeletonProfile } from "@/components/skeleton";
import { fetchPolitico } from "@/lib/api";
import { AlertCircle, ArrowLeft } from "lucide-react";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  municipio: string | null;
  cargo_atual: string;
  foto_url: string | null;
}

export default function PoliticoPage() {
  const params = useParams();
  const id = Number(params.id);
  const [politico, setPolitico] = useState<Politico | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (id) {
      fetchPolitico(id)
        .then(setPolitico)
        .catch(() => setError("Político não encontrado"));
    }
  }, [id]);

  if (error) {
    return (
      <>
        <Navbar />
        <div className="max-w-5xl mx-auto py-20 px-4 text-center">
          <AlertCircle aria-hidden className="w-12 h-12 text-grafite mx-auto mb-4" />
          <p className="text-xl font-semibold text-foreground mb-2">{error}</p>
          <p className="text-sm text-muted-foreground mb-6">
            O político que você procura não foi encontrado.
          </p>
          <Link
            href="/busca"
            className="inline-flex items-center gap-2 text-civic-blue hover:underline transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
            Voltar para busca
          </Link>
        </div>
      </>
    );
  }

  if (!politico) {
    return (
      <>
        <Navbar />
        <div className="max-w-5xl mx-auto py-8 px-4">
          <SkeletonProfile />
        </div>
      </>
    );
  }

  const isVereador = politico.cargo_atual === "vereador";

  return (
    <>
      <Navbar />
      <div className="max-w-5xl mx-auto py-8 px-4">
        <PerfilHeader politico={politico} />

        {!isVereador && <IndicadoresMandato politicoId={id} />}

        <DetalhesPolitico politicoId={id} vereador={isVereador} />
      </div>
      <Footer />
    </>
  );
}
