"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { useAuth } from "@/lib/auth";
import { seguirPolitico, deixarDeSeguir, checkSeguindo } from "@/lib/api";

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

export function PerfilHeader({ politico }: PerfilHeaderProps) {
  const { token } = useAuth();
  const [seguindo, setSeguindo] = useState(false);
  const [loading, setLoading] = useState(false);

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
