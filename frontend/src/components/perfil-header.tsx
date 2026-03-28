"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Scale, Heart, HeartOff, AlertTriangle, DollarSign } from "lucide-react";
import { FaInstagram, FaXTwitter, FaYoutube, FaTiktok } from "react-icons/fa6";
import type { IconType } from "react-icons";
import { useAuth } from "@/lib/auth";
import { seguirPolitico, deixarDeSeguir, checkSeguindo, fetchEtica, fetchPresenca, fetchGastos, fetchRedesSociais } from "@/lib/api";
import { CircularProgress } from "@/components/circular-progress";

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

interface RedeSocial {
  id: number;
  plataforma: string;
  username: string | null;
  seguidores: number | null;
}

const SOCIAL_CONFIG: Record<string, { Icon: IconType; bg: string; color: string; baseUrl: string }> = {
  instagram: { Icon: FaInstagram, bg: "linear-gradient(135deg, #f09433, #e6683c, #dc2743, #cc2366, #bc1888)", color: "#fff", baseUrl: "https://instagram.com/" },
  twitter: { Icon: FaXTwitter, bg: "#000", color: "#fff", baseUrl: "https://x.com/" },
  youtube: { Icon: FaYoutube, bg: "#FF0000", color: "#fff", baseUrl: "https://youtube.com/@" },
  tiktok: { Icon: FaTiktok, bg: "#010101", color: "#fff", baseUrl: "https://tiktok.com/@" },
};

