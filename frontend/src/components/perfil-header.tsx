"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Scale } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { seguirPolitico, deixarDeSeguir, checkSeguindo, fetchEtica } from "@/lib/api";

interface ApontamentoEtico {
  id: number;
  status: string;
}

interface EticaSummary {
  condenado: number;
  em_andamento: number;
  absolvido: number;
  arquivado: number;
  total: number;
}

interface PerfilHeaderProps {
  politico: {
    id: number;
    nome: string;
    partido: string | null;
    estado: string | null;
    cargo_atual: string;
    foto_url: string | null;
  };
}

function computeEticaSummary(records: ApontamentoEtico[]): EticaSummary {
  const summary: EticaSummary = { condenado: 0, em_andamento: 0, absolvido: 0, arquivado: 0, total: records.length };
  for (const r of records) {
    if (r.status === "condenado") summary.condenado++;
    else if (r.status === "em_andamento") summary.em_andamento++;
    else if (r.status === "absolvido") summary.absolvido++;
    else if (r.status === "arquivado") summary.arquivado++;
  }
  return summary;
}

export function PerfilHeader({ politico }: PerfilHeaderProps) {
  const { token } = useAuth();
  const [seguindo, setSeguindo] = useState(false);
  const [loading, setLoading] = useState(false);
  const [eticaSummary, setEticaSummary] = useState<EticaSummary | null>(null);

  useEffect(() => {
    fetchEtica(politico.id)
      .then((records: ApontamentoEtico[]) => {
        if (records.length > 0) {
          setEticaSummary(computeEticaSummary(records));
        }
      })
      .catch(() => {});
  }, [politico.id]);

  useEffect(() => {
    if (!token) return;
    checkSeguindo(token, politico.id)
      .then((res) => setSeguindo(res.seguindo))
      .catch(() => {});
  }, [token, politico.id]);

  async function toggleSeguir() {
    if (!token || loading) return;
    setLoading(true);
    try {
      if (seguindo) {
        await deixarDeSeguir(token, politico.id);
        setSeguindo(false);
      } else {
        await seguirPolitico(token, politico.id);
        setSeguindo(true);
      }
    } catch {
      // Refresh state from server on error
      checkSeguindo(token, politico.id)
        .then((res) => setSeguindo(res.seguindo))
        .catch(() => {});
    } finally {
      setLoading(false);
    }
  }

  const initials = politico.nome
    .split(" ")
    .map((w) => w[0])
    .slice(0, 2)
    .join("");

  return (
    <div className="flex items-center gap-4 mb-6">
      <Avatar className="w-20 h-20">
        <AvatarImage src={politico.foto_url || undefined} />
        <AvatarFallback className="text-xl">{initials}</AvatarFallback>
      </Avatar>
      <div className="flex-1">
        <h1 className="text-2xl font-bold">{politico.nome}</h1>
        <div className="flex gap-2 mt-1 flex-wrap">
          {politico.partido && (
            <Badge variant="secondary">{politico.partido}</Badge>
          )}
          {politico.estado && (
            <Badge variant="outline">{politico.estado}</Badge>
          )}
          <Badge>{politico.cargo_atual.charAt(0).toUpperCase() + politico.cargo_atual.slice(1)}</Badge>
        </div>
        {eticaSummary && (
          <div className="flex gap-2 mt-1.5 flex-wrap items-center">
            {eticaSummary.condenado > 0 && (
              <Badge variant="destructive" className="text-xs flex items-center gap-1">
                <Scale className="w-3 h-3" />
                {eticaSummary.condenado} {eticaSummary.condenado === 1 ? "processo" : "processos"}
              </Badge>
            )}
            {eticaSummary.em_andamento > 0 && (
              <Badge className="bg-yellow-500 hover:bg-yellow-600 text-white text-xs flex items-center gap-1">
                <Scale className="w-3 h-3" />
                {eticaSummary.em_andamento} {eticaSummary.em_andamento === 1 ? "representação em andamento" : "representações em andamento"}
              </Badge>
            )}
            {eticaSummary.condenado === 0 && eticaSummary.em_andamento === 0 && (
              <Badge className="bg-green-600 hover:bg-green-700 text-white text-xs flex items-center gap-1">
                <Scale className="w-3 h-3" />
                Sem pendências
              </Badge>
            )}
          </div>
        )}
      </div>
      {token && (
        <Button
          variant={seguindo ? "outline" : "default"}
          onClick={toggleSeguir}
          disabled={loading}
        >
          {seguindo ? "Seguindo" : "Seguir"}
        </Button>
      )}
    </div>
  );
}
