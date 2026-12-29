"""O que estava em votação, a partir só do que a Câmara e o Senado publicam (ADR 013).

Nada aqui é deduzido: ou a frase é da fonte, ou a resposta diz que a fonte não informou. A explicação em
linguagem simples é fixa por tipo de votação e explica o termo, não o conteúdo do projeto.
"""
from __future__ import annotations

import re

INFORMADO = "informado"
NAO_INFORMADO = "nao_informado"
# A votação foi gravada antes de guardarmos o texto de abertura: não dá para dizer que a fonte não informa
NAO_COLETADO = "nao_coletado"

_PLACAR = re.compile(r"\s*\b(?:sim|n[ãa]o)\s*:\s*\d.*$", re.IGNORECASE | re.DOTALL)
_TURNO = re.compile(r"^(?:continuação da )?votação,?(?: quanto ao mérito,?)? em (?:turno único|(?:primeiro|segundo) turno)\.?$",
                    re.IGNORECASE)
# Registros que dizem o resultado sem dizer de quê
_REGISTRO_VAGO = re.compile(
    r"^(?:(?:aprovad|rejeitad)[oa]s? [oa]s? (?:requerimento|preferência|destaque|emenda|parecer|recurso)s?"
    r"|(?:mantido|suprimido) o (?:texto|dispositivo)|aprovad[oa]|rejeitad[oa])\.?$",
    re.IGNORECASE,
)
# "ressalvados os destaques", "com parecer…" e "exceto…" falam de outra coisa, não do que está em votação
_RESSALVA = re.compile(r",?\s*\b(?:ressalvad[oa]s?\b|exceto\b|com parecer\b|nos termos d).*$",
                       re.IGNORECASE | re.DOTALL)

_EMENDA = r"\bemendas?\b(?! à constituição)"
_DESTAQUE = r"\bdtq\b|destaque para votação em separado|\bdestacad[oa]s?\b|(?:mantido|suprimido) o texto"

# A ordem importa: o pedido vem antes do projeto que ele cita, e a emenda, antes do texto que ela muda
_EXPLICACOES: tuple[tuple[str, str], ...] = tuple((p, t) for p, t in (
    (r"redação final",
     "Confirmação da versão final do texto que já tinha sido aprovado."),
    (r"requerimento.*urgência|urgência.*requerimento",
     "Pedido para o projeto andar mais rápido, sem cumprir todos os prazos e etapas. Não é a votação do projeto em si."),
    (r"requerimento.*retirada.*pauta",
     "Pedido para tirar o projeto da lista de votações do dia. Não é a votação do projeto em si."),
    (r"requerimento.*adiamento",
     "Pedido para deixar a discussão ou a votação para depois. Não é a votação do projeto em si."),
    (r"requerimento.*interst[íi]cio",
     "Pedido para dispensar o intervalo mínimo entre uma votação e outra. Não é a votação do projeto em si."),
    (r"preferência",
     "Pedido para um texto ser votado antes de outro. Não é a votação do projeto em si."),
    (r"requerimento",
     "Requerimento é um pedido feito por parlamentares. Não é a votação do projeto em si."),
    (r"\brecurso\b",
     "Pedido para o plenário rever uma decisão tomada antes, como a de uma comissão."),
    (r"\bemendas? do senado\b",
     "Mudança feita pelo Senado num projeto que já tinha passado pela Câmara."),
    (r"\bemendas? de redação\b",
     "Ajuste na escrita do texto, sem mudar o conteúdo."),
    (_EMENDA,
     "Emenda é uma proposta de mudança no texto do projeto."),
    (_DESTAQUE,
     "Um trecho foi separado para ser votado sozinho, à parte do resto do texto."),
    (r"substitutiv[oa]",
     "Versão nova, que troca o texto inteiro do projeto."),
    (r"proposta de emenda à constituição|\bpec\b",
     "Proposta para mudar a Constituição. Precisa passar por dois turnos em cada Casa, com três quintos dos votos."),
    (r"medida provisória|\bmpv\b|\bplv\b|projeto de lei de conversão",
     "Regra criada pelo presidente da República que já vale quando é publicada, mas precisa do Congresso para virar lei."),
    (r"projeto de lei complementar|\bplp\b",
     "Votação do projeto de lei complementar, que precisa da maioria de todos os membros da Casa."),
    (r"projeto de decreto legislativo|\bpdl\b",
     "Votação do projeto de decreto legislativo, que trata de temas que só o Congresso decide e não vai para sanção."),
    (r"projeto de resolução",
     "Votação do projeto de resolução, que trata de temas da própria Casa ou de competência só dela."),
    (r"projeto de lei\b|\bpl\b",
     "Votação do projeto de lei."),
    (r"^votação nominal d[ao] (?:mensagem|ofício) .*\s[-–]\s",
     "Indicação de uma pessoa para um cargo que depende da aprovação do Senado."),
))


