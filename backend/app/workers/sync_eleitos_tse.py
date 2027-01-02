"""Importação incremental dos ELEITOS (não candidatos em geral) pelo TSE.

Fontes: consulta_cand_2022.zip, consulta_cand_2024.zip e
consulta_cand_2026.zip. Esses arquivos registram o resultado eleitoral,
não confirmam permanência no cargo (afastamentos, renúncias, cassações
etc. exigem fontes legislativas).

Virada estadual de 2027 (decisões de 01/01/2027, docs/posses-2027.md):
presidente NÃO é cargo do sistema; quem sai vira ex-governador /
ex-deputado-estadual / ex-deputado-distrital, preservando a ficha; e a
importação de 2026 é manual e supervisionada, nunca job agendado. Cada
cargo só importa a partir da sua posse (governador e deputado distrital
em 06/01/2027, deputado estadual em 01/02/2027); antes disso, só
dry_run. Os códigos CD_ELEICAO de 2026 (6259/6260, eleições estaduais)
foram lidos do consulta_cand_2026.zip real em 01/01/2027 — 27
governadores e 1.059 deputados estaduais/distritais eleitos no arquivo.
"""
import asyncio
import csv
import io
import logging
import re
import tempfile
import unicodedata
import zipfile
from datetime import date, datetime

import httpx
from sqlalchemy import select

from app.core.database import async_session
from app.models.politico import Politico

logger = logging.getLogger(__name__)

CARGOS = {
    2022: {"3": "governador", "7": "deputado_estadual", "8": "deputado_distrital"},
    2024: {"11": "prefeito", "13": "vereador"},
    2026: {"3": "governador", "7": "deputado_estadual", "8": "deputado_distrital"},
}
ELEICOES_ORDINARIAS = {
    2022: {"546", "547"}, 2024: {"619", "620"}, 2026: {"6259", "6260"},
}
# Cargo ativo -> cargo de quem saiu na virada. A ficha continua existindo
# (histórico), só deixa de contar como em exercício.
EX_CARGO = {
    "governador": "ex-governador",
    "deputado_estadual": "ex-deputado-estadual",
    "deputado_distrital": "ex-deputado-distrital",
}
# Posse por cargo na virada de 2027: governador/distrital em 06/01
# (EC 111/2021 e Lei Orgânica do DF), deputado estadual em 01/02.
POSSES_2026 = {
    "governador": date(2027, 1, 6),
    "deputado_distrital": date(2027, 1, 6),
    "deputado_estadual": date(2027, 2, 1),
}
# Mínimo de eleitos esperado numa importação completa de 2026, para a
# transição para ex-* nunca rodar sobre arquivo truncado: 27 governadores,
# 24 distritais (DF) e 1.035 estaduais, lidos do arquivo real.
MINIMO_ELEITOS_2026 = {"governador": 27, "deputado_distrital": 24, "deputado_estadual": 1035}
UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
MANDATOS = {
    2022: (date(2023, 1, 1), date(2026, 12, 31)),
    2024: (date(2025, 1, 1), date(2028, 12, 31)),
}
# 2026 tem posse por cargo, então o mandato também é por cargo: quatro
# anos a partir da posse (governador/distrital até 05/01/2031, deputado
# estadual até 31/01/2031).
MANDATOS_2026 = {
    "governador": (date(2027, 1, 6), date(2031, 1, 5)),
    "deputado_distrital": (date(2027, 1, 6), date(2031, 1, 5)),
    "deputado_estadual": (date(2027, 2, 1), date(2031, 1, 31)),
}
TSE_CANDIDATOS = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_{ano}.zip"
)


def _data(value: str | None):
    if not value or value in ("#NULO", "#NE", "-1"):
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def _csvs(z: zipfile.ZipFile):
    all_files = [p for p in z.namelist() if p.lower().endswith(".csv")]
    brasil = [p for p in all_files if "BRASIL" in p.upper()]
    return brasil or all_files


