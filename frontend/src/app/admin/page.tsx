"use client";

import { useEffect, useState, FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import {
  createPromessa,
  updatePromessa,
  createEtica,
  updateEtica,
  syncEtica,
} from "@/lib/api";
import { Navbar } from "@/components/navbar";
import Link from "next/link";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Card } from "@/components/ui/card";

const PROMESSA_STATUS = [
  { value: "impossivel_avaliar", label: "Impossivel Avaliar" },
  { value: "cumprida", label: "Cumprida" },
  { value: "em_andamento", label: "Em Andamento" },
  { value: "descumprida", label: "Descumprida" },
];

const ETICA_STATUS = [
  { value: "em_andamento", label: "Em Andamento" },
  { value: "concluido", label: "Concluido" },
  { value: "arquivado", label: "Arquivado" },
  { value: "condenado", label: "Condenado" },
  { value: "absolvido", label: "Absolvido" },
];

const ETICA_TIPOS = [
  { value: "quebra de decoro", label: "Quebra de Decoro" },
  { value: "condenacao criminal", label: "Condenacao Criminal" },
  { value: "conduta incompativel", label: "Conduta Incompativel" },
  { value: "representacao", label: "Representacao" },
  { value: "processo disciplinar", label: "Processo Disciplinar" },
];

function FeedbackMessage({ message, isError }: { message: string; isError: boolean }) {
  if (!message) return null;
  return (
    <p className={`text-sm mt-2 ${isError ? "text-civic-red" : "text-civic-green"}`}>
      {message}
    </p>
  );
}

