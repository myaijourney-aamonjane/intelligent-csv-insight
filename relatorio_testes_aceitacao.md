# Relatório de Testes de Aceitação — Consultas Inteligentes

**Data de execução:** 15/08/2026 22:11

## 1. Índice de Aceitação

- **Índice exigido:** 80%
- **Índice obtido:** 100% (5/5 casos aprovados)

- **Veredicto:** ✅ ACEITE

## 2. Ambiente

- Dataset de teste: `aceitacao_vendas` (48 linhas, 5 colunas: data, regiao, categoria, unidades, vendas)
- Modelo LLM configurado: `google/gemini-2.5-flash`
- Pipeline: QueryInterpretation → DataAnalysis → Visualization → Insight (`run_query_crew`)

## 3. Critérios de Aceitação por Tipo de Saída

| Tipo esperado | Critério de aceitação |
|---|---|
| `text` | `response_type` é `text`/`kpi` OU conteúdo não vazio com observação de texto (sem tabela) |
| `table` | `response_type` é `table`, ou `table_data` preenchido, ou bloco de tabela nos insights |
| `bar_chart` | gráfico `bar_chart` na resposta principal OU em qualquer insight |
| `line_chart` | gráfico `line_chart` na resposta principal OU em qualquer insight |
| `pie_chart` | gráfico `pie_chart` na resposta principal OU em qualquer insight |

## 4. Resultados por Caso de Teste

| # | Caso | Consulta | Tipo esperado | Tipo obtido | Resultado | Detalhes / Erro |
|---|------|----------|---------------|-------------|-----------|------------------|
| 1 | Resposta em texto | `Escreve um texto com as principais conclusões sobre as vendas do dataset, sem tabelas nem gráficos.` | `text` | `text` | ✅ PASS | response_type='text', len(content)=318 |
| 2 | Tabela de dados | `Mostra todas as linhas do dataset de vendas.` | `table` | `table` | ✅ PASS | response_type='table', table_data=True |
| 3 | Gráfico de barras | `Mostra o total de vendas por região.` | `bar_chart` | `bar_chart` | ✅ PASS | response_type='bar_chart', main_chart=bar_chart, insight_charts=['bar_chart'] |
| 4 | Gráfico de linhas (tendência) | `Como evoluíram as vendas ao longo do tempo?` | `line_chart` | `line_chart` | ✅ PASS | response_type='line_chart', main_chart=line_chart, insight_charts=['bar_chart'] |
| 5 | Gráfico circular (pie) | `Qual a partilha percentual de vendas por categoria?` | `pie_chart` | `pie_chart` | ✅ PASS | response_type='pie_chart', main_chart=pie_chart, insight_charts=['bar_chart'] |

**Total:** 5/5 casos aprovados.
