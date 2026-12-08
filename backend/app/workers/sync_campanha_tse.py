"""Campanha eleitoral pelos arquivos de dados abertos do TSE (cdn.tse.jus.br).

O DivulgaCand recusa acesso automático; os mesmos números saem nos arquivos públicos:
- consulta_cand_<ano>.zip: candidatos (nome de urna, UF, cargo, SQ_CANDIDATO, situação);
- prestacao_de_contas_eleitorais_candidatos_<ano>.zip: receitas e despesas contratadas.

O zip das contas tem ~430 MB; lemos só os dois CSVs nacionais, por pedaços (HTTP Range),
sem baixar o arquivo inteiro nem guardá-lo em disco.
"""
from __future__ import annotations

import asyncio
import csv
import io
import logging
import re
import unicodedata
import zipfile
from collections.abc import Awaitable, Callable, Iterable, Iterator
from dataclasses import dataclass, field
from datetime import date, datetime
from types import SimpleNamespace

import httpx
from sqlalchemy import select

logger = logging.getLogger(__name__)

BASE = "https://cdn.tse.jus.br/estatistica/sead/odsele"
FONTE_URL = "https://dadosabertos.tse.jus.br/dataset/prestacao-de-contas-eleitorais-{ano}"
# Deputado federal e senador (códigos do TSE)
CARGOS = {"6": "deputado_federal", "5": "senador"}
PEDACO = 8 * 1024 * 1024


class ArquivoRemoto(io.RawIOBase):
    """Arquivo HTTP só-leitura com seek, lido em pedaços de 8 MB (para o zipfile)."""

    def __init__(self, url: str, client: httpx.Client):
        self.url, self.client, self.pos = url, client, 0
        r = client.head(url)
        r.raise_for_status()
        self.tamanho = int(r.headers["content-length"])
        self._ini, self._buf = 0, b""

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = {0: offset, 1: self.pos + offset, 2: self.tamanho + offset}[whence]
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.tamanho - self.pos
        if n == 0 or self.pos >= self.tamanho:
            return b""
        fim = min(self.pos + n, self.tamanho)
        if not (self._ini <= self.pos and fim <= self._ini + len(self._buf)):
            ate = min(max(fim, self.pos + PEDACO), self.tamanho)
            r = self.client.get(self.url, headers={"Range": f"bytes={self.pos}-{ate - 1}"})
            r.raise_for_status()
            self._ini, self._buf = self.pos, r.content
        dados = self._buf[self.pos - self._ini: fim - self._ini]
        self.pos += len(dados)
        return dados

    def readinto(self, b):
        dados = self.read(len(b))
        b[: len(dados)] = dados
        return len(dados)


def _linhas_csv(zf: zipfile.ZipFile, nome: str) -> Iterator[dict]:
    with zf.open(nome) as bruto:
        texto = io.TextIOWrapper(bruto, encoding="latin-1", newline="")
        yield from csv.DictReader(texto, delimiter=";")


def normalizar(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sem_acento.strip().upper())


def valor(texto: str | None) -> float:
    if not texto or texto.startswith("#"):
        return 0.0
    return float(texto.replace(".", "").replace(",", "."))


def _data(texto: str | None) -> date | None:
    try:
        return datetime.strptime(texto or "", "%d/%m/%Y").date()
    except ValueError:
        return None


@dataclass
class Candidato:
    sq: str
    uf: str
    cargo: str
    numero: str
    nome: str
    nome_urna: str
    nascimento: date | None
    situacao: str
    cpf: str = ""
    # Candidatura sem resultado (substituída, cancelada): perde para a outra no desempate
    encerrada: bool = False


@dataclass
class Contas:
    receitas: float = 0.0
    despesas: float = 0.0
    pessoas_fisicas: float = 0.0
    fundo_partidario: float = 0.0
    fundo_eleitoral: float = 0.0
    tem_receita: bool = False
    tem_despesa: bool = False


def ler_candidatos(linhas: Iterable[dict]) -> list[Candidato]:
    out = []
    for r in linhas:
        cargo = CARGOS.get((r.get("CD_CARGO") or "").strip())
        if not cargo:
            continue
        situacao = r.get("DS_SIT_TOT_TURNO") or ""
        encerrada = situacao.startswith("#")
        if encerrada:
            situacao = r.get("DS_SITUACAO_CANDIDATURA") or ""
        out.append(Candidato(
            sq=r["SQ_CANDIDATO"], uf=r["SG_UF"], cargo=cargo, numero=r.get("NR_CANDIDATO") or "",
            nome=r.get("NM_CANDIDATO") or "", nome_urna=r.get("NM_URNA_CANDIDATO") or "",
            nascimento=_data(r.get("DT_NASCIMENTO")), situacao=situacao.title(),
            cpf=re.sub(r"\D", "", r.get("NR_CPF_CANDIDATO") or ""), encerrada=encerrada,
        ))
    return out


