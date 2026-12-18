"""Cadastro das empresas e suas escalas de trabalho.

Para incluir/alterar uma empresa, basta editar o dicionário EMPRESAS abaixo.

Dias da semana (padrão Python): 0=segunda, 1=terça, 2=quarta,
3=quinta, 4=sexta, 5=sábado, 6=domingo.
"""

from datetime import date

SEGUNDA, TERCA, QUARTA, QUINTA, SEXTA, SABADO, DOMINGO = range(7)

# Jornada de 44h para 42h semanais a partir de 16/12/2026: de segunda a
# quinta a saída passa das 17:00 para as 16:30 (sexta continua 16:00)
JORNADA_42H = {
    "a_partir_de": date(2026, 12, 16),
    "descricao": "jornada de 42h semanais",
    "horario_excecoes": {
        SEGUNDA: {"saida": "16:30"},
        TERCA: {"saida": "16:30"},
        QUARTA: {"saida": "16:30"},
        QUINTA: {"saida": "16:30"},
    },
}

NOME_DIA_SEMANA = {
    SEGUNDA: "SEGUNDA-FEIRA",
    TERCA: "TERÇA-FEIRA",
    QUARTA: "QUARTA-FEIRA",
    QUINTA: "QUINTA-FEIRA",
    SEXTA: "SEXTA-FEIRA",
    SABADO: "SÁBADO",
    DOMINGO: "DOMINGO",
}


EMPRESAS = {
    "MONTSUL": {
        "nome": "MONTSUL MONTAGENS E LOCAÇÕES LTDA",
        # Mudanças de jornada, em ordem de data
        "mudancas": [JORNADA_42H],
        "cnpj": "57.066.123/0001-42",
        # Este modelo traz o espelho da jornada no rodapé
        "modelo": "CARTÃO PONTO - MONTSUL.xlsx",
        "espelho_de_jornada": True,
        "dias_trabalhados": [SEGUNDA, TERCA, QUARTA, QUINTA, SEXTA],
        "horario_padrao": {
            "entrada": "07:00",
            "saida_almoco": "12:00",
            "volta_almoco": "13:00",
            "saida": "17:00",
        },
        # Sexta-feira encerra mais cedo
        "horario_excecoes": {
            SEXTA: {"saida": "16:00"},
        },
        # Variação aleatória de ±5 min na marcação
        "variacoes": {
            "entrada": True,
            "saida_almoco": False,
            "volta_almoco": False,
            "saida": True,
        },
    },
    "VAGNER": {
        "nome": "VAGNER BENTO PEREIRA",
        "cnpj": "39.436.093/0001-37",
        "modelo": "CARTÃO PONTO - VAGNER.xlsx",
        "espelho_de_jornada": False,
        "dias_trabalhados": [SEGUNDA, TERCA, QUARTA, QUINTA, SEXTA, SABADO],
        "horario_padrao": {
            "entrada": "06:00",
            "saida_almoco": "11:00",
            "volta_almoco": "12:00",
            "saida": "14:20",
        },
        "horario_excecoes": {},
        "variacoes": {
            "entrada": True,
            "saida_almoco": False,
            "volta_almoco": False,
            "saida": True,
        },
    },
    "AGROBENTO": {
        "nome": "AGRO BENTO SERVICOS AGRICOLA LTDA",
        "cnpj": "63.682.556/0001-25",
        # Mesma jornada e mesmo modelo de cartão da Vagner Bento Pereira
        "modelo": "CARTÃO PONTO - VAGNER.xlsx",
        "espelho_de_jornada": False,
        "dias_trabalhados": [SEGUNDA, TERCA, QUARTA, QUINTA, SEXTA, SABADO],
        "horario_padrao": {
            "entrada": "06:00",
            "saida_almoco": "11:00",
            "volta_almoco": "12:00",
            "saida": "14:20",
        },
        "horario_excecoes": {},
        "variacoes": {
            "entrada": True,
            "saida_almoco": False,
            "volta_almoco": False,
            "saida": True,
        },
    },
    "AGROMINAS": {
        "nome": "AGROMINAS SERVICOS AGRICOLA LTDA",
        # Mudanças de jornada, em ordem de data
        "mudancas": [JORNADA_42H],
        "cnpj": "46.571.309/0001-32",
        # Mesma jornada e mesmo modelo de cartão da Montsul
        "modelo": "CARTÃO PONTO - MONTSUL.xlsx",
        "espelho_de_jornada": True,
        "dias_trabalhados": [SEGUNDA, TERCA, QUARTA, QUINTA, SEXTA],
        "horario_padrao": {
            "entrada": "07:00",
            "saida_almoco": "12:00",
            "volta_almoco": "13:00",
            "saida": "17:00",
        },
        "horario_excecoes": {
            SEXTA: {"saida": "16:00"},
        },
        "variacoes": {
            "entrada": True,
            "saida_almoco": False,
            "volta_almoco": False,
            "saida": True,
        },
    },
}


