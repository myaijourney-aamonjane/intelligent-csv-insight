# Proposta de Melhorias na Arquitetura dos Agentes — CSV Insight AI

> **Documento de Análise Técnica e Plano de Evolução**  
> **Ficheiro Relacionado:** [`funcoes_agentes.md`](./funcoes_agentes.md)  
> **Data:** Agosto 2026  

---

## 1. Introdução e Diagnóstico Geral

A implementação atual da pipeline de agentes do **CSV Insight AI** estabelece uma base sólida e modular baseada em responsabilidades bem definidas (Upload, Compreensão, Interpretação, Análise, Visualização e Insights).

No entanto, a análise do código fonte revela **oportunidades críticas de melhoria** em termos de:
- **Robustez e Tratamento de Erros:** Supressão excessiva de excepções (`except Exception: pass`) que encobre falhas de parsing ou leitura.
- **Precisão e Escalabilidade da Análise de Dados:** Concatenação cega de múltiplos CSVs (`pd.concat`) assumindo schemas idênticos, sem suporte a relações/chaves estrangeiras (joins).
- **Tipagem e Contratos:** Parsing manual de JSON via expressões regulares no LLM em vez de *Structured Outputs* nativos (Pydantic).
- **Performance:** Contagem de linhas ineficiente no upload e limite estático de amostragem.
- **Rastreabilidade e Observabilidade:** Ausência de logging estruturado e suporte a tracing (ex: LangSmith / OpenTelemetry).

---

## 2. Análise Detalhada e Propostas por Agente

---

### 2.1 `UploadAgent` (`backend/app/agents/upload_agent.py`)

#### Problemas Identificados
1. **Contagem de Linhas Incompleta/Errada:** O método `pd.read_csv(csv_path, nrows=10000)` lê no máximo 10 000 linhas por ficheiro. Se o dataset tiver 500 000 linhas, a métrica `row_count` registada na BD estará errada.
2. **Colisão de Nomes de Ficheiros:** Ao achatar subdirectórios (`csv_basenames = [Path(c).name for c in csv_files]`), dois ficheiros com o mesmo nome em subpastas diferentes sobredoscrevem-se.
3. **Identificação Simplista do Dicionário de Dados:** Procura palavras-chave apenas no nome do ficheiro. Ficheiros como `README.txt` ou `metadata.json` sem a palavra "dict" podem ser associados erradamente como fallback.

#### Propostas de Melhoria

```python
# 1. Contagem Rápida e Exacta de Linhas (Streaming sem carregar o DataFrame em memória)
def _count_csv_rows(file_path: Path) -> int:
    with open(file_path, "rb") as f:
        return sum(1 for _ in f) - 1  # Desconta cabeçalho

# 2. Preservar Caminhos Relativos
# Guardar o caminho relativo dentro do ZIP para evitar colisões
"csv_files": [str(Path(m)) for m in csv_files]

# 3. Detecção Inteligente do Data Dictionary via LLM/Heurística de Conteúdo
# Em vez de olhar só para o nome, inspecionar os primeiros 500 bytes do ficheiro
```

---

### 2.2 `DataUnderstandingAgent` (`backend/app/agents/data_understanding_agent.py`)

#### Problemas Identificados
1. **Regex Frágil para o Dicionário de Dados:** O padrão `(?i){col}[\s:–-]+(.{10,100})` falha se as descrições forem multilinha, estiverem numa tabela markdown ou usarem formatações complexas.
2. **Falta de Inferência Semântica de Tipos:** O agente limita-se ao `dtype` do Pandas (`object`, `int64`). Não distingue, por exemplo, um código postal, e-mail, chave primária/ID, coordenadas geográficas ou datas em formato texto.

#### Propostas de Melhoria

- **Uso do LLM para Parse do Dicionário de Dados:** Passar a amostra das colunas + o texto do dicionário de dados ao LLM para extrair um mapeamento estrito em JSON (`{coluna: descricao_completa}`).
- **Inferência Semântica de Tipos (Semantic Type Detection):** Classificar colunas em categorias como: `categorical`, `numerical_continuous`, `datetime`, `identifier`, `text_unstructured`, `geo`.

---

### 2.3 `QueryInterpretationAgent` (`backend/app/agents/query_interpretation_agent.py`)

#### Problemas Identificados
1. **Parsing Manual de JSON:** Utiliza `json.loads()` combinado com remoção manual de blocos ` ```json `. Quando o LLM falha a formatação, o agente cai no fallback silencioso (`intent = "general"`).
2. **Contexto Limitado das Colunas:** Passa apenas nome, dtype e descrição. Se o utilizador perguntar por "vendas em Lisboa", o agente não sabe se "Lisboa" é um valor presente na coluna `Cidade`.

#### Propostas de Melhoria

- **Utilização de Pydantic e `with_structured_output`:**
```python
from pydantic import BaseModel, Field

class AnalysisIntent(BaseModel):
    intent: str = Field(description="aggregation, filter, comparison, trend, top_n, anomaly, etc.")
    metrics: list[str] = Field(default_factory=list)
    filters: dict[str, str] = Field(default_factory=dict)
    groupby: list[str] = Field(default_factory=list)
    top_n: int | None = None
    columns_needed: list[str] = Field(default_factory=list)
    time_column: str | None = None