def associar(politicos: Iterable, candidatos: list[Candidato]) -> dict[int, Candidato]:
    """politico_id -> candidatura, sem ambiguidade (nunca associar dinheiro ao homônimo).

    Pelo CPF quando o político o tiver (vem da Câmara); senão, nome exato (de urna ou
    civil) na mesma UF. Se sobrar mais de uma, descarta candidaturas sem resultado e
    desempata pela data de nascimento; se ainda assim sobrar mais de uma, fica de fora.
    """
    por_uf: dict[str, list[Candidato]] = {}
    por_cpf: dict[str, list[Candidato]] = {}
    for c in candidatos:
        por_uf.setdefault(c.uf, []).append(c)
        if len(c.cpf) == 11:
            por_cpf.setdefault(c.cpf, []).append(c)
    out = {}
    for p in politicos:
        cpf = re.sub(r"\D", "", getattr(p, "cpf", None) or "")
        if len(cpf) == 11:
            lista = por_cpf.get(cpf, [])
        else:
            nomes = {normalizar(n) for n in (p.nome, getattr(p, "nome_social", None),
                                             getattr(p, "nome_civil", None)) if n}
            lista = [c for c in por_uf.get(p.estado or "", [])
                     if nomes & {normalizar(c.nome_urna), normalizar(c.nome)}]
        # Um segundo turno repete o candidato com o mesmo SQ
        lista = list({c.sq: c for c in lista}.values())
        if len(lista) > 1:
            lista = [c for c in lista if not c.encerrada] or lista
        nasc = getattr(p, "data_nascimento", None)
        if len(lista) > 1 and nasc:
            lista = [c for c in lista if c.nascimento == nasc]
        if len(lista) == 1:
            out[p.id] = lista[0]
    return out


def complementar(politicos: Iterable, client: httpx.Client) -> list[SimpleNamespace]:
    """Dados de identificação que não guardamos: CPF e nome civil (Câmara), nome completo (Senado)."""
    from app.core.config import settings

    out = []
    for p in politicos:
        extra = {"cpf": None, "nome_civil": None, "data_nascimento": getattr(p, "data_nascimento", None)}
        try:
            if getattr(p, "id_externo_camara", None):
                r = client.get(f"{settings.CAMARA_API_BASE_URL}/deputados/{p.id_externo_camara}")
                r.raise_for_status()
                d = r.json()["dados"]
                extra.update(cpf=d.get("cpf"), nome_civil=d.get("nomeCivil"),
                             data_nascimento=_data_iso(d.get("dataNascimento")) or extra["data_nascimento"])
            elif getattr(p, "id_externo_senado", None):
                r = client.get(f"{settings.SENADO_API_BASE_URL}/senador/{p.id_externo_senado}",
                               headers={"Accept": "application/json"})
                r.raise_for_status()
                d = r.json()["DetalheParlamentar"]["Parlamentar"]
                extra.update(nome_civil=(d.get("IdentificacaoParlamentar") or {}).get("NomeCompletoParlamentar"),
                             data_nascimento=_data_iso((d.get("DadosBasicosParlamentar") or {}).get("DataNascimento"))
                             or extra["data_nascimento"])
            else:
                continue
        except (httpx.HTTPError, KeyError, ValueError) as e:
            logger.warning("Sem dados de identificação de %s: %s", p.nome, e)
            continue
        out.append(SimpleNamespace(id=p.id, nome=p.nome, nome_social=getattr(p, "nome_social", None),
                                   estado=p.estado, **extra))
    return out


def _data_iso(texto: str | None) -> date | None:
    try:
        return date.fromisoformat((texto or "")[:10])
    except ValueError:
        return None


def somar_receitas(linhas: Iterable[dict], sqs: set[str], contas: dict[str, Contas]):
    for r in linhas:
        sq = r.get("SQ_CANDIDATO")
        if sq not in sqs:
            continue
        c = contas.setdefault(sq, Contas())
        v = valor(r.get("VR_RECEITA"))
        c.receitas += v
        c.tem_receita = True
        fonte = normalizar(r.get("DS_FONTE_RECEITA") or "")
        origem = normalizar(r.get("DS_ORIGEM_RECEITA") or "")
        if "ESPECIAL" in fonte:
            c.fundo_eleitoral += v
        elif "PARTIDARIO" in fonte:
            c.fundo_partidario += v
        elif "PESSOAS FISICAS" in origem or "INTERNET" in origem:
            c.pessoas_fisicas += v


