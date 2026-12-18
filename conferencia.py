"""Conferência dos cartões ponto contra o holerite.

Lê o PDF de cartões já gerado (o arquivo que vai ser entregue) e compara
cada cartão com o holerite, sem reaproveitar nada do que o gerador calculou.

Uso:
    python conferencia.py HOLERITE.pdf CARTOES.pdf

Saída: um relatório com ERROS (o cartão contradiz o holerite) e AVISOS
(pontos que o holerite não permite conferir e precisam de olho humano).
Código de saída 0 sem erros, 1 com erros.

Regras conferidas em cada cartão:
- nome presente, sem repetição, e todos os funcionários do holerite no PDF
- cabeçalho com nome e CNPJ da empresa
- todos os dias do mês, sem dias a mais
- domingos, folgas da escala e feriados nos dias certos, sem trabalho neles
  (a não ser hora extra de 100%)
- horários dentro da escala da empresa no dia (entrada e saída com até
  5 minutos de variação, almoço exato), inclusive mudanças de jornada
- faltas: quantidade igual ao holerite, nunca em domingo, folga ou feriado
- DSR: semanas com falta + feriados dessas semanas = desconto do holerite
- afastamento, férias e dias antes da admissão
- dias cobertos pelo cartão = dias de salário pagos (mês comercial de 30)
- horas extras de 50% e de 100% somando o mesmo que o holerite
"""

import calendar
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime

import pymupdf

import holerite
from empresas import DOMINGO, horario_do_dia, obter_empresa
from gerador import FERIADOS_BR

TOLERANCIA_MIN = 5


@dataclass
class Resultado:
    cartoes: int = 0
    erros: list = field(default_factory=list)
    avisos: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.erros

    def texto(self):
        linhas = [
            f"{self.cartoes} cartões conferidos: {len(self.erros)} erro(s), "
            f"{len(self.avisos)} aviso(s)"
        ]
        if self.erros:
            linhas.append("\nERROS (o cartão contradiz o holerite):")
            linhas += [f"  - {e}" for e in self.erros]
        if self.avisos:
            linhas.append("\nAVISOS (conferir à parte):")
            linhas += [f"  - {a}" for a in self.avisos]
        if self.ok:
            linhas.append("\nNenhuma divergência com o holerite.")
        return "\n".join(linhas)


# =====================================
# LEITURA DO HOLERITE
# =====================================
def _ler_holerite(caminho):
    """Dados do holerite por nome, lidos direto das rubricas."""
    registros = {r["nome"]: r for r in holerite.ler_holerite(caminho)}
    paginas, _ = holerite.ler_paginas(caminho)

    for linhas in paginas:
        nome = next((n for n in registros if any(l.endswith(" " + n) for l in linhas)), None)
        if not nome:
            continue
        referencia = {linhas[i]: linhas[i + 1] for i in range(len(linhas) - 1)}
        salario = next((v for k, v in referencia.items() if "SALARIO NORMAL" in k), None)
        dias = re.fullmatch(r"(\d{1,2})/\d{2}", salario or "")
        registros[nome]["dias_pagos"] = int(dias.group(1)) if dias else 0

    return registros


# =====================================
# LEITURA DO PDF DE CARTÕES
# =====================================
def _ler_cartoes(caminho, mes):
    """Cada página: nome, texto e, por dia, o texto da linha da tabela."""
    cartoes = []
    for pagina in pymupdf.open(caminho):
        texto = pagina.get_text()
        palavras = pagina.get_text("words")
        nome = re.search(r"NOME:\s*\n([^\n]+)", texto)

        datas = [
            ((y0 + y1) / 2, p) for x0, y0, x1, y1, p, *_ in palavras
            if x0 < 85 and re.fullmatch(r"\d{2}/\d{2}", p) and int(p[3:]) == mes
        ]
        linhas = defaultdict(list)
        for x0, y0, x1, y1, p, *_ in palavras:
            if x0 < 85 or not datas:
                continue
            meio = (y0 + y1) / 2
            centro, data = min(datas, key=lambda d: abs(d[0] - meio))
            if abs(centro - meio) < 6:
                linhas[int(data[:2])].append((x0, p))

        cartoes.append({
            "nome": nome.group(1).strip() if nome else "?",
            "texto": texto,
            "dias": {
                int(d[:2]): " ".join(p for _, p in sorted(linhas[int(d[:2])]))
                for _, d in datas
            },
        })
    return cartoes