# Na chamada ao LLM:
structured_llm = self.llm.with_structured_output(AnalysisIntent)
intent = structured_llm.invoke([SystemMessage(...), HumanMessage(...)])
```

- **Passagem de Valores Distintos no Prompt:** Incluir os valores únicos mais frequentes para colunas categóricas nos metadados para permitir ao LLM mapear filtros com precisão.

---

### 2.4 `DataAnalysisAgent` (`backend/app/agents/data_analysis_agent.py`)

#### Problemas Identificados
1. **Concatenação Indevida (`pd.concat`):** Se o ZIP contiver ficheiros relacionais (ex: `clientes.csv` e `vendas.csv`), concatená-los gera dados corrompidos.
2. **Filtros por Texto Lentos e Rígidos:** `df[col].astype(str).str.contains(...)` pode ser lento e falhar em comparações numéricas (`> 100`, `<= 50`).
3. **Falta de Flexibilidade de Análise:** Operações mais complexas (correlações, percentis, taxas de crescimento, janelas temporais) não são suportadas pela lógica rígida do `_execute`.

#### Propostas de Melhoria

- **Agente de Execução de Código Python (Python Code Interpreter Agent):**  
  Em vez de ramificações rígidas com `if/elif`, o agente pode gerar código Python/Pandas seguro para responder à consulta e executá-lo num ambiente isolado.
- **Suporte a Relacionamentos (Joins):** Permitir a definição de chaves de junção entre múltiplos CSVs.

---

### 2.5 `VisualizationAgent` (`backend/app/agents/visualization_agent.py`)

#### Problemas Identificados
1. **Gráficos Monosérie:** O construtor `_build_chart` apenas suporta uma chave X (`xKey`) e uma chave Y (`yKey`). Não permite gráficos de barras agrupadas/empilhadas ou múltiplas linhas de tendência.
2. **Regras Estáticas Rígidas:** A seleção baseada em número de linhas (`len(data) <= 20`) é arbitrária e pode escolher um gráfico inadequado para certos tipos de dados.

#### Propostas de Melhoria

- **Suporte a Múltiplas Séries (`yKeys: list[str]`):** Permitir a visualização de comparações entre múltiplas métricas no mesmo gráfico.
- **Formatação de Valores (Formatters):** Adicionar metadados de formatação aos eixos (ex: prefixo de moeda `$`, sufixo `%`, formatação de datas `YYYY-MM`).

---

### 2.6 `InsightAgent` (`backend/app/agents/insight_agent.py`)

#### Problemas Identificados
1. **Amostra Reduzida:** O LLM só recebe as primeiras 10 linhas da análise. Anomalias no final do conjunto ou estatísticas globais passam despercebidas.

#### Propostas de Melhoria

- **Passagem de Sumários Estatísticos:** Incluir médias, desvios padrão, valores mínimos/máximos e distribuição quantílica além da amostra de dados.
- **Insights Direcionados por Negócio:** Orientar o prompt para destacar anomalias, variações percentuais significativas e recomendações práticas.

---

### 2.7 Orquestrador (`crew.py`)

#### Problemas Identificados
1. **Instanciação Repetida:** Cria novas instâncias dos agentes a cada query em vez de reutilizar recursos.
2. **`asyncio.run_in_executor` Legado:** Em Python 3.10+, recomenda-se o uso de `asyncio.to_thread()`.
3. **Re-execução do Pipeline Completo:** Não possui mecanismos de cache para perguntas idênticas ou semelhantes no mesmo dataset.

#### Propostas de Melhoria

```python
# Utilizar asyncio.to_thread para código mais limpo
intent = await asyncio.to_thread(interpretation_agent.run, question, metadata)

# Adicionar Cache de Consultas (In-Memory / Redis)
```

---

## 3. Matriz de Priorização de Melhorias

| # | Melhoria | Agente(s) | Impacto | Complexidade | Prioridade |
|---|----------|-----------|---------|--------------|------------|
| 1 | Adicionar `Pydantic` com `with_structured_output` | QueryInterpretation | **Alto** (Elimina erros de JSON) | Baixa | 🔴 Alta |
| 2 | Substituir `run_in_executor` por `asyncio.to_thread` | Crew / Orquestrador | **Médio** (Código mais limpo) | Baixa | 🔴 Alta |
| 3 | Corrigir contagem de linhas no upload (streaming) | UploadAgent | **Alto** (Precisão das métricas) | Baixa | 🔴 Alta |
| 4 | Suporte a múltiplos `yKeys` em gráficos | VisualizationAgent | **Alto** (Melhor UX visual) | Média | 🟡 Média |
| 5 | Agente de Análise com Geração de Código Pandas | DataAnalysisAgent | **Muito Alto** (Flexibilidade de queries) | Alta | 🟡 Média |
| 6 | Parse do Data Dictionary assistido por LLM | DataUnderstanding | **Médio** (Melhor contexto) | Média | 🟢 Baixa |
| 7 | Cache de respostas e análises | Crew / Orquestrador | **Médio** (Performance/Custo API) | Média | 🟢 Baixa |

---

## 4. Plano de Ação Recomendado (Fases)

### Fase 1: Estabilização & Precisão (Curto Prazo)
- Implementar `Pydantic` no `QueryInterpretationAgent`.
- Corrigir a contagem de linhas e preservação de caminhos no `UploadAgent`.
- Atualizar a execução assíncrona em `crew.py`.

### Fase 2: Capacidade Analítica & Visual (Médio Prazo)
- Evoluir o `VisualizationAgent` para suportar múltiplas séries e formatação de eixos.
- Enriquecer os dados enviados ao `InsightAgent` com métricas descritivas completas.

### Fase 3: Autonomia & Desempenho (Longo Prazo)
- Introduzir execução dinâmica de código Pandas para análises complexas.
- Implementar camada de cache de consultas frequentes.
