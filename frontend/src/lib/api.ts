const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** Resposta de erro da API. O `status` separa "não existe" (404) de "não consegui consultar". */
export class ErroApi extends Error {
  readonly status: number;

  constructor(mensagem: string, status: number) {
    super(mensagem);
    this.name = "ErroApi";
    this.status = status;
  }
}

async function apiFetch(path: string, options?: RequestInit) {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = error.detail;
    // detail pode ser texto ou objeto ({ mensagem, ... }) conforme a rota
    const msg = typeof detail === "string" ? detail : detail?.mensagem || "Erro na requisicao";
    throw new ErroApi(msg, res.status);
  }
  return res.json();
}

async function apiFetchWithRefresh(path: string, options?: RequestInit) {
  try {
    return await apiFetch(path, options);
  } catch (err) {
    if (
      err instanceof Error &&
      err.message === "Token invalido" &&
      options?.headers
    ) {
      const headers = options.headers as Record<string, string>;
      const authHeader = headers["Authorization"] || "";
      if (!authHeader.startsWith("Bearer ")) throw err;

      const newToken = await refreshAccessToken();
      if (!newToken) throw err;

      const newHeaders = {
        ...headers,
        Authorization: `Bearer ${newToken}`,
      };
      return apiFetch(path, { ...options, headers: newHeaders });
    }
    throw err;
  }
}

