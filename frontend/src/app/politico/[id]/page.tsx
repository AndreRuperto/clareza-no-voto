"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { PerfilHeader } from "@/components/perfil-header";
import { IndicadoresMandato } from "@/components/indicadores-mandato";
import { TabVotacoes } from "@/components/tab-votacoes";
import { TabGastos } from "@/components/tab-gastos";
import { TabPresenca } from "@/components/tab-presenca";
import { TabPromessas } from "@/components/tab-promessas";
import { TabImpacto } from "@/components/tab-impacto";
import { TabEtica } from "@/components/tab-etica";
import { TabFinanciamento } from "@/components/tab-financiamento";
import { TabNoticias } from "@/components/tab-noticias";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { SkeletonProfile } from "@/components/skeleton";
import { fetchPolitico } from "@/lib/api";
import {
  Vote,
  Newspaper,
  Receipt,
  Calendar,
  ScrollText,
  Banknote,
  TrendingUp,
  Scale,
  AlertCircle,
  ArrowLeft,
} from "lucide-react";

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
        <div className="max-w-5xl mx-auto py-20 px-4 text-center animate-fade-in">
          <AlertCircle className="w-12 h-12 text-civic-red mx-auto mb-4" />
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
        <div className="max-w-5xl mx-auto py-8 px-4 animate-fade-in">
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

        <Tabs defaultValue={isVereador ? "financiamento" : "votacoes"} className="mt-8">
          <div className="overflow-x-auto -mx-4 px-4 sm:mx-0 sm:px-0">
            <TabsList variant="line" className="flex-nowrap mb-6 min-w-max">
              {!isVereador && (
                <TabsTrigger value="votacoes" className="inline-flex items-center gap-1.5">
                  <Vote className="w-4 h-4" />
                  <span className="hidden sm:inline">Votações</span>
                  <span className="sm:hidden">Votos</span>
                </TabsTrigger>
              )}
              {!isVereador && (
                <TabsTrigger value="noticias" className="inline-flex items-center gap-1.5">
                  <Newspaper className="w-4 h-4" />
                  Notícias
                </TabsTrigger>
              )}
              {!isVereador && (
                <TabsTrigger value="gastos" className="inline-flex items-center gap-1.5">
                  <Receipt className="w-4 h-4" />
                  Gastos
                </TabsTrigger>
              )}
              {!isVereador && (
                <TabsTrigger value="presenca" className="inline-flex items-center gap-1.5">
                  <Calendar className="w-4 h-4" />
                  Presença
                </TabsTrigger>
              )}
              {!isVereador && (
                <TabsTrigger value="promessas" className="inline-flex items-center gap-1.5">
                  <ScrollText className="w-4 h-4" />
                  Promessas
                </TabsTrigger>
              )}
              <TabsTrigger value="financiamento" className="inline-flex items-center gap-1.5">
                <Banknote className="w-4 h-4" />
                Financiamento
              </TabsTrigger>
              <TabsTrigger value="impacto" className="inline-flex items-center gap-1.5">
                <TrendingUp className="w-4 h-4" />
                Impacto
              </TabsTrigger>
              <TabsTrigger value="etica" className="inline-flex items-center gap-1.5">
                <Scale className="w-4 h-4" />
                Ética
              </TabsTrigger>
            </TabsList>
          </div>

          {!isVereador && (
            <TabsContent value="votacoes" className="animate-fade-in">
              <TabVotacoes politicoId={id} />
            </TabsContent>
          )}
          {!isVereador && (
            <TabsContent value="noticias" className="animate-fade-in">
              <TabNoticias politicoId={id} />
            </TabsContent>
          )}
          {!isVereador && (
            <TabsContent value="gastos" className="animate-fade-in">
              <TabGastos politicoId={id} />
            </TabsContent>
          )}
          {!isVereador && (
            <TabsContent value="presenca" className="animate-fade-in">
              <TabPresenca politicoId={id} />
            </TabsContent>
          )}
          {!isVereador && (
            <TabsContent value="promessas" className="animate-fade-in">
              <TabPromessas politicoId={id} />
            </TabsContent>
          )}
          <TabsContent value="financiamento" className="animate-fade-in">
            <TabFinanciamento politicoId={id} />
          </TabsContent>
          <TabsContent value="impacto" className="animate-fade-in">
            <TabImpacto politicoId={id} />
          </TabsContent>
          <TabsContent value="etica" className="animate-fade-in">
            <TabEtica politicoId={id} />
          </TabsContent>
        </Tabs>
      </div>
      <Footer />
    </>
  );
}
