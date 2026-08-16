# Implementation Plan — Suporte a Multi-Tabelas e Joins Dinâmicos

Implementar deteção automática de chaves primárias/estrangeiras e joins dinâmicos entre múltiplos CSVs, conforme descrito na Proposta #1 de [propostas_proximas_melhorias.md](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/planos/propostas_proximas_melhorias.md).

## Proposed Changes

### Backend — Novo Serviço

#### [NEW] [multi_table_service.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/services/multi_table_service.py)
- `detect_relations(csv_files, base_dir) -> list[Relation]`: analisa todos os DataFrames carregados e deteta pares de colunas com o mesmo nome (ou sufixos `_id`) entre tabelas diferentes. Devolve lista de `{"left_table", "left_key", "right_table", "right_key", "confidence"}`.
- `smart_join(dfs_map, relations) -> pd.DataFrame`: executa a sequência de merges (left join) com base nas relações detetadas para produzir um DataFrame consolidado.

---

### Backend — Agentes

#### [MODIFY] [data_understanding_agent.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/data_understanding_agent.py)
- Chama `detect_relations()` se existirem múltiplos CSVs.
- Adiciona `"relations"` ao `metadata_json` devolvido (lista de pares de join detetados).

#### [MODIFY] [data_analysis_agent.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/data_analysis_agent.py)
- Antes de fazer `pd.concat`, invoca `smart_join()` se houver relações no `metadata`.
- No [_generate_and_execute()](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/agents/data_analysis_agent.py#89-143), passa informação sobre o mapa relacional ao LLM (descrição dos joins disponíveis) para que o código gerado explore os dados relacionados.

---

### Backend — Endpoint

#### [MODIFY] [datasets.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/routers/datasets.py)
- `GET /api/datasets/{id}/relations` → lê `metadata_json` e devolve o campo `"relations"` com os pares de tabelas e chaves detetadas.

---

### Frontend

#### [MODIFY] [DatasetView.tsx](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/pages/DatasetView.tsx)
- Novo painel colapsável **"Relações entre Tabelas"** que lista visualmente as ligações detetadas (`vendas.csv.cliente_id → clientes.csv.id`).
- Badge a indicar o nível de confiança da deteção (`Alta / Média / Baixa`).

---

## Verification Plan

### Automated Tests
- Testar `detect_relations()` com múltiplos CSVs sintéticos relacionais.
- Confirmar que `smart_join()` produz um DataFrame unificado correto.

### Manual Verification
- Upload de um ZIP com `vendas.csv` + `clientes.csv` e verificar que as relações são detetadas e exibidas no [DatasetView](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/pages/DatasetView.tsx#7-171).
- Fazer uma pergunta de linguagem natural que exige join ("Quais clientes compraram mais de X?") e verificar que a resposta cruza os dados corretamente.
- Executar `npm run build` sem erros.
