"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Heart, HeartOff } from "lucide-react";
import { Estado } from "@/components/ui/estado";
import { FaInstagram, FaXTwitter, FaYoutube, FaTiktok } from "react-icons/fa6";
import type { IconType } from "react-icons";
import { useAuth } from "@/lib/auth";
import { seguirPolitico, deixarDeSeguir, checkSeguindo, fetchEtica, fetchRedesSociais } from "@/lib/api";
import { CARGO } from "@/lib/cargos";

interface ApontamentoEtico {
  id: number;
  status: string;
  conferido?: boolean;
}

interface EticaSummary {
  condenado: number;
  em_andamento: number;
  sem_desfecho: number;
  concluido: number;
  absolvido: number;
  arquivado: number;
  total: number;
  /** Entre os que aparecem no topo (condenado, em andamento, sem desfecho, concluído), quantos ninguém conferiu na fonte. */
  naoConferidos: number;
}

interface RedeSocial {
  id: number;
  plataforma: string;
  username: string | null;
  seguidores: number | null;
}

// O usuário vem salvo com ou sem "@"; cada rede tem o seu formato de endereço
const SOCIAL_CONFIG: Record<string, { Icon: IconType; bg: string; color: string; nome: string; url: (usuario: string) => string }> = {
  instagram: { Icon: FaInstagram, bg: "linear-gradient(135deg, #f09433, #e6683c, #dc2743, #cc2366, #bc1888)", color: "#fff", nome: "Instagram", url: (u) => `https://www.instagram.com/${u}/` },
  twitter: { Icon: FaXTwitter, bg: "#000", color: "#fff", nome: "X", url: (u) => `https://x.com/${u}` },
  youtube: { Icon: FaYoutube, bg: "#FF0000", color: "#fff", nome: "YouTube", url: (u) => `https://www.youtube.com/@${u}` },
  tiktok: { Icon: FaTiktok, bg: "#010101", color: "#fff", nome: "TikTok", url: (u) => `https://www.tiktok.com/@${u}` },
};