def sem_placar(texto: str | None) -> str:
    """"Rejeitado o Requerimento. Sim: 79; Não: 240" -> "Rejeitado o Requerimento."."""
    return _PLACAR.sub("", texto or "").strip()


def _numeros(texto: str) -> set[str]:
    return {n.replace(".", "") for n in re.findall(r"(?:n[º°.o]*|emenda de plenário)\s*(\d[\d.]*)", texto.lower())}


def _abertura_combina(abertura: str, registro: str) -> bool:
    """A abertura é mesmo desta votação?

    A Câmara publica a *última* abertura antes do registro, que pode ser de outra votação: há "Destaque 4" ao lado de
    "Rejeitado o Requerimento". Na dúvida, não combina, e a tela fica com o registro.
    """
    a, r = abertura.lower(), registro.lower()
    if re.search(r"(?:mantido|suprimido) o (?:texto|dispositivo)", r):
        return bool(re.search(_DESTAQUE, a))
    for termo in ("requerimento", "preferência", "recurso", "redação final"):
        if termo in r or (termo in a and termo != "preferência"):
            return termo in r and termo in a
    if re.search(_EMENDA, r):
        if not re.search(_EMENDA, a):
            return False
        # Pelo menos um número em comum, quando os dois lados trazem número
        return not (_numeros(a) and _numeros(r)) or bool(_numeros(a) & _numeros(r))
    return not re.search(rf"{_DESTAQUE}|{_EMENDA}", a)


def _explicar(texto: str) -> str | None:
    alvo = _RESSALVA.sub("", texto).lower()
    return next((explicacao for padrao, explicacao in _EXPLICACOES if re.search(padrao, alvo, re.DOTALL)), None)


def _fonte_url(casa: str, id_externo: str | None, proposicao_id: str | None) -> str | None:
    """Página oficial, montada só com códigos que a própria fonte deu."""
    id_externo = id_externo or ""
    if casa == "camara":
        # O id da votação na Câmara é "<código da proposição>-<sequência>"
        m = re.fullmatch(r"(\d+)-\d+", id_externo)
        return f"https://www.camara.leg.br/propostas-legislativas/{m[1]}" if m else None
    if casa == "senado":
        if (proposicao_id or "").isdigit():
            return f"https://www25.senado.leg.br/web/atividade/materias/-/materia/{proposicao_id}"
        m = re.match(r"senado-(\d+)(?:-|$)", id_externo)
        return f"https://www25.senado.leg.br/web/atividade/sessao-plenaria/-/pauta/{m[1]}" if m else None
    return None


def o_que_foi_votado(
    casa: str, descricao: str | None, texto_abertura: str | None = None,
    id_externo: str | None = None, proposicao_id: str | None = None,
) -> dict:
    """Campos da resposta da API sobre o que estava em votação."""
    registro = sem_placar(descricao)
    abertura = (texto_abertura or "").strip()
    em_votacao = None
    if casa == "camara" and abertura and not _TURNO.match(abertura) and _abertura_combina(abertura, registro):
        em_votacao = abertura
    elif registro and not _REGISTRO_VAGO.match(registro):
        em_votacao = registro

    if em_votacao:
        situacao = INFORMADO
    elif casa == "camara" and texto_abertura is None:
        situacao = NAO_COLETADO
    else:
        situacao = NAO_INFORMADO
    return {
        "em_votacao": em_votacao,
        "em_votacao_situacao": situacao,
        "registro_oficial": registro or None,
        # Sem o objeto, ainda dá para explicar o termo do registro ("Rejeitado o Requerimento")
        "explicacao": _explicar(em_votacao or registro),
        "fonte_url": _fonte_url(casa, id_externo, proposicao_id),
    }