def _minutos(inicio, fim):
    return int((datetime.strptime(fim, "%H:%M") - datetime.strptime(inicio, "%H:%M")).total_seconds() // 60)


def _perto(valor, alvo, variacao):
    tolerancia = TOLERANCIA_MIN if variacao else 0
    return abs(_minutos(alvo, valor)) <= tolerancia


# =====================================
# CONFERÊNCIA
# =====================================
def conferir(caminho_holerite, caminho_cartoes):
    registros = _ler_holerite(caminho_holerite)
    if not registros:
        raise ValueError("Nenhum funcionário encontrado no holerite.")

    primeiro = next(iter(registros.values()))
    mes, ano = primeiro["mes"], primeiro["ano"]
    ultimo_dia = calendar.monthrange(ano, mes)[1]
    empresa = obter_empresa(primeiro["empresa_codigo"])
    cabecalho = f"{empresa['nome']} - CNPJ: {empresa['cnpj']}"

    resultado = Resultado()
    cartoes = _ler_cartoes(caminho_cartoes, mes)
    resultado.cartoes = len(cartoes)
    erro, aviso = resultado.erros.append, resultado.avisos.append

    nomes = [c["nome"] for c in cartoes]
    for nome in sorted({n for n in nomes if nomes.count(n) > 1}):
        erro(f"{nome}: aparece {nomes.count(nome)} vezes no PDF")
    for nome in sorted(set(registros) - set(nomes)):
        erro(f"{nome}: está no holerite e não tem cartão")

    for cartao in cartoes:
        nome = cartao["nome"]
        if cabecalho not in cartao["texto"]:
            erro(f"{nome}: cabeçalho não traz {cabecalho}")
        if sorted(cartao["dias"]) != list(range(1, ultimo_dia + 1)):
            erro(f"{nome}: o cartão não tem exatamente os {ultimo_dia} dias do mês")
            continue

        registro = registros.get(nome)
        if registro is None:
            aviso(f"{nome}: não está no holerite (ex: demitido à parte) — conferir com a rescisão")
            _conferir_jornada(cartao, empresa, mes, ano, erro)
            continue

        _conferir_jornada(cartao, empresa, mes, ano, erro)
        _conferir_contra_holerite(cartao, registro, mes, ano, ultimo_dia, erro, aviso)

    return resultado


def _situacao(texto):
    """O que a linha do dia mostra: horários ou a ocorrência."""
    horas = re.findall(r"\b\d{2}:\d{2}\b", texto)
    if horas:
        return "HORA", horas
    return texto.split(" ")[0] if texto else "", []


def _conferir_jornada(cartao, empresa, mes, ano, erro):
    """Calendário e horários de cada dia, pela escala da empresa."""
    nome = cartao["nome"]
    variacoes = empresa["variacoes"]
    for dia, texto in cartao["dias"].items():
        data = date(ano, mes, dia)
        situacao, horas = _situacao(texto)
        folga = data.weekday() == DOMINGO or data.weekday() not in empresa["dias_trabalhados"]
        feriado = data in FERIADOS_BR

        if situacao != "HORA":
            if situacao in ("SÁBADO", "DOMINGO") and data.weekday() not in (5, 6):
                erro(f"{nome} {dia:02d}/{mes:02d}: marcado {situacao} num dia útil")
            if situacao == "DOMINGO" and data.weekday() != DOMINGO:
                erro(f"{nome} {dia:02d}/{mes:02d}: DOMINGO no dia errado")
            continue

        if folga or feriado:
            # só pode haver trabalho em domingo/feriado como hora extra de 100%
            if len(horas) not in (2, 4):
                erro(f"{nome} {dia:02d}/{mes:02d}: marcação estranha em folga/feriado: {horas}")
            continue

        jornada = horario_do_dia(empresa, data.weekday(), data)
        if len(horas) not in (4, 6):
            erro(f"{nome} {dia:02d}/{mes:02d}: {len(horas)} marcações ({horas})")
            continue
        esperado = [jornada["entrada"], jornada["saida_almoco"], jornada["volta_almoco"], jornada["saida"]]
        campos = ["entrada", "saida_almoco", "volta_almoco", "saida"]
        for valor, alvo, campo in zip(horas[:4], esperado, campos):
            if not _perto(valor, alvo, variacoes.get(campo, False)):
                erro(f"{nome} {dia:02d}/{mes:02d}: {campo.replace('_', ' ')} {valor}, a escala é {alvo}")
        if len(horas) == 6 and horas[4] != horas[3]:
            erro(f"{nome} {dia:02d}/{mes:02d}: hora extra não começa na saída ({horas[3]} x {horas[4]})")


def _conferir_contra_holerite(cartao, registro, mes, ano, ultimo_dia, erro, aviso):
    nome = cartao["nome"]
    situacoes = {d: _situacao(t) for d, t in cartao["dias"].items()}
    status = {d: s for d, (s, _) in situacoes.items()}

    faltas = sorted(d for d, s in status.items() if s == "FALTA")
    afastamento = [d for d, s in status.items() if s == "AFASTAMENTO"]
    ferias = [d for d, s in status.items() if s == "FÉRIAS"]
    admitido = [d for d, s in status.items() if s == "ADMITIDO"]
    desligado = [d for d, s in status.items() if s == "DESLIGADO"]

    # --- faltas ---
    if len(faltas) != registro["faltas"]:
        erro(f"{nome}: {len(faltas)} falta(s) no cartão, {registro['faltas']} no holerite")
    for dia in faltas:
        data = date(ano, mes, dia)
        if data.weekday() == DOMINGO or data in FERIADOS_BR:
            erro(f"{nome}: falta em domingo/feriado ({dia:02d}/{mes:02d})")

    # --- DSR: semanas com falta + feriados dessas semanas ---
    if registro.get("dsr_faltas"):
        semanas = {date(ano, mes, d).isocalendar()[1] for d in faltas}
        feriados = sum(
            1 for d, s in status.items()
            if date(ano, mes, d) in FERIADOS_BR and s not in ("FÉRIAS", "AFASTAMENTO", "ADMITIDO", "DESLIGADO")
            and date(ano, mes, d).isocalendar()[1] in semanas
        )
        if len(semanas) + feriados != registro["dsr_faltas"]:
            erro(
                f"{nome}: faltas em {len(semanas)} semana(s) + {feriados} feriado dão "
                f"{len(semanas) + feriados} DSR; o holerite desconta {registro['dsr_faltas']}"
            )

    # --- afastamento e férias ---
    if len(afastamento) != registro.get("dias_afastamento", 0) and registro.get("dias_pagos", 0):
        erro(f"{nome}: {len(afastamento)} dia(s) de afastamento, {registro.get('dias_afastamento', 0)} no holerite")
    if registro.get("dias_ferias") and len(ferias) != registro["dias_ferias"]:
        if abs(len(ferias) - registro["dias_ferias"]) == 1:
            aviso(
                f"{nome}: {len(ferias)} dia(s) de férias no cartão, {registro['dias_ferias']} no holerite "
                "(diferença de 1 dia é normal quando as férias atravessam um mês de 31: "
                "a folha conta 30 dias)"
            )
        else:
            erro(f"{nome}: {len(ferias)} dia(s) de férias, {registro['dias_ferias']} no holerite")
    if ferias and not registro.get("dias_ferias"):
        erro(f"{nome}: férias no cartão sem férias no holerite")

    # --- admissão ---
    inicio = holerite.dia_inicial_por_admissao(registro)
    if len(admitido) != inicio - 1 or any(d >= inicio for d in admitido):
        erro(f"{nome}: dias antes da admissão ({registro['admissao']}) marcados errado")
    for d, s in status.items():
        if d < inicio and s == "HORA":
            erro(f"{nome}: trabalho antes da admissão ({d:02d}/{mes:02d})")

    # --- dias cobertos x dias pagos (mês comercial de 30 dias) ---
    pagos = registro.get("dias_pagos")
    if pagos == 0:
        if len(afastamento) + len(desligado) + len(admitido) != ultimo_dia:
            erro(f"{nome}: o holerite não paga salário no mês, mas o cartão tem dias de trabalho")
    elif pagos is not None:
        no_vinculo = ultimo_dia - len(admitido) - len(desligado)
        cobertos = min(no_vinculo, 30) - len(afastamento) - len(ferias)
        if cobertos != pagos and not (ferias and abs(cobertos - pagos) == 1):
            erro(f"{nome}: o cartão cobre {cobertos} dia(s), o holerite paga {pagos}")

    # --- horas extras ---
    extra_50 = extra_100 = 0
    for d, (s, horas) in situacoes.items():
        data = date(ano, mes, d)
        if s != "HORA":
            continue
        if data.weekday() == DOMINGO or data in FERIADOS_BR:
            extra_100 += sum(_minutos(horas[i], horas[i + 1]) for i in range(0, len(horas), 2))
        elif len(horas) == 6:
            extra_50 += _minutos(horas[4], horas[5])
    if abs(extra_50 / 60 - registro["horas_extras"]) > 0.02:
        erro(f"{nome}: {extra_50 / 60:.2f}h de extra 50% no cartão, {registro['horas_extras']}h no holerite")
    if abs(extra_100 / 60 - registro["horas_extras_100"]) > 0.02:
        erro(f"{nome}: {extra_100 / 60:.2f}h de extra 100% no cartão, {registro['horas_extras_100']}h no holerite")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__.split("Saída:")[0].strip())
        sys.exit(2)
    final = conferir(sys.argv[1], sys.argv[2])
    print(final.texto())
    sys.exit(0 if final.ok else 1)