export default function AdminPage() {
  const { token, isAuthenticated, pronto } = useAuth();
  const router = useRouter();

  // Promessa create form
  const [promPoliticoId, setPromPoliticoId] = useState("");
  const [promTexto, setPromTexto] = useState("");
  const [promCategoria, setPromCategoria] = useState("");
  const [promFonteUrl, setPromFonteUrl] = useState("");
  const [promDataPromessa, setPromDataPromessa] = useState("");
  const [promStatus, setPromStatus] = useState("em_andamento");
  const [promMsg, setPromMsg] = useState("");
  const [promErr, setPromErr] = useState(false);
  const [promLoading, setPromLoading] = useState(false);

  // Promessa update form
  const [promUpdateId, setPromUpdateId] = useState("");
  const [promUpdateTexto, setPromUpdateTexto] = useState("");
  const [promUpdateCategoria, setPromUpdateCategoria] = useState("");
  const [promUpdateFonteUrl, setPromUpdateFonteUrl] = useState("");
  const [promUpdateDataPromessa, setPromUpdateDataPromessa] = useState("");
  const [promUpdateStatus, setPromUpdateStatus] = useState("");
  const [promUpdateMsg, setPromUpdateMsg] = useState("");
  const [promUpdateErr, setPromUpdateErr] = useState(false);
  const [promUpdateLoading, setPromUpdateLoading] = useState(false);

  // Etica create form
  const [etPoliticoId, setEtPoliticoId] = useState("");
  const [etTipo, setEtTipo] = useState("quebra de decoro");
  const [etDescricao, setEtDescricao] = useState("");
  const [etFonteUrl, setEtFonteUrl] = useState("");
  const [etData, setEtData] = useState("");
  const [etStatus, setEtStatus] = useState("em_andamento");
  const [etMsg, setEtMsg] = useState("");
  const [etErr, setEtErr] = useState(false);
  const [etLoading, setEtLoading] = useState(false);

  // Etica update form
  const [etUpdateId, setEtUpdateId] = useState("");
  const [etUpdateTipo, setEtUpdateTipo] = useState("");
  const [etUpdateDescricao, setEtUpdateDescricao] = useState("");
  const [etUpdateFonteUrl, setEtUpdateFonteUrl] = useState("");
  const [etUpdateData, setEtUpdateData] = useState("");
  const [etUpdateStatus, setEtUpdateStatus] = useState("");
  const [etUpdateMsg, setEtUpdateMsg] = useState("");
  const [etUpdateErr, setEtUpdateErr] = useState(false);
  const [etUpdateLoading, setEtUpdateLoading] = useState(false);

  // Sync etica
  const [syncMsg, setSyncMsg] = useState("");
  const [syncErr, setSyncErr] = useState(false);
  const [syncLoading, setSyncLoading] = useState(false);

  useEffect(() => {
    if (pronto && !isAuthenticated) {
      router.push("/login");
    }
  }, [pronto, isAuthenticated, router]);

  if (!isAuthenticated || !token) return null;

  async function handleCreatePromessa(e: FormEvent) {
    e.preventDefault();
    setPromLoading(true);
    setPromMsg("");
    try {
      const body: Record<string, unknown> = {
        politico_id: Number(promPoliticoId),
        texto: promTexto,
        categoria: promCategoria,
        status: promStatus,
      };
      if (promFonteUrl) body.fonte_url = promFonteUrl;
      if (promDataPromessa) body.data_promessa = promDataPromessa;
      await createPromessa(token!, body);
      setPromMsg("Promessa criada com sucesso.");
      setPromErr(false);
      setPromPoliticoId("");
      setPromTexto("");
      setPromCategoria("");
      setPromFonteUrl("");
      setPromDataPromessa("");
      setPromStatus("em_andamento");
    } catch (err) {
      setPromMsg(err instanceof Error ? err.message : "Erro ao criar promessa.");
      setPromErr(true);
    } finally {
      setPromLoading(false);
    }
  }

  async function handleUpdatePromessa(e: FormEvent) {
    e.preventDefault();
    setPromUpdateLoading(true);
    setPromUpdateMsg("");
    try {
      const body: Record<string, unknown> = {};
      if (promUpdateTexto) body.texto = promUpdateTexto;
      if (promUpdateCategoria) body.categoria = promUpdateCategoria;
      if (promUpdateFonteUrl) body.fonte_url = promUpdateFonteUrl;
      if (promUpdateDataPromessa) body.data_promessa = promUpdateDataPromessa;
      if (promUpdateStatus) body.status = promUpdateStatus;
      await updatePromessa(token!, Number(promUpdateId), body);
      setPromUpdateMsg("Promessa atualizada com sucesso.");
      setPromUpdateErr(false);
    } catch (err) {
      setPromUpdateMsg(err instanceof Error ? err.message : "Erro ao atualizar promessa.");
      setPromUpdateErr(true);
    } finally {
      setPromUpdateLoading(false);
    }
  }

  async function handleCreateEtica(e: FormEvent) {
    e.preventDefault();
    setEtLoading(true);
    setEtMsg("");
    try {
      const body: Record<string, unknown> = {
        politico_id: Number(etPoliticoId),
        tipo: etTipo,
        status: etStatus,
      };
      if (etDescricao) body.descricao = etDescricao;
      if (etFonteUrl) body.fonte_url = etFonteUrl;
      if (etData) body.data = etData;
      await createEtica(token!, body);
      setEtMsg("Registro de etica criado com sucesso.");
      setEtErr(false);
      setEtPoliticoId("");
      setEtTipo("quebra de decoro");
      setEtDescricao("");
      setEtFonteUrl("");
      setEtData("");
      setEtStatus("em_andamento");
    } catch (err) {
      setEtMsg(err instanceof Error ? err.message : "Erro ao criar registro de etica.");
      setEtErr(true);
    } finally {
      setEtLoading(false);
    }
  }

  async function handleUpdateEtica(e: FormEvent) {
    e.preventDefault();
    setEtUpdateLoading(true);
    setEtUpdateMsg("");
    try {
      const body: Record<string, unknown> = {};
      if (etUpdateTipo) body.tipo = etUpdateTipo;
      if (etUpdateDescricao) body.descricao = etUpdateDescricao;
      if (etUpdateFonteUrl) body.fonte_url = etUpdateFonteUrl;
      if (etUpdateData) body.data = etUpdateData;
      if (etUpdateStatus) body.status = etUpdateStatus;
      await updateEtica(token!, Number(etUpdateId), body);
      setEtUpdateMsg("Registro de etica atualizado com sucesso.");
      setEtUpdateErr(false);
    } catch (err) {
      setEtUpdateMsg(err instanceof Error ? err.message : "Erro ao atualizar registro de etica.");
      setEtUpdateErr(true);
    } finally {
      setEtUpdateLoading(false);
    }
  }

  async function handleSyncEtica() {
    setSyncLoading(true);
    setSyncMsg("");
    try {
      await syncEtica(token!);
      setSyncMsg("Sync de etica iniciado com sucesso.");
      setSyncErr(false);
    } catch (err) {
      setSyncMsg(err instanceof Error ? err.message : "Erro ao sincronizar etica.");
      setSyncErr(true);
    } finally {
      setSyncLoading(false);
    }
  }

  return (
    <>
      <Navbar />
      <main className="max-w-3xl mx-auto px-4 py-8">
        <h1 className="text-2xl font-bold text-civic-blue mb-3">Painel Admin</h1>
        <div className="mb-6 flex flex-wrap gap-3">
          <Link href="/admin/sincronizacao" className="inline-flex min-h-11 items-center px-4 rounded-lg bg-civic-blue text-white dark:text-background text-sm font-medium hover:opacity-90">
            Sincronização dos dados
          </Link>
          <Link href="/admin/dados" className="inline-flex min-h-11 items-center px-4 rounded-lg border border-border bg-card text-foreground text-sm font-medium hover:bg-muted">
            Cobertura e qualidade dos dados
          </Link>
        </div>

        <Tabs defaultValue="promessas">
          <TabsList>
            <TabsTrigger value="promessas">Promessas</TabsTrigger>
            <TabsTrigger value="etica">Etica</TabsTrigger>
          </TabsList>

          {/* ── Promessas Tab ── */}
          <TabsContent value="promessas" className="mt-4 space-y-6">
            <Card className="p-4">
              <h2 className="text-lg font-semibold mb-4">Criar Promessa</h2>
              <form onSubmit={handleCreatePromessa} className="space-y-3">
                <div>
                  <Label htmlFor="prom-politico">Politico ID</Label>
                  <Input
                    id="prom-politico"
                    type="number"
                    required
                    value={promPoliticoId}
                    onChange={(e) => setPromPoliticoId(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="prom-texto">Texto</Label>
                  <Input
                    id="prom-texto"
                    required
                    value={promTexto}
                    onChange={(e) => setPromTexto(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="prom-categoria">Categoria</Label>
                  <Input
                    id="prom-categoria"
                    required
                    value={promCategoria}
                    onChange={(e) => setPromCategoria(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="prom-fonte">Fonte URL (opcional)</Label>
                  <Input
                    id="prom-fonte"
                    type="url"
                    value={promFonteUrl}
                    onChange={(e) => setPromFonteUrl(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="prom-data">Data da Promessa (opcional)</Label>
                  <Input
                    id="prom-data"
                    type="date"
                    value={promDataPromessa}
                    onChange={(e) => setPromDataPromessa(e.target.value)}
                  />
                </div>
                <div>
                  <Label>Status</Label>
                  <Select value={promStatus} onValueChange={(v) => setPromStatus(String(v))}>
                    <SelectTrigger className="w-full">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {PROMESSA_STATUS.map((s) => (
                        <SelectItem key={s.value} value={s.value}>
                          {s.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <Button type="submit" disabled={promLoading}>
                  {promLoading ? "Criando..." : "Criar Promessa"}
                </Button>
                <FeedbackMessage message={promMsg} isError={promErr} />
              </form>
            </Card>

            <Card className="p-4">
              <h2 className="text-lg font-semibold mb-4">Atualizar Promessa</h2>
              <form onSubmit={handleUpdatePromessa} className="space-y-3">
                <div>
                  <Label htmlFor="prom-update-id">ID da Promessa</Label>
                  <Input
                    id="prom-update-id"
                    type="number"
                    required
                    value={promUpdateId}
                    onChange={(e) => setPromUpdateId(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="prom-update-texto">Texto (opcional)</Label>
                  <Input
                    id="prom-update-texto"
                    value={promUpdateTexto}
                    onChange={(e) => setPromUpdateTexto(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="prom-update-categoria">Categoria (opcional)</Label>
                  <Input
                    id="prom-update-categoria"
                    value={promUpdateCategoria}
                    onChange={(e) => setPromUpdateCategoria(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="prom-update-fonte">Fonte URL (opcional)</Label>
                  <Input
                    id="prom-update-fonte"
                    type="url"
                    value={promUpdateFonteUrl}
                    onChange={(e) => setPromUpdateFonteUrl(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="prom-update-data">Data da Promessa (opcional)</Label>
                  <Input
                    id="prom-update-data"
                    type="date"
                    value={promUpdateDataPromessa}
                    onChange={(e) => setPromUpdateDataPromessa(e.target.value)}
                  />
                </div>
                <div>
                  <Label>Status (opcional)</Label>
                  <Select value={promUpdateStatus} onValueChange={(v) => setPromUpdateStatus(String(v))}>
                    <SelectTrigger className="w-full">
                      <SelectValue placeholder="Selecione" />
                    </SelectTrigger>
                    <SelectContent>
                      {PROMESSA_STATUS.map((s) => (
                        <SelectItem key={s.value} value={s.value}>
                          {s.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <Button type="submit" disabled={promUpdateLoading}>
                  {promUpdateLoading ? "Atualizando..." : "Atualizar Promessa"}
                </Button>
                <FeedbackMessage message={promUpdateMsg} isError={promUpdateErr} />
              </form>
            </Card>
          </TabsContent>

          {/* ── Etica Tab ── */}
          <TabsContent value="etica" className="mt-4 space-y-6">
            <Card className="p-4">
              <h2 className="text-lg font-semibold mb-4">Criar Registro de Etica</h2>
              <form onSubmit={handleCreateEtica} className="space-y-3">
                <div>
                  <Label htmlFor="et-politico">Politico ID</Label>
                  <Input
                    id="et-politico"
                    type="number"
                    required
                    value={etPoliticoId}
                    onChange={(e) => setEtPoliticoId(e.target.value)}
                  />
                </div>
                <div>
                  <Label>Tipo</Label>
                  <Select value={etTipo} onValueChange={(v) => setEtTipo(String(v))}>
                    <SelectTrigger className="w-full">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {ETICA_TIPOS.map((t) => (
                        <SelectItem key={t.value} value={t.value}>
                          {t.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="et-descricao">Descricao (opcional)</Label>
                  <Input
                    id="et-descricao"
                    value={etDescricao}
                    onChange={(e) => setEtDescricao(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="et-fonte">Fonte URL (opcional)</Label>
                  <Input
                    id="et-fonte"
                    type="url"
                    value={etFonteUrl}
                    onChange={(e) => setEtFonteUrl(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="et-data">Data (opcional)</Label>
                  <Input
                    id="et-data"
                    type="date"
                    value={etData}
                    onChange={(e) => setEtData(e.target.value)}
                  />
                </div>
                <div>
                  <Label>Status</Label>
                  <Select value={etStatus} onValueChange={(v) => setEtStatus(String(v))}>
                    <SelectTrigger className="w-full">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {ETICA_STATUS.map((s) => (
                        <SelectItem key={s.value} value={s.value}>
                          {s.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <Button type="submit" disabled={etLoading}>
                  {etLoading ? "Criando..." : "Criar Registro"}
                </Button>
                <FeedbackMessage message={etMsg} isError={etErr} />
              </form>
            </Card>

            <Card className="p-4">
              <h2 className="text-lg font-semibold mb-4">Atualizar Registro de Etica</h2>
              <form onSubmit={handleUpdateEtica} className="space-y-3">
                <div>
                  <Label htmlFor="et-update-id">ID do Registro</Label>
                  <Input
                    id="et-update-id"
                    type="number"
                    required
                    value={etUpdateId}
                    onChange={(e) => setEtUpdateId(e.target.value)}
                  />
                </div>
                <div>
                  <Label>Tipo (opcional)</Label>
                  <Select value={etUpdateTipo} onValueChange={(v) => setEtUpdateTipo(String(v))}>
                    <SelectTrigger className="w-full">
                      <SelectValue placeholder="Selecione" />
                    </SelectTrigger>
                    <SelectContent>
                      {ETICA_TIPOS.map((t) => (
                        <SelectItem key={t.value} value={t.value}>
                          {t.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="et-update-descricao">Descricao (opcional)</Label>
                  <Input
                    id="et-update-descricao"
                    value={etUpdateDescricao}
                    onChange={(e) => setEtUpdateDescricao(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="et-update-fonte">Fonte URL (opcional)</Label>
                  <Input
                    id="et-update-fonte"
                    type="url"
                    value={etUpdateFonteUrl}
                    onChange={(e) => setEtUpdateFonteUrl(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="et-update-data">Data (opcional)</Label>
                  <Input
                    id="et-update-data"
                    type="date"
                    value={etUpdateData}
                    onChange={(e) => setEtUpdateData(e.target.value)}
                  />
                </div>
                <div>
                  <Label>Status (opcional)</Label>
                  <Select value={etUpdateStatus} onValueChange={(v) => setEtUpdateStatus(String(v))}>
                    <SelectTrigger className="w-full">
                      <SelectValue placeholder="Selecione" />
                    </SelectTrigger>
                    <SelectContent>
                      {ETICA_STATUS.map((s) => (
                        <SelectItem key={s.value} value={s.value}>
                          {s.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <Button type="submit" disabled={etUpdateLoading}>
                  {etUpdateLoading ? "Atualizando..." : "Atualizar Registro"}
                </Button>
                <FeedbackMessage message={etUpdateMsg} isError={etUpdateErr} />
              </form>
            </Card>

            <Card className="p-4">
              <h2 className="text-lg font-semibold mb-4">Sincronizar Etica</h2>
              <p className="text-sm text-muted-foreground mb-3">
                Inicia a sincronizacao de dados de etica a partir da API externa.
              </p>
              <Button onClick={handleSyncEtica} disabled={syncLoading}>
                {syncLoading ? "Sincronizando..." : "Sync Etica"}
              </Button>
              <FeedbackMessage message={syncMsg} isError={syncErr} />
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </>
  );
}