def listar_empresas():
    """Retorna os códigos das empresas cadastradas."""
    return list(EMPRESAS.keys())


def obter_empresa(codigo):
    """Retorna os dados da empresa pelo código (ex: 'MONTSUL')."""
    codigo = str(codigo).strip().upper()
    if codigo not in EMPRESAS:
        disponiveis = ", ".join(listar_empresas())
        raise ValueError(
            f"Empresa '{codigo}' não cadastrada. Disponíveis: {disponiveis}"
        )
    return EMPRESAS[codigo]


def cabecalho_empresa(empresa):
    """Texto que vai na linha EMPRESA do cartão."""
    return f"{empresa['nome']} - CNPJ: {empresa['cnpj']}"


def horario_do_dia(empresa, dia_semana, data=None):
    """Horário da jornada para um dia da semana, já com as exceções aplicadas.

    Com a data, aplica também as mudanças de jornada que já valiam nela.
    """
    horario = dict(empresa["horario_padrao"])
    horario.update(empresa.get("horario_excecoes", {}).get(dia_semana, {}))
    for mudanca in empresa.get("mudancas", []):
        if data is not None and data >= mudanca["a_partir_de"]:
            horario.update(mudanca["horario_excecoes"].get(dia_semana, {}))
    return horario


def mudanca_no_periodo(empresa, inicio, fim):
    """A mudança de jornada que começa dentro do período, se houver."""
    for mudanca in empresa.get("mudancas", []):
        if inicio < mudanca["a_partir_de"] <= fim:
            return mudanca
    return None


def espelho_de_jornada(empresa, data=None):
    """Quadro da jornada para o rodapé do cartão, valendo na data informada.

    Devolve uma linha por dia da semana: (dia, entrada, saída, volta, saída).
    """
    linhas = []
    for dia in range(7):
        if dia == DOMINGO:
            marcacoes = ["DSR"] * 4
        elif dia not in empresa["dias_trabalhados"]:
            marcacoes = ["FOLGA"] * 4
        else:
            horario = horario_do_dia(empresa, dia, data)
            marcacoes = [
                horario["entrada"], horario["saida_almoco"],
                horario["volta_almoco"], horario["saida"],
            ]
        linhas.append((NOME_DIA_SEMANA[dia], *marcacoes))
    return linhas


def resumo_jornada(empresa):
    """Resumo legível da jornada, para exibir na interface."""
    dias = empresa["dias_trabalhados"]
    nomes_curtos = {
        SEGUNDA: "Seg", TERCA: "Ter", QUARTA: "Qua", QUINTA: "Qui",
        SEXTA: "Sex", SABADO: "Sáb", DOMINGO: "Dom",
    }
    faixa = f"{nomes_curtos[dias[0]]} a {nomes_curtos[dias[-1]]}"

    padrao = empresa["horario_padrao"]
    linhas = [
        f"Dias: {faixa}",
        f"Jornada: {padrao['entrada']} às {padrao['saida']} "
        f"(almoço {padrao['saida_almoco']} - {padrao['volta_almoco']})",
    ]

    for dia, ajuste in empresa.get("horario_excecoes", {}).items():
        detalhes = ", ".join(f"{campo}: {valor}" for campo, valor in ajuste.items())
        linhas.append(f"Exceção {NOME_DIA_SEMANA[dia].title()}: {detalhes}")

    for mudanca in empresa.get("mudancas", []):
        saidas = {ajuste.get("saida") for ajuste in mudanca["horario_excecoes"].values()}
        linhas.append(
            f"A partir de {mudanca['a_partir_de']:%d/%m/%Y}: seg a qui saída "
            f"{', '.join(sorted(s for s in saidas if s))} ({mudanca['descricao']})"
        )

    return "\n".join(linhas)