def _eleito(row: dict, ano: int, cargo_filter: set[str] | None):
    # Os ZIPs também recebem eleições suplementares posteriores ao ano nominal.
    # Elas precisam de outro fluxo para definir posse/substituição, não destes mandatos.
    if (row.get("CD_ELEICAO") or "").strip() not in ELEICOES_ORDINARIAS[ano]:
        return None
    cargo = CARGOS[ano].get((row.get("CD_CARGO") or "").strip())
    if not cargo or (cargo_filter and cargo not in cargo_filter):
        return None
    resultado = (row.get("DS_SIT_TOT_TURNO") or "").strip().upper()
    if not resultado.startswith("ELEITO"):
        return None
    sq = (row.get("SQ_CANDIDATO") or "").strip()
    nome = (row.get("NM_URNA_CANDIDATO") or "").strip()
    uf = (row.get("SG_UF") or "").strip()
    if not sq or not nome or len(uf) != 2:
        return None
    municipio = (row.get("NM_UE") or "").strip().title() if ano == 2024 else None
    # O link de foto só usa o formato conhecido de 2024; falha no link não é
    # preenchimento válido e deve ser verificada separadamente no painel.
    sg_ue = (row.get("SG_UE") or "").strip()
    foto = (
        f"https://divulgacandcontas.tse.jus.br/divulga/rest/arquivo/img/2045202024/{sq}/{sg_ue}"
        if ano == 2024 and sg_ue else None
    )
    cpf = re.sub(r"\D", "", row.get("NR_CPF_CANDIDATO") or "")
    inicio, fim = MANDATOS_2026[cargo] if ano == 2026 else MANDATOS[ano]
    return {
        "id_externo_tse": sq,
        "cpf": cpf if len(cpf) == 11 else None,
        "nome": nome.title(),
        "nome_social": (row.get("NM_CANDIDATO") or "").strip().title() or None,
        "cargo_atual": cargo,
        "partido": (row.get("SG_PARTIDO") or "").strip() or None,
        "estado": uf,
        "municipio": municipio or None,
        "foto_url": foto,
        "data_nascimento": _data(row.get("DT_NASCIMENTO")),
        "data_inicio_mandato": inicio,
        "data_fim_mandato": fim,
    }


def _normalizar(nome: str | None) -> str:
    texto = unicodedata.normalize("NFKD", nome or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).strip().upper()


def _casar_pessoa(parsed: dict, por_sq: dict, por_cpf: dict, por_identidade: dict):
    """Casa o eleito com a ficha existente sem duplicar reeleito.

    SQ_CANDIDATO muda a cada eleição, então a ordem é: SQ (mesma eleição,
    rerun), CPF (identidade forte, quando a ficha já tem) e, por último,
    nome civil + data de nascimento + UF — só se o casamento for único e
    não houver CPF conflitante. Ambíguo não casa: vira ficha nova e o
    log acusa, para revisão manual em vez de fusão errada.
    """
    politico = por_sq.get(parsed["id_externo_tse"])
    if politico is not None:
        return politico
    if parsed.get("cpf"):
        politico = por_cpf.get(parsed["cpf"])
        if politico is not None:
            return politico
    if parsed.get("nome_social") and parsed.get("data_nascimento"):
        chave = (_normalizar(parsed["nome_social"]), parsed["data_nascimento"], parsed["estado"])
        candidatos = [
            c for c in por_identidade.get(chave, [])
            if not (parsed.get("cpf") and c.cpf and re.sub(r"\D", "", c.cpf) != parsed["cpf"])
        ]
        if len(candidatos) == 1:
            return candidatos[0]
        if len(candidatos) > 1:
            logger.warning(
                "TSE: casamento ambíguo para %s (%s), %d fichas; criando ficha nova",
                parsed["nome_social"], parsed["estado"], len(candidatos),
            )
    return None