interface PerfilHeaderProps {
  politico: {
    id: number;
    nome: string;
    partido: string | null;
    estado: string | null;
    municipio: string | null;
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
  const [presencaPct, setPresencaPct] = useState<number | null>(null);
  const [gastosMensal, setGastosMensal] = useState<string | null>(null);
  const [redes, setRedes] = useState<RedeSocial[]>([]);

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
    fetchPresenca(politico.id)
      .then((records: { presente: boolean }[]) => {
        if (records.length > 0) {
          const presentes = records.filter((r) => r.presente).length;
          setPresencaPct(Math.round((presentes / records.length) * 100));
        }
      })
      .catch(() => {});
  }, [politico.id]);

  useEffect(() => {
    fetchGastos(politico.id)
      .then((records: { valor: number; data: string }[]) => {
        if (records.length > 0) {
          const total = records.reduce((s, g) => s + g.valor, 0);
          const months = new Set(records.map((g) => g.data?.substring(0, 7))).size || 1;
          const avg = total / months;
          setGastosMensal(avg.toLocaleString("pt-BR", { maximumFractionDigits: 0 }));
        }
      })
      .catch(() => {});
  }, [politico.id]);

  useEffect(() => {
    fetchRedesSociais(politico.id)
      .then((data: RedeSocial[]) => setRedes(data))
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

  const cargo = politico.cargo_atual?.toLowerCase() || "";
  const avatarRing = cargo.includes("senador") ? "ring-purple-500" : "ring-civic-blue";

  const eticaCount = eticaSummary ? eticaSummary.condenado + eticaSummary.em_andamento : 0;

  return (
    <div className="animate-fade-in">
      {/* Main header row */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center gap-5 mb-5">
        {/* Avatar */}
        <Avatar className={`w-24 h-24 ring-2 ${avatarRing} ring-offset-2 ring-offset-background shrink-0`}>
          <AvatarImage src={politico.foto_url || undefined} />
          <AvatarFallback className="text-2xl font-bold bg-muted">{initials}</AvatarFallback>
        </Avatar>

        {/* Name, badges, ethics */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-3xl font-extrabold tracking-tight text-foreground leading-tight">
                {politico.nome}
              </h1>
              {redes.length > 0 && (
                <div className="flex items-center gap-1.5">
                  {redes
                    .filter((r) => SOCIAL_CONFIG[r.plataforma])
                    .sort((a, b) => (b.seguidores || 0) - (a.seguidores || 0))
                    .map((r) => {
                      const cfg = SOCIAL_CONFIG[r.plataforma];
                      const { Icon } = cfg;
                      const url = r.username ? `${cfg.baseUrl}${r.username}` : "#";
                      return (
                        <a
                          key={r.id}
                          href={url}
                          target="_blank"
                          rel="noopener noreferrer"
                          title={`${r.plataforma}: @${(r.username || "").replace(/^@/, "")}`}
                          className="w-7 h-7 rounded-full flex items-center justify-center transition-transform hover:scale-110"
                          style={{ background: cfg.bg }}
                        >
                          <Icon className="w-3.5 h-3.5" style={{ color: cfg.color }} />
                        </a>
                      );
                    })}
                </div>
              )}
            </div>
            {token && (
              <Button
                variant={seguindo ? "outline" : "default"}
                className={
                  seguindo
                    ? "border-civic-amber text-civic-amber hover:bg-civic-amber/10 shrink-0"
                    : "bg-civic-amber hover:bg-civic-amber/90 text-white shrink-0"
                }
                onClick={toggleSeguir}
                disabled={loading}
              >
                {seguindo ? (
                  <>
                    <HeartOff className="w-4 h-4 mr-1.5" />
                    Seguindo
                  </>
                ) : (
                  <>
                    <Heart className="w-4 h-4 mr-1.5" />
                    Seguir
                  </>
                )}
              </Button>
            )}
          </div>

          {/* Badges */}
          <div className="flex gap-2 mt-2 flex-wrap">
            {politico.partido && (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-civic-blue text-white">
                {politico.partido}
              </span>
            )}
            {politico.estado && (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border border-muted-foreground/30 text-muted-foreground">
                {politico.estado}
              </span>
            )}
            {politico.municipio && (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border border-muted-foreground/30 text-muted-foreground">
                {politico.municipio}
              </span>
            )}
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-civic-blue text-white">
              {politico.cargo_atual.charAt(0).toUpperCase() + politico.cargo_atual.slice(1)}
            </span>
            {eticaSummary && (
              <>
                {eticaSummary.condenado > 0 ? (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-civic-red-light text-civic-red">
                    <Scale className="w-3 h-3" />
                    {eticaSummary.condenado} {eticaSummary.condenado === 1 ? "condenação" : "condenações"}
                  </span>
                ) : eticaSummary.em_andamento > 0 ? (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-civic-yellow-light text-civic-amber">
                    <Scale className="w-3 h-3" />
                    {eticaSummary.em_andamento} em andamento
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-civic-green-light text-civic-green">
                    <Scale className="w-3 h-3" />
                    Ficha limpa
                  </span>
                )}
              </>
            )}
          </div>
        </div>
      </div>

      {/* Raio-X metrics */}
      {politico.cargo_atual !== "vereador" && <div className="grid grid-cols-3 gap-3 sm:gap-5">
        {/* Presenca */}
        <div className="flex flex-col items-center gap-3 rounded-xl border border-muted/40 bg-card p-5 sm:p-6 card-hover">
          {presencaPct !== null ? (
            <CircularProgress value={presencaPct} size={80} strokeWidth={5} />
          ) : (
            <div className="w-20 h-20 rounded-full skeleton animate-pulse-soft" />
          )}
          <span className="text-sm text-muted-foreground font-medium">Presença</span>
        </div>

        {/* Gastos */}
        <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-muted/40 bg-card p-5 sm:p-6 card-hover">
          {gastosMensal !== null ? (
            <>
              <DollarSign className="w-8 h-8 text-civic-amber" />
              <span className="text-lg sm:text-xl font-bold tabular-nums text-foreground">
                R$ {gastosMensal}
              </span>
              <span className="text-xs text-muted-foreground">por mês</span>
            </>
          ) : (
            <div className="h-20 w-24 skeleton animate-pulse-soft rounded" />
          )}
          <span className="text-sm text-muted-foreground font-medium">Gastos</span>
        </div>

        {/* Etica */}
        <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-muted/40 bg-card p-5 sm:p-6 card-hover">
          {eticaSummary !== null ? (
            <>
              <AlertTriangle
                className={`w-8 h-8 ${eticaCount > 0 ? "text-civic-red" : "text-civic-green"}`}
              />
              <span className="text-xl font-bold tabular-nums text-foreground">
                {eticaCount}
              </span>
              <span className="text-xs text-muted-foreground">
                {eticaCount === 1 ? "pendência" : "pendências"}
              </span>
            </>
          ) : (
            <div className="h-20 w-16 skeleton animate-pulse-soft rounded" />
          )}
          <span className="text-sm text-muted-foreground font-medium">Ética</span>
        </div>
      </div>}
    </div>
  );
}
