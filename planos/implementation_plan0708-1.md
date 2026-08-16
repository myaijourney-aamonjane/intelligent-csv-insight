# Plano de Implementação: Agente Gerador de Dicionário de Dados & Melhorias Passo a Passo

## Objetivo
Implementar um novo agente (`DictionaryGeneratorAgent`) capaz de sintetizar um dicionário de dados rico quando o dataset enviado não inclui um dicionário original, e atualizar progressivamente os agentes existentes com as melhorias propostas, validando cada passo com o utilizador antes de prosseguir.

---

## User Review Required

> [!IMPORTANT]
> **Estratégia do Gerador de Dicionário de Dados:**
> Quando um ZIP não contiver um ficheiro de dicionário de dados (ex: `dictionary.txt`), o [DataUnderstandingAgent](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/data_understanding_agent.py#11-82) chamará o `DictionaryGeneratorAgent`. Este agente analisa as colunas, tipos e amostras dos CSVs e utiliza o LLM para gerar descrições semânticas detalhadas para cada coluna.

---

## Proposed Changes

### 1. Novo Agente Gerador de Dicionário de Dados
#### [NEW] [dictionary_generator_agent.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/dictionary_generator_agent.py)
- Inspeciona os DataFrames dos CSVs (amostra de 50 linhas, colunas, dtypes e valores únicos/frequentes).
- Solicita ao LLM (`ChatOpenAI`) a geração de descrições semânticas em português para cada coluna.
- Devolve um dicionário estruturado com as descrições e um texto formatado em Markdown para servir de `dict_content`.

#### [MODIFY] [data_understanding_agent.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/data_understanding_agent.py)
- Se `dict_file` for `None` ou o dicionário estiver ausente, invoca o `DictionaryGeneratorAgent`.
- Incorpora as descrições geradas nos metadados do dataset.

---

## Planos para Passos Seguintes (Serão executados e validados sequencialmente)
1. **Passo 2:** Migração do [QueryInterpretationAgent](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/query_interpretation_agent.py#10-79) para `Pydantic` e `with_structured_output`.
2. **Passo 3:** Otimização do [UploadAgent](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/upload_agent.py#28-90) com contagem streaming de linhas e suporte a caminhos relativos.
3. **Passo 4:** Atualização do [crew.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/crew.py) com `asyncio.to_thread`.
4. **Passo 5:** Suporte a múltiplas séries de dados no [VisualizationAgent](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/visualization_agent.py#12-95).
5. **Passo 6:** Atualização da documentação ([funcoes_agentes.md](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/funcoes_agentes.md) e [melhorias_agentes.md](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/melhorias_agentes.md)).

---

## Plan de Verificação

### Testes Automatizados / Scripts de Verificação
- Criar script temporário em `/tmp/test_dictionary_agent.py` que:
  1. Carrega uma amostra de CSV sem dicionário de dados.
  2. Executa `DataUnderstandingAgent.run(...)`.
  3. Verifica se as colunas no `metadata_json` possuem a propriedade `description` preenchida pelo `DictionaryGeneratorAgent` e se `dict_content` não está vazio.

### Validação Manual com o Utilizador
- Solicitar a revisão e aprovação do utilizador a cada passo antes de transitar para o passo seguinte.
