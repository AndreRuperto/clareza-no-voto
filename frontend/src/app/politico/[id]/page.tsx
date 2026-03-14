"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { PerfilHeader } from "@/components/perfil-header";
import { TabVotacoes } from "@/components/tab-votacoes";
import { TabGastos } from "@/components/tab-gastos";
import { TabPresenca } from "@/components/tab-presenca";
import { TabPromessas } from "@/components/tab-promessas";
import { TabImpacto } from "@/components/tab-impacto";
import { TabEtica } from "@/components/tab-etica";
import { Navbar } from "@/components/navbar";
import { fetchPolitico } from "@/lib/api";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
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
        <div className="max-w-4xl mx-auto py-16 text-center">
          <p className="text-xl text-red-500">{error}</p>
        </div>
      </>
    );
  }

  if (!politico) {
    return (
      <>
        <Navbar />
        <div className="max-w-4xl mx-auto py-16 text-center">
          <p className="text-gray-400">Carregando...</p>
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />
      <div className="max-w-4xl mx-auto py-8 px-4">
        <PerfilHeader politico={politico} />

        <Tabs defaultValue="votacoes">
          <TabsList variant="line" className="flex-wrap mb-4">
            <TabsTrigger value="votacoes">Votações</TabsTrigger>
            <TabsTrigger value="gastos">Gastos</TabsTrigger>
            <TabsTrigger value="presenca">Presença</TabsTrigger>
            <TabsTrigger value="promessas">Promessas</TabsTrigger>
            <TabsTrigger value="impacto">Impacto</TabsTrigger>
            <TabsTrigger value="etica">Ética</TabsTrigger>
          </TabsList>
          <TabsContent value="votacoes">
            <TabVotacoes politicoId={id} />
          </TabsContent>
          <TabsContent value="gastos">
            <TabGastos politicoId={id} />
          </TabsContent>
          <TabsContent value="presenca">
            <TabPresenca politicoId={id} />
          </TabsContent>
          <TabsContent value="promessas">
            <TabPromessas politicoId={id} />
          </TabsContent>
          <TabsContent value="impacto">
            <TabImpacto politicoId={id} />
          </TabsContent>
          <TabsContent value="etica">
            <TabEtica politicoId={id} />
          </TabsContent>
        </Tabs>
      </div>
    </>
  );
}
