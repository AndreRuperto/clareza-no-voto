const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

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
    throw new Error(error.detail || "Erro na requisicao");
  }
  return res.json();
}

function authHeaders(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` };
}

// Public endpoints
export const fetchDestaques = () => apiFetch("/destaques");
export const searchPoliticos = (q: string) => apiFetch(`/busca?q=${encodeURIComponent(q)}`);
export const fetchPoliticos = (params?: string) => apiFetch(`/politicos${params ? `?${params}` : ""}`);
export const fetchPolitico = (id: number) => apiFetch(`/politicos/${id}`);
export const fetchRankingGastos = (params?: string) => apiFetch(`/rankings/gastos${params ? `?${params}` : ""}`);
export const fetchRankingPresenca = (params?: string) => apiFetch(`/rankings/presenca${params ? `?${params}` : ""}`);

// Politico sub-resources
export const fetchVotacoes = (id: number) => apiFetch(`/politicos/${id}/votacoes`);
export const fetchGastos = (id: number) => apiFetch(`/politicos/${id}/gastos`);
export const fetchPresenca = (id: number) => apiFetch(`/politicos/${id}/presenca`);
export const fetchPromessas = (id: number) => apiFetch(`/politicos/${id}/promessas`);
export const fetchEtica = (id: number) => apiFetch(`/politicos/${id}/etica`);
export const fetchIndicadores = (id: number) => apiFetch(`/politicos/${id}/indicadores`);

// Auth
export const registerUser = (data: { email: string; senha: string; nome: string }) =>
  apiFetch("/auth/register", { method: "POST", body: JSON.stringify(data) });
export const loginUser = (data: { email: string; senha: string }) =>
  apiFetch("/auth/login", { method: "POST", body: JSON.stringify(data) });

// Authenticated endpoints
export const fetchFeed = (token: string, page = 1) =>
  apiFetch(`/feed?page=${page}`, { headers: authHeaders(token) });
export const seguirPolitico = (token: string, id: number) =>
  apiFetch(`/seguir/${id}`, { method: "POST", headers: authHeaders(token) });
export const deixarDeSeguir = (token: string, id: number) =>
  apiFetch(`/seguir/${id}`, { method: "DELETE", headers: authHeaders(token) });