async function refreshAccessToken(): Promise<string | null> {
  if (typeof window === "undefined") return null;
  const refreshToken = localStorage.getItem("refresh_token");
  if (!refreshToken) return null;

  try {
    const res = await apiFetch("/auth/refresh", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    localStorage.setItem("access_token", res.access_token);
    localStorage.setItem("refresh_token", res.refresh_token);
    // Dispatch event so AuthProvider can update its state
    window.dispatchEvent(new Event("token-refreshed"));
    return res.access_token;
  } catch {
    // Refresh token also expired — clear everything
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    window.dispatchEvent(new Event("token-expired"));
    return null;
  }
}

function authHeaders(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` };
}

// Public endpoints
export const fetchDestaques = () => apiFetch("/destaques");
export const searchPoliticos = (q: string) => apiFetch(`/busca?q=${encodeURIComponent(q)}`);
export const fetchPoliticos = (params?: string, signal?: AbortSignal) =>
  apiFetch(`/politicos${params ? `?${params}` : ""}`, signal ? { signal } : undefined);
export const fetchPolitico = (id: number) => apiFetch(`/politicos/${id}`);
export const fetchRankingGastos = (params?: string) => apiFetch(`/rankings/gastos${params ? `?${params}` : ""}`);
export const fetchRankingPresenca = (params?: string) => apiFetch(`/rankings/presenca${params ? `?${params}` : ""}`);
export type UniversoRankings = Record<"deputado" | "senador", number>;
export const fetchUniversoRankings = (params?: string): Promise<UniversoRankings> =>
  apiFetch(`/rankings/universo${params ? `?${params}` : ""}`);
export type RankingExtra = "fidelidade" | "emendas" | "processos" | "financiamento";
export const fetchRankingExtra = (tipo: RankingExtra, params?: string) =>
  apiFetch(`/rankings/${tipo}${params ? `?${params}` : ""}`);
export const fetchMunicipios = (uf: string) => apiFetch(`/municipios?uf=${uf}`);
export const fetchVereadoresCountByState = (): Promise<Record<string, number>> => apiFetch("/vereadores/count-by-state");

// Politico sub-resources
/** Resposta paginada das rotas da ficha: uma página de itens e o resumo de todos. */
export interface Pagina<T, R> {
  itens: T[];
  total: number;
  page: number;
  per_page: number;
  resumo: R;
}
export const fetchVotacoes = (id: number, page = 1, perPage = 20) =>
  apiFetch(`/politicos/${id}/votacoes?page=${page}&per_page=${perPage}`);
export const fetchGastos = (id: number, page = 1, perPage = 50) =>
  apiFetch(`/politicos/${id}/gastos?page=${page}&per_page=${perPage}`);
export const fetchPresenca = (id: number, page = 1, perPage = 1000) =>
  apiFetch(`/politicos/${id}/presenca?page=${page}&per_page=${perPage}`);
export const fetchPromessas = (id: number) => apiFetch(`/politicos/${id}/promessas`);
export const fetchEtica = (id: number) => apiFetch(`/politicos/${id}/etica`);
export const fetchIndicadores = (id: number) => apiFetch(`/politicos/${id}/indicadores`);
export const fetchIndicadoresMandato = (id: number, periodo: string) =>
  apiFetch(`/politicos/${id}/indicadores-mandato?periodo=${encodeURIComponent(periodo)}`);
export const fetchNoticias = (id: number, page = 1, perPage = 20) =>
  apiFetch(`/politicos/${id}/noticias?page=${page}&per_page=${perPage}`);
export const fetchRedesSociais = (id: number) => apiFetch(`/politicos/${id}/redes-sociais`);
export const fetchFinanciamento = (id: number) => apiFetch(`/politicos/${id}/financiamento`);
export const fetchEmendas = (id: number) => apiFetch(`/politicos/${id}/emendas`);
export const fetchProcessos = (id: number) => apiFetch(`/politicos/${id}/processos`);

// Auth
export const registerUser = (data: { email: string; senha: string; nome: string }) =>
  apiFetch("/auth/register", { method: "POST", body: JSON.stringify(data) });
export const loginUser = (data: { email: string; senha: string }) =>
  apiFetch("/auth/login", { method: "POST", body: JSON.stringify(data) });

// Authenticated endpoints (with auto-refresh)
export const fetchFeed = (token: string, page = 1) =>
  apiFetchWithRefresh(`/feed?page=${page}`, { headers: authHeaders(token) });
export const checkSeguindo = (token: string, id: number) =>
  apiFetchWithRefresh(`/seguindo/${id}`, { headers: authHeaders(token) });
export const seguirPolitico = (token: string, id: number) =>
  apiFetchWithRefresh(`/seguir/${id}`, { method: "POST", headers: authHeaders(token) });
export const deixarDeSeguir = (token: string, id: number) =>
  apiFetchWithRefresh(`/seguir/${id}`, { method: "DELETE", headers: authHeaders(token) });

// Admin endpoints
export const createPromessa = (token: string, data: object) =>
  apiFetchWithRefresh("/admin/promessas", { method: "POST", headers: authHeaders(token), body: JSON.stringify(data) });
export const updatePromessa = (token: string, id: number, data: object) =>
  apiFetchWithRefresh(`/admin/promessas/${id}`, { method: "PUT", headers: authHeaders(token), body: JSON.stringify(data) });
export const createEtica = (token: string, data: object) =>
  apiFetchWithRefresh("/admin/etica", { method: "POST", headers: authHeaders(token), body: JSON.stringify(data) });
export const updateEtica = (token: string, id: number, data: object) =>
  apiFetchWithRefresh(`/admin/etica/${id}`, { method: "PUT", headers: authHeaders(token), body: JSON.stringify(data) });
export const syncEtica = (token: string) =>
  apiFetchWithRefresh("/sync/etica", { method: "POST", headers: authHeaders(token) });


// Painel administrativo de cobertura (acesso restrito no backend).
export const fetchCoberturaDados = (token: string, uf?: string) =>
  apiFetchWithRefresh(
    `/admin/dados/cobertura${uf ? `?uf=${encodeURIComponent(uf)}` : ""}`,
    { headers: authHeaders(token) },
  );

export const fetchResumoDados = (): Promise<{ deputados: number; senadores: number; gastos: number; total_politicos: number }> =>
  apiFetch("/dados/resumo");

// Painel de sincronização: jobs sob demanda e rotina diária (acesso restrito no backend).
export const fetchPainelSincronizacao = (token: string) =>
  apiFetchWithRefresh("/admin/sincronizacao", { headers: authHeaders(token) });

export const rodarJobSincronizacao = (token: string, chave: string, dias?: number) =>
  apiFetchWithRefresh(
    `/admin/sincronizacao/${encodeURIComponent(chave)}${dias ? `?dias=${dias}` : ""}`,
    { method: "POST", headers: authHeaders(token) },
  );
export const fetchPoliticosTotal = (
  params?: string,
  signal?: AbortSignal,
): Promise<{ total: number; por_cargo?: Record<string, number> }> =>
  apiFetch(`/politicos/total${params ? `?${params}` : ""}`, signal ? { signal } : undefined);
export interface OpcaoFiltro { valor: string; total: number }
export const fetchOpcoesFiltro = (): Promise<{ cargos: OpcaoFiltro[]; partidos: OpcaoFiltro[] }> =>
  apiFetch("/politicos/opcoes");