/** "@kimkataguiri", "kimkataguiri" ou um endereço completo → "kimkataguiri". */
function usuarioRede(username: string | null): string {
  if (!username) return "";
  return username
    .trim()
    .replace(/^https?:\/\/(www\.)?[^/]+\//i, "")
    .replace(/^@+/, "")
    .replace(/[/?#].*$/, "");
}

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


const MINUSCULAS = new Set(["da", "de", "do", "das", "dos", "e"]);

/** "DAVI ALVES SILVA JÚNIOR" → "Davi Alves Silva Júnior"; nomes já em caixa mista ficam como vieram. */
function nomeLegivel(nome: string): string {
  if (nome !== nome.toLocaleUpperCase("pt-BR")) return nome;
  return nome
    .toLocaleLowerCase("pt-BR")
    .split(" ")
    .map((p, i) => (i > 0 && MINUSCULAS.has(p) ? p : p.charAt(0).toLocaleUpperCase("pt-BR") + p.slice(1)))
    .join(" ");
}

function computeEticaSummary(records: ApontamentoEtico[]): EticaSummary {
  const summary: EticaSummary = { condenado: 0, em_andamento: 0, sem_desfecho: 0, concluido: 0, absolvido: 0, arquivado: 0, total: records.length, naoConferidos: 0 };
  for (const r of records) {
    if (r.status === "condenado") summary.condenado++;
    else if (r.status === "em_andamento") summary.em_andamento++;
    else if (r.status === "sem_desfecho") summary.sem_desfecho++;
    else if (r.status === "concluido") summary.concluido++;
    else if (r.status === "absolvido") summary.absolvido++;
    else if (r.status === "arquivado") summary.arquivado++;
    if (r.conferido === false && ["condenado", "em_andamento", "sem_desfecho", "concluido"].includes(r.status)) summary.naoConferidos++;
  }
  return summary;
}

export function PerfilHeader({ politico }: PerfilHeaderProps) {
  const { token } = useAuth();
  const [seguindo, setSeguindo] = useState(false);
  const [loading, setLoading] = useState(false);
  const [eticaSummary, setEticaSummary] = useState<EticaSummary | null>(null);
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

  const cargo = CARGO[politico.cargo_atual] ?? politico.cargo_atual.charAt(0).toUpperCase() + politico.cargo_atual.slice(1);
  const sigla = [politico.partido, politico.estado].filter(Boolean).join("-");
  const local = politico.municipio ? ` · ${politico.municipio}` : "";

  return (
    <div>
      {/* Main header row */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center gap-5 mb-5">
        {/* Avatar */}
        <Avatar className="size-24 rounded-[10px] shrink-0 after:rounded-[10px]">
          <AvatarImage src={politico.foto_url || undefined} alt="" className="rounded-[10px] object-cover object-top" />
          <AvatarFallback className="rounded-[10px] text-2xl font-bold bg-grafite-claro">{initials}</AvatarFallback>
        </Avatar>

        {/* Name, badges, ethics */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-[32px] sm:text-4xl font-extrabold tracking-tight text-tinta leading-[1.05]">
                {nomeLegivel(politico.nome)}
              </h1>
              {redes.length > 0 && (
                <div className="flex items-center gap-1.5">
                  {redes
                    .filter((r) => SOCIAL_CONFIG[r.plataforma] && usuarioRede(r.username))
                    .sort((a, b) => (b.seguidores || 0) - (a.seguidores || 0))
                    .map((r) => {
                      const cfg = SOCIAL_CONFIG[r.plataforma];
                      const { Icon } = cfg;
                      const usuario = usuarioRede(r.username);
                      return (
                        <a
                          key={r.id}
                          href={cfg.url(usuario)}
                          target="_blank"
                          rel="noopener noreferrer"
                          title={`${cfg.nome}: @${usuario}`}
                          aria-label={`${cfg.nome} de @${usuario} (abre em outra aba)`}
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
                    ? "min-h-11 border-[1.5px] border-tinta text-tinta shrink-0"
                    : "min-h-11 shrink-0"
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

          <p className="mt-1.5 text-base text-tinta-2">
            {cargo}
            {sigla && <> · {sigla}</>}
            {local}
          </p>
          {eticaSummary && eticaSummary.condenado + eticaSummary.em_andamento + eticaSummary.sem_desfecho + eticaSummary.concluido > 0 && (
            <div className="mt-2.5 flex flex-wrap gap-2">
              {eticaSummary.condenado > 0 && (
                <Estado tipo="processos">
                  {eticaSummary.condenado} {eticaSummary.condenado === 1 ? "condenação registrada" : "condenações registradas"}
                </Estado>
              )}
              {eticaSummary.em_andamento > 0 && (
                <Estado tipo="processos">
                  {eticaSummary.em_andamento} {eticaSummary.em_andamento === 1 ? "apontamento em andamento" : "apontamentos em andamento"}
                </Estado>
              )}
              {eticaSummary.sem_desfecho > 0 && (
                <Estado tipo="processos">
                  {eticaSummary.sem_desfecho} {eticaSummary.sem_desfecho === 1 ? "caso sem desfecho localizado" : "casos sem desfecho localizado"}
                </Estado>
              )}
              {/* Caso decidido com outro desfecho que não condenação (ex.: suspensão): sem o selo, sumiria do topo */}
              {eticaSummary.concluido > 0 && (
                <Estado tipo="processos">
                  {eticaSummary.concluido} {eticaSummary.concluido === 1 ? "caso de ética concluído" : "casos de ética concluídos"}
                </Estado>
              )}
              {/* Registro de carga em massa conta no topo, mas com o aviso ao lado (ADR 008) */}
              {eticaSummary.naoConferidos > 0 && (
                <Estado tipo="nao-conferido">
                  {eticaSummary.naoConferidos} {eticaSummary.naoConferidos === 1 ? "não conferido na fonte" : "não conferidos na fonte"}
                </Estado>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