async def _sync_eleitos_tse(
    ano: int = 2024, cargos: set[str] | None = None, *,
    uf: str | None = None, limit: int | None = None, dry_run: bool = False,
    hoje: date | None = None,
) -> int:
    if ano not in CARGOS:
        raise ValueError("Ano não suportado. Use 2022, 2024 ou 2026.")
    if cargos and not cargos.issubset(set(CARGOS[ano].values())):
        raise ValueError("Cargo incompatível com a eleição")
    if uf is not None and uf not in UFS:
        raise ValueError("UF inválida")
    if limit is not None and (isinstance(limit, bool) or limit < 1):
        raise ValueError("O limite deve ser positivo")
    cargos_alvo = cargos or set(CARGOS[ano].values())
    if ano == 2026 and not dry_run:
        # Importação manual e supervisionada, só depois da posse de cada
        # cargo: resultado eleitoral não é posse. Antes da posse, dry_run.
        hoje = hoje or date.today()
        pendentes = {c: POSSES_2026[c] for c in cargos_alvo if hoje < POSSES_2026[c]}
        if pendentes:
            detalhe = ", ".join(f"{c} em {d.strftime('%d/%m/%Y')}" for c, d in sorted(pendentes.items()))
            raise ValueError(
                f"Posse ainda não aconteceu ({detalhe}); rode com dry_run=True "
                "ou restrinja cargos aos já empossados."
            )

    # 1) Coleta os eleitos do arquivo (sem tocar no banco ainda).
    eleitos: list[dict] = []
    vistos: set[str] = set()
    async with httpx.AsyncClient(follow_redirects=True, timeout=180) as client:
        # Arquivo grande: processa do disco e as linhas CSV em streaming,
        # sem response.content nem f.read() de dezenas de milhões de linhas.
        with tempfile.TemporaryFile() as temp:
            async with client.stream("GET", TSE_CANDIDATOS.format(ano=ano)) as resp:
                resp.raise_for_status()
                async for chunk in resp.aiter_bytes(chunk_size=1024 * 1024):
                    temp.write(chunk)
            temp.seek(0)
            with zipfile.ZipFile(temp) as zipf:
                arquivos = _csvs(zipf)
                if not arquivos:
                    raise ValueError("Nenhum CSV encontrado no arquivo do TSE")
                for arquivo in arquivos:
                    logger.info("Processando %s", arquivo)
                    with zipf.open(arquivo) as raw:
                        reader = csv.DictReader(
                            io.TextIOWrapper(raw, encoding="latin-1", newline=""),
                            delimiter=";", quotechar='"',
                        )
                        for row in reader:
                            parsed = _eleito(row, ano, cargos)
                            if not parsed or (uf and parsed["estado"] != uf):
                                continue
                            if parsed["id_externo_tse"] in vistos:
                                continue
                            vistos.add(parsed["id_externo_tse"])
                            eleitos.append(parsed)
                            if limit is not None and len(eleitos) >= limit:
                                break
                    if limit is not None and len(eleitos) >= limit:
                        break

    # Importação completa de 2026 (sem UF/limite) é a que faz a virada:
    # quem estava no cargo e não está entre os eleitos vira ex-*. Com
    # arquivo truncado isso aposentaria gente em exercício, então o
    # mínimo esperado por cargo é conferido antes de qualquer escrita.
    virada = ano == 2026 and uf is None and limit is None
    if virada:
        por_cargo: dict[str, int] = {}
        for parsed in eleitos:
            por_cargo[parsed["cargo_atual"]] = por_cargo.get(parsed["cargo_atual"], 0) + 1
        faltando = {
            c: (por_cargo.get(c, 0), MINIMO_ELEITOS_2026[c])
            for c in cargos_alvo if por_cargo.get(c, 0) < MINIMO_ELEITOS_2026[c]
        }
        if faltando:
            raise ValueError(
                f"Eleitos abaixo do mínimo esperado {faltando}; arquivo do TSE "
                "incompleto ou códigos errados — nada foi importado."
            )

    # 2) Aplica numa transação só: casa a pessoa, atualiza/cria e, na
    # virada completa, aposenta quem saiu.
    novos = atualizados = aposentados = 0
    async with async_session() as db:
        result = await db.execute(select(Politico))
        todos = result.scalars().all()
        por_sq = {p.id_externo_tse: p for p in todos if p.id_externo_tse}
        por_cpf = {}
        por_identidade: dict[tuple, list] = {}
        for p in todos:
            cpf = re.sub(r"\D", "", p.cpf or "")
            if len(cpf) == 11:
                por_cpf.setdefault(cpf, p)
            if p.nome_social and p.data_nascimento and p.estado:
                chave = (_normalizar(p.nome_social), p.data_nascimento, p.estado)
                por_identidade.setdefault(chave, []).append(p)

        em_exercicio: set[int] = set()
        for parsed in eleitos:
            politico = _casar_pessoa(parsed, por_sq, por_cpf, por_identidade)
            if politico is not None and politico.cargo_atual in ("deputado", "senador"):
                # Parlamentar federal em exercício não vira ficha estadual/municipal.
                continue
            if politico is not None and ano != 2026 and politico.cargo_atual in ("ex-deputado", "ex-senador"):
                continue
            # Em 2026, ex-parlamentar federal eleito governador/deputado estadual
            # reusa a própria ficha: cargo_atual passa a ser o novo cargo e o
            # histórico federal (votos, gastos) continua na mesma ficha.
            if politico is None:
                novos += 1
                if not dry_run:
                    politico = Politico(**parsed)
                    db.add(politico)
                    await db.flush()
                    por_sq[parsed["id_externo_tse"]] = politico
                    if parsed.get("cpf"):
                        por_cpf.setdefault(parsed["cpf"], politico)
                    em_exercicio.add(politico.id)
                continue
            atualizados += 1
            em_exercicio.add(politico.id)
            if dry_run:
                continue
            for campo in ("nome", "nome_social", "partido", "estado", "municipio"):
                if parsed[campo]:
                    setattr(politico, campo, parsed[campo])
            if ano == 2026:
                # Virada: cargo e datas do novo mandato sobrescrevem os do
                # mandato anterior (é o ponto da importação), e o SQ novo
                # passa a identificar a mesma ficha.
                politico.cargo_atual = parsed["cargo_atual"]
                politico.data_inicio_mandato = parsed["data_inicio_mandato"]
                politico.data_fim_mandato = parsed["data_fim_mandato"]
                politico.id_externo_tse = parsed["id_externo_tse"]
                por_sq[parsed["id_externo_tse"]] = politico
            for campo in ("foto_url", "data_nascimento", "data_inicio_mandato", "data_fim_mandato", "cpf"):
                if getattr(politico, campo) is None and parsed.get(campo) is not None:
                    setattr(politico, campo, parsed[campo])
            db.add(politico)

        if virada:
            for p in todos:
                if p.cargo_atual in cargos_alvo and p.id not in em_exercicio:
                    aposentados += 1
                    if not dry_run:
                        p.cargo_atual = EX_CARGO[p.cargo_atual]
                        db.add(p)
        if not dry_run:
            await db.commit()

    logger.info(
        "TSE %s (uf=%s, simulação=%s): %d novos, %d atualizados, %d aposentados (ex-*)",
        ano, uf, dry_run, novos, atualizados, aposentados,
    )
    return novos + atualizados


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:
        @celery_app.task(name="app.workers.sync_eleitos_tse.sync_eleitos_tse", bind=True, max_retries=2)
        def sync_eleitos_tse(self, ano: int = 2024, uf: str | None = None,
                             limit: int | None = None, dry_run: bool = False,
                             cargos: list[str] | None = None):
            try:
                return asyncio.run(_sync_eleitos_tse(
                    ano, set(cargos) if cargos else None, uf=uf, limit=limit, dry_run=dry_run,
                ))
            except Exception as exc:
                logger.exception("Falha importação TSE %s", ano)
                raise self.retry(exc=exc, countdown=120) from exc
except ImportError:
    pass


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)
    simular = "--simular" in sys.argv
    print(asyncio.run(_sync_eleitos_tse(int(sys.argv[1]), dry_run=simular)), "registros", "(simulação)" if simular else "")