def somar_despesas(linhas: Iterable[dict], sqs: set[str], contas: dict[str, Contas]):
    for r in linhas:
        sq = r.get("SQ_CANDIDATO")
        if sq not in sqs:
            continue
        c = contas.setdefault(sq, Contas())
        c.despesas += valor(r.get("VR_DESPESA_CONTRATADA"))
        c.tem_despesa = True


@dataclass
class Leitura:
    candidatos: list[Candidato]
    contas: dict[str, Contas] = field(default_factory=dict)


def _ler_tse(ano: int, sqs_de: Callable[[list[Candidato], httpx.Client], set[str]], avisar: Callable[[str], None]) -> Leitura:
    """Parte bloqueante (rede + CSV): roda numa thread."""
    with httpx.Client(timeout=120.0, follow_redirects=True) as client:
        avisar("lendo a lista de candidatos")
        zc = zipfile.ZipFile(ArquivoRemoto(f"{BASE}/consulta_cand/consulta_cand_{ano}.zip", client))
        leitura = Leitura(ler_candidatos(_linhas_csv(zc, f"consulta_cand_{ano}_BRASIL.csv")))
        avisar("associando parlamentares às candidaturas")
        sqs = sqs_de(leitura.candidatos, client)

        url = f"{BASE}/prestacao_contas/prestacao_de_contas_eleitorais_candidatos_{ano}.zip"
        zp = zipfile.ZipFile(ArquivoRemoto(url, client))
        avisar("somando as receitas")
        somar_receitas(_linhas_csv(zp, f"receitas_candidatos_{ano}_BRASIL.csv"), sqs, leitura.contas)
        avisar("somando as despesas contratadas")
        somar_despesas(_linhas_csv(zp, f"despesas_contratadas_candidatos_{ano}_BRASIL.csv"), sqs, leitura.contas)
    return leitura


async def sync_campanha_tse(ano: int, progresso: Callable[[str], Awaitable[None]] | None = None) -> int:
    """Grava receitas e despesas de `ano` para deputados e senadores atuais. Devolve quantos gravou."""
    from app.core.database import async_session
    from app.models.financiamento import FinanciamentoCampanha
    from app.models.politico import Politico

    loop = asyncio.get_running_loop()

    def avisar(msg: str):
        if progresso:
            asyncio.run_coroutine_threadsafe(progresso(f"Campanha {ano}: {msg}"), loop)

    async with async_session() as db:
        politicos = (await db.execute(
            select(Politico.id, Politico.nome, Politico.nome_social, Politico.estado, Politico.data_nascimento,
                   Politico.id_externo_camara, Politico.id_externo_senado)
            .where(Politico.cargo_atual.in_(("deputado", "senador")))
        )).all()

    associados: dict[int, Candidato] = {}

    def sqs_de(candidatos, client):
        associados.update(associar(politicos, candidatos))
        # Nome de urna diferente do parlamentar ("Carol de Toni"): tenta CPF e nome civil
        faltam = [p for p in politicos if p.id not in associados]
        associados.update(associar(complementar(faltam, client), candidatos))
        return {c.sq for c in associados.values()}

    leitura = await asyncio.to_thread(_ler_tse, ano, sqs_de, avisar)
    logger.info("Campanha %d: %d parlamentares associados a candidaturas", ano, len(associados))

    async with async_session() as db:
        existentes = {
            r.politico_id: r for r in (await db.execute(
                select(FinanciamentoCampanha).where(FinanciamentoCampanha.ano_eleicao == ano)
            )).scalars()
        }
        gravados = 0
        for politico_id, cand in associados.items():
            contas = leitura.contas.get(cand.sq)
            if not contas:
                continue  # candidatura sem prestação de contas publicada
            campos = {
                "cargo_disputado": cand.cargo,
                "numero_candidato": cand.numero,
                # Sem lançamento no arquivo = não informado (não é zero)
                "total_receitas": round(contas.receitas, 2) if contas.tem_receita else None,
                "total_despesas": round(contas.despesas, 2) if contas.tem_despesa else None,
                "doacoes_pf": round(contas.pessoas_fisicas, 2) if contas.tem_receita else None,
                "doacoes_pj": None,  # proibidas desde 2015
                "fundo_partidario": round(contas.fundo_partidario, 2) if contas.tem_receita else None,
                "fundo_eleitoral": round(contas.fundo_eleitoral, 2) if contas.tem_receita else None,
                "situacao_candidatura": cand.situacao or None,
                "fonte_url": FONTE_URL.format(ano=ano),
            }
            registro = existentes.get(politico_id)
            if registro is None:
                db.add(FinanciamentoCampanha(politico_id=politico_id, ano_eleicao=ano, **campos))
            else:
                for k, v in campos.items():
                    setattr(registro, k, v)
            gravados += 1
        await db.commit()
    return gravados
