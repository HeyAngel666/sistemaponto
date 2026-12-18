---
name: conferir-cartoes
description: Conferência obrigatória dos cartões ponto contra o holerite antes de entregar. Use SEMPRE que gerar, refazer ou receber um PDF de cartões ponto, e sempre que o usuário perguntar se os cartões estão certos, "100%", prontos para envio, ou pedir para conferir/analisar cartões. Nenhum PDF de cartões é entregue sem passar por ela.
---

# Conferência dos cartões ponto

Regra: **nenhum PDF de cartões vai para o usuário sem conferência com 0 erros.**
Confira sempre o arquivo exato que será entregue (o PDF final, depois de
qualquer junção ou troca de página), nunca uma versão anterior.

## 1. Rodar a conferência

Na pasta do sistema:

```
python conferencia.py "<HOLERITE.pdf>" "<CARTOES.pdf>"
```

- Saída 0 = sem erros; saída 1 = há erros. O relatório lista ERROS e AVISOS.
- Ela lê o PDF de cartões de volta, do zero, e compara com o holerite. Não
  reaproveita nada do que o gerador calculou.
- Se aparecer símbolo desconhecido no holerite (nome com `?`, funcionário
  faltando), ensine a letra em `letras_holerite.json` antes de conferir:
  um nome não lido some da conferência.

## 2. O que ela confere (cartão a cartão)

- todos do holerite têm cartão, ninguém repetido, empresa e CNPJ no cabeçalho
- todos os dias do mês; domingos, folgas da escala e feriados nos dias certos
- horários da escala da empresa no dia (inclusive mudanças de jornada por data),
  entrada/saída com até 5 min de variação, almoço exato
- faltas = holerite, nunca em domingo/folga/feriado
- DSR = semanas com falta + feriados dessas semanas (Lei 605/49)
- afastamento, férias, dias antes da admissão
- dias cobertos = dias de salário pagos (mês comercial de 30 dias)
- horas extras de 50% e de 100% somando o mesmo que o holerite

## 3. O que ela NÃO confere — fazer à mão e dizer ao usuário

- **Quem não está no holerite** (demitidos com rescisão à parte): aparece como
  AVISO. Conferir contra a rescisão: admissão, último dia (campo "Data de
  Afastamento" / "Desligamento"), saldo de salário em dias.
- **Aviso prévio trabalhado** (dispensa sem justa causa): a opção "redução de
  2 horas diárias" ou "7 dias corridos" é marcada à mão no aviso e não aparece
  no PDF. Perguntar ao usuário qual foi e aplicar. Pedido de demissão com aviso
  descontado não tem redução.
- **Férias**: o holerite conta 30 dias por mês; o cartão segue o período real
  do aviso de férias. Diferença de 1 dia num mês de 31 é esperada (vem como
  AVISO). Sem o período, perguntar ao usuário.
- **Holerite sem salário no mês** (só acertos): não supor o motivo; perguntar
  como marcar (normalmente AFASTAMENTO no mês todo).
- **Escala da empresa**: a conferência usa o cadastro em `empresas.py`. Se a
  escala cadastrada estiver errada, ela não percebe. Na dúvida, confirmar a
  escala com o usuário.

## 4. Antes de dizer "está 100%"

1. Conferência com **0 erros** no arquivo final.
2. Cada AVISO explicado e resolvido (ex: demitido conferido com a rescisão).
3. Se a conferência acusar erro, corrigir no sistema e conferir de novo;
   nunca entregar com erro sem dizer.
4. Se um erro parecer falso alarme, provar antes (renderizar a página e olhar),
   e corrigir o verificador se for ele o problema.

Ao responder, dizer o número de cartões e de erros, e listar o que foi
conferido à parte. Não afirmar nada que a conferência não cobriu.

## 5. No programa

A aba "Pelo holerite (PDF)" já roda esta conferência sozinha depois de gerar:
a mensagem final diz se os cartões batem, e as divergências aparecem na lista
como "— CONFERÊNCIA —".
