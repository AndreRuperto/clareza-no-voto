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
import { Footer } from "@/components/footer";
import { CheckCircle2, ChevronRight, Database, RefreshCw, XCircle } from "lucide-react";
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

const PROMESSA_STATUS = [
  { value: "impossivel_avaliar", label: "Impossível avaliar" },
  { value: "cumprida", label: "Cumprida" },
  { value: "em_andamento", label: "Em andamento" },
  { value: "descumprida", label: "Descumprida" },
];

const ETICA_STATUS = [
  { value: "em_andamento", label: "Em andamento" },
  { value: "sem_desfecho", label: "Desfecho não localizado" },
  { value: "concluido", label: "Concluído" },
  { value: "encerrado_conselho", label: "Encerrado no Conselho" },
  { value: "prejudicado", label: "Prejudicado" },
  { value: "retirado", label: "Retirado pelo autor" },
  { value: "arquivado", label: "Arquivado" },
  { value: "condenado", label: "Condenado" },
  { value: "absolvido", label: "Absolvido" },
];

const ETICA_TIPOS = [
  { value: "quebra de decoro", label: "Quebra de decoro" },
  { value: "condenacao criminal", label: "Condenação criminal" },
  { value: "conduta incompativel", label: "Conduta incompatível" },
  { value: "representacao", label: "Representação" },
  { value: "processo disciplinar", label: "Processo disciplinar" },
];

/** Resultado de um envio: ícone + palavra; verde e vermelho só aqui no admin. */
function FeedbackMessage({ message, isError }: { message: string; isError: boolean }) {
  if (!message) return null;
  const Icone = isError ? XCircle : CheckCircle2;
  return (
    <p
      role={isError ? "alert" : "status"}
      className={`flex items-start gap-2 rounded-lg px-3 py-2 text-sm ${isError ? "bg-falha-claro text-falha" : "bg-ok-claro text-ok"}`}
    >
      <Icone aria-hidden className="mt-0.5 size-4 shrink-0" strokeWidth={2.25} />
      {message}
    </p>
  );
}

function Campo({ id, rotulo, opcional, children }: { id?: string; rotulo: string; opcional?: boolean; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id} className="text-sm font-semibold text-tinta">
        {rotulo}
        {opcional && <span className="font-normal text-tinta-2"> (opcional)</span>}
      </Label>
      {children}
    </div>
  );
}

function Escolha({ valor, onChange, opcoes, placeholder }: {
  valor: string; onChange: (v: string) => void; opcoes: { value: string; label: string }[]; placeholder?: string;
}) {
  return (
    <Select value={valor} onValueChange={(v) => onChange(String(v))}>
      <SelectTrigger className="w-full">
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent>
        {opcoes.map((o) => (
          <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function Bloco({ id, titulo, descricao, children }: { id: string; titulo: string; descricao?: string; children: React.ReactNode }) {
  return (
    <section aria-labelledby={id} className="rounded-xl border border-filete bg-folha p-5 sm:p-6">
      <h3 id={id} className="font-sans text-lg font-semibold text-tinta [font-stretch:100%]">{titulo}</h3>
      {descricao && <p className="mt-1 text-sm text-tinta-2">{descricao}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

const BOTAO = "min-h-11 rounded-lg bg-tinta px-5 text-sm font-semibold text-folha hover:bg-tinta/90";
const BOTAO_SECUNDARIO = "min-h-11 rounded-lg border-[1.5px] border-tinta bg-folha px-5 text-sm font-semibold text-tinta hover:bg-grafite-claro";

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
      setPromMsg("Promessa salva.");
      setPromErr(false);
      setPromPoliticoId("");
      setPromTexto("");
      setPromCategoria("");
      setPromFonteUrl("");
      setPromDataPromessa("");
      setPromStatus("em_andamento");
    } catch (err) {
      setPromMsg(err instanceof Error ? err.message : "Não deu para salvar a promessa.");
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
      setPromUpdateMsg("Promessa corrigida.");
      setPromUpdateErr(false);
    } catch (err) {
      setPromUpdateMsg(err instanceof Error ? err.message : "Não deu para corrigir a promessa.");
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
      setEtMsg("Apontamento salvo.");
      setEtErr(false);
      setEtPoliticoId("");
      setEtTipo("quebra de decoro");
      setEtDescricao("");
      setEtFonteUrl("");
      setEtData("");
      setEtStatus("em_andamento");
    } catch (err) {
      setEtMsg(err instanceof Error ? err.message : "Não deu para salvar o apontamento.");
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
      setEtUpdateMsg("Apontamento corrigido.");
      setEtUpdateErr(false);
    } catch (err) {
      setEtUpdateMsg(err instanceof Error ? err.message : "Não deu para corrigir o apontamento.");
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
      setSyncMsg("Busca iniciada. Os apontamentos novos aparecem nas fichas quando ela terminar.");
      setSyncErr(false);
    } catch (err) {
      setSyncMsg(err instanceof Error ? err.message : "Não deu para iniciar a busca.");
      setSyncErr(true);
    } finally {
      setSyncLoading(false);
    }
  }

  return (
    <>
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 pb-16 pt-8">
        <h1 className="text-[32px] font-extrabold leading-tight tracking-tight text-tinta">Administração</h1>
        <p className="mt-1 max-w-prose text-sm text-tinta-2">
          Atualize os dados, confira a cobertura e registre promessas e apontamentos de ética à mão.
        </p>

        <nav aria-label="Ferramentas" className="mt-6">
          <ul className="overflow-hidden rounded-xl border border-filete bg-folha">
            {[
              { href: "/admin/sincronizacao", Icone: RefreshCw, titulo: "Sincronização dos dados", texto: "Rotina diária, partes avulsas e histórico" },
              { href: "/admin/dados", Icone: Database, titulo: "Cobertura e qualidade dos dados", texto: "Quanto de cada dado já temos, por estado e cargo" },
            ].map(({ href, Icone, titulo, texto }) => (
              <li key={href} className="border-b border-grafite-claro last:border-b-0">
                <Link href={href} className="flex min-h-16 items-center gap-3 px-4 py-3 hover:bg-papel">
                  <span aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-grafite-claro text-tinta">
                    <Icone className="size-5" />
                  </span>
                  <span className="flex min-w-0 flex-1 flex-col">
                    <span className="text-[15px] font-semibold text-tinta">{titulo}</span>
                    <span className="text-[13px] text-tinta-2">{texto}</span>
                  </span>
                  <ChevronRight aria-hidden className="size-[18px] shrink-0 text-tinta-2" />
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        <h2 className="mb-3 mt-10 text-2xl font-extrabold tracking-tight text-tinta">Registro manual</h2>
        <Tabs defaultValue="promessas">
          <TabsList>
            <TabsTrigger value="promessas">Promessas</TabsTrigger>
            <TabsTrigger value="etica">Ética</TabsTrigger>
          </TabsList>

          <TabsContent value="promessas" className="mt-4 space-y-5">
            <Bloco id="criar-promessa" titulo="Nova promessa">
              <form onSubmit={handleCreatePromessa} className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <Campo id="prom-politico" rotulo="ID do parlamentar">
                    <Input id="prom-politico" type="number" inputMode="numeric" required value={promPoliticoId} onChange={(e) => setPromPoliticoId(e.target.value)} />
                  </Campo>
                  <Campo id="prom-categoria" rotulo="Categoria">
                    <Input id="prom-categoria" required value={promCategoria} onChange={(e) => setPromCategoria(e.target.value)} />
                  </Campo>
                </div>
                <Campo id="prom-texto" rotulo="Texto da promessa">
                  <Input id="prom-texto" required value={promTexto} onChange={(e) => setPromTexto(e.target.value)} />
                </Campo>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Campo id="prom-fonte" rotulo="Link da fonte" opcional>
                    <Input id="prom-fonte" type="url" value={promFonteUrl} onChange={(e) => setPromFonteUrl(e.target.value)} />
                  </Campo>
                  <Campo id="prom-data" rotulo="Data da promessa" opcional>
                    <Input id="prom-data" type="date" value={promDataPromessa} onChange={(e) => setPromDataPromessa(e.target.value)} />
                  </Campo>
                </div>
                <Campo rotulo="Situação">
                  <Escolha valor={promStatus} onChange={setPromStatus} opcoes={PROMESSA_STATUS} />
                </Campo>
                <Button type="submit" disabled={promLoading} className={BOTAO}>
                  {promLoading ? "Salvando…" : "Salvar promessa"}
                </Button>
                <FeedbackMessage message={promMsg} isError={promErr} />
              </form>
            </Bloco>

            <Bloco id="editar-promessa" titulo="Corrigir uma promessa" descricao="Preencha só o que for mudar.">
              <form onSubmit={handleUpdatePromessa} className="space-y-4">
                <Campo id="prom-update-id" rotulo="ID da promessa">
                  <Input id="prom-update-id" type="number" inputMode="numeric" required value={promUpdateId} onChange={(e) => setPromUpdateId(e.target.value)} />
                </Campo>
                <Campo id="prom-update-texto" rotulo="Texto" opcional>
                  <Input id="prom-update-texto" value={promUpdateTexto} onChange={(e) => setPromUpdateTexto(e.target.value)} />
                </Campo>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Campo id="prom-update-categoria" rotulo="Categoria" opcional>
                    <Input id="prom-update-categoria" value={promUpdateCategoria} onChange={(e) => setPromUpdateCategoria(e.target.value)} />
                  </Campo>
                  <Campo id="prom-update-data" rotulo="Data da promessa" opcional>
                    <Input id="prom-update-data" type="date" value={promUpdateDataPromessa} onChange={(e) => setPromUpdateDataPromessa(e.target.value)} />
                  </Campo>
                </div>
                <Campo id="prom-update-fonte" rotulo="Link da fonte" opcional>
                  <Input id="prom-update-fonte" type="url" value={promUpdateFonteUrl} onChange={(e) => setPromUpdateFonteUrl(e.target.value)} />
                </Campo>
                <Campo rotulo="Situação" opcional>
                  <Escolha valor={promUpdateStatus} onChange={setPromUpdateStatus} opcoes={PROMESSA_STATUS} placeholder="Manter como está" />
                </Campo>
                <Button type="submit" disabled={promUpdateLoading} className={BOTAO}>
                  {promUpdateLoading ? "Salvando…" : "Salvar correção"}
                </Button>
                <FeedbackMessage message={promUpdateMsg} isError={promUpdateErr} />
              </form>
            </Bloco>
          </TabsContent>

          <TabsContent value="etica" className="mt-4 space-y-5">
            <Bloco id="criar-etica" titulo="Novo apontamento de ética">
              <form onSubmit={handleCreateEtica} className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <Campo id="et-politico" rotulo="ID do parlamentar">
                    <Input id="et-politico" type="number" inputMode="numeric" required value={etPoliticoId} onChange={(e) => setEtPoliticoId(e.target.value)} />
                  </Campo>
                  <Campo rotulo="Tipo">
                    <Escolha valor={etTipo} onChange={setEtTipo} opcoes={ETICA_TIPOS} />
                  </Campo>
                </div>
                <Campo id="et-descricao" rotulo="Descrição" opcional>
                  <Input id="et-descricao" value={etDescricao} onChange={(e) => setEtDescricao(e.target.value)} />
                </Campo>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Campo id="et-fonte" rotulo="Link da fonte" opcional>
                    <Input id="et-fonte" type="url" value={etFonteUrl} onChange={(e) => setEtFonteUrl(e.target.value)} />
                  </Campo>
                  <Campo id="et-data" rotulo="Data" opcional>
                    <Input id="et-data" type="date" value={etData} onChange={(e) => setEtData(e.target.value)} />
                  </Campo>
                </div>
                <Campo rotulo="Situação">
                  <Escolha valor={etStatus} onChange={setEtStatus} opcoes={ETICA_STATUS} />
                </Campo>
                <Button type="submit" disabled={etLoading} className={BOTAO}>
                  {etLoading ? "Salvando…" : "Salvar apontamento"}
                </Button>
                <FeedbackMessage message={etMsg} isError={etErr} />
              </form>
            </Bloco>

            <Bloco id="editar-etica" titulo="Corrigir um apontamento" descricao="Preencha só o que for mudar.">
              <form onSubmit={handleUpdateEtica} className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <Campo id="et-update-id" rotulo="ID do apontamento">
                    <Input id="et-update-id" type="number" inputMode="numeric" required value={etUpdateId} onChange={(e) => setEtUpdateId(e.target.value)} />
                  </Campo>
                  <Campo rotulo="Tipo" opcional>
                    <Escolha valor={etUpdateTipo} onChange={setEtUpdateTipo} opcoes={ETICA_TIPOS} placeholder="Manter como está" />
                  </Campo>
                </div>
                <Campo id="et-update-descricao" rotulo="Descrição" opcional>
                  <Input id="et-update-descricao" value={etUpdateDescricao} onChange={(e) => setEtUpdateDescricao(e.target.value)} />
                </Campo>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Campo id="et-update-fonte" rotulo="Link da fonte" opcional>
                    <Input id="et-update-fonte" type="url" value={etUpdateFonteUrl} onChange={(e) => setEtUpdateFonteUrl(e.target.value)} />
                  </Campo>
                  <Campo id="et-update-data" rotulo="Data" opcional>
                    <Input id="et-update-data" type="date" value={etUpdateData} onChange={(e) => setEtUpdateData(e.target.value)} />
                  </Campo>
                </div>
                <Campo rotulo="Situação" opcional>
                  <Escolha valor={etUpdateStatus} onChange={setEtUpdateStatus} opcoes={ETICA_STATUS} placeholder="Manter como está" />
                </Campo>
                <Button type="submit" disabled={etUpdateLoading} className={BOTAO}>
                  {etUpdateLoading ? "Salvando…" : "Salvar correção"}
                </Button>
                <FeedbackMessage message={etUpdateMsg} isError={etUpdateErr} />
              </form>
            </Bloco>

            <Bloco id="sync-etica" titulo="Buscar apontamentos nas fontes" descricao="Busca de novo os dados de ética nas fontes oficiais. Pode levar alguns minutos.">
              <div className="space-y-3">
                <Button onClick={handleSyncEtica} disabled={syncLoading} className={BOTAO_SECUNDARIO}>
                  {syncLoading ? "Buscando…" : "Buscar agora"}
                </Button>
                <FeedbackMessage message={syncMsg} isError={syncErr} />
              </div>
            </Bloco>
          </TabsContent>
        </Tabs>
      </main>
      <Footer />
    </>
  );
}
