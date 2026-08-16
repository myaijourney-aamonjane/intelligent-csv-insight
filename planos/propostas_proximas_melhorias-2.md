# Propostas de Próximas Melhorias (2.ª Série) — CSV Insight AI

> **Documento de Planeamento Estratégico de Recursos e Funcionalidades**  
> **Localização:** `planos/propostas_proximas_melhorias-2.md`  
> **Data:** Agosto 2026

---

## 1. 🧠 Perguntas Sugeridas Contextuais em Cada Resposta (Follow-Up Inteligente)
- **Desafio Atual:** Cada consulta termina apenas com a resposta e os insights, sem orientação do que o utilizador pode perguntar a seguir.
- **Melhoria Proposta:**
  - O `InsightAgent` já gera até 5 perguntas de seguimento novas por resposta (`_llm_synthesis`).
  - **Refinar:** basear as perguntas também nas colunas do dataset e nos dados reais (valores mais frequentes), não só na síntese da resposta.
  - **UX:** permitir clicar numa pergunta sugerida para a enviar imediatamente, sem reescrever.
  - **Deduplicação:** evitar repetir perguntas já feitas na mesma sessão.

---

## 2. 💾 Cache Persistente de Consultas (SQLite em vez de Memória)
- **Desafio Atual:** O `QUERY_CACHE` é in-memory (dicionário), perdendo-se todo o histórico de respostas em cada reinício do servidor.
- **Melhoria Proposta:**
  - Persistir o cache (chave SHA-256 de `dataset_id + pergunta`) numa tabela SQLite com `content`, `response_type`, `chart_data`, `insights` e `created_at`.
  - Servir respostas da cache entre reinícios e reduzir chamadas LLM (e custos).
  - Manter eviction por idade/TTL além do limite atual de 200 itens.

---

## 3. 📈 Gráficos Avançados: Multi-Série, Scatter e Tendências (MoM/YoY)
- **Desafio Atual:** Os gráficos automáticos suportam barra, linha e pie com uma única série (`yKey`), e não calculam variações percentuais.
- **Melhoria Proposta:**
  - Suportar **múltiplas séries** (`yKeys`) nos gráficos de barra/linha (frontend + PDF).
  - Adicionar **scatter/área** com heurísticas de dados (correlação entre duas numéricas).
  - No `DataAnalysisAgent`, calcular automaticamente variações **Month-over-Month / Year-over-Year** para séries temporais e exibir badges `+12.4%` / `-5.2%`.

---

## 4. 🧪 Suíte de Testes de Aceitação Repetível e Integração Contínua
- **Desafio Atual:** O teste de aceitação (`tests/acceptance_queries.py`) existe e corre localmente, mas não está integrado em CI nem coberto por testes unitários do pipeline.
- **Melhoria Proposta:**
  - Adicionar testes unitários para `_fallback_intent`, `build_insight_chart` (bar/line/pie) e `_execute_fallback`.
  - Criar um script/Workflow de CI que execute `pytest` + o teste de aceitação e publique `relatorio_testes_aceitacao.md`.
  - Tornar o relatório gerado por cada run versionado e comparável entre execuções.

---

## 5. 👍 Feedback do Utilizador nas Respostas (Thumbs Up/Down)
- **Desafio Atual:** Não há forma de o utilizador sinalizar se uma resposta foi útil ou correta.
- **Melhoria Proposta:**
  - Botões **👍/👎** em cada resposta do assistente.
  - Guardar o feedback (`message_id`, valor, comentário opcional) na BD.
  - Usar o feedback para priorizar melhorias nos agentes e para futuras iterações (fine-tuning/avaliação).

---

## 6. 🗄️ Migrações de Base de Dados (Alembic)
- **Desafio Atual:** Novas colunas (ex.: `messages.insights`) são adicionadas com migrações ad-hoc (`ALTER TABLE ... ADD COLUMN`) em `create_tables`.
- **Melhoria Proposta:**
  - Adotar **Alembic** para gerir o esquema de forma versionada e segura.
  - Eliminar a lógica de `_ensure_column` do arranque e automatizar `upgrade head` no arranque/CI.

---

## 7. 🔁 Streaming Incremental das Respostas
- **Desafio Atual:** O chat espera a conclusão de todos os agentes antes de mostrar a resposta (SSE apenas com o resultado final).
- **Melhoria Proposta:**
  - Emitir eventos intermédios por agente: `interpretando...`, `analisando...`, `gerando gráfico...`.
  - Mostrar progresso no frontend (spinners por etapa) e melhorar a perceção de latência.

---

## 8. 🌐 Internacionalização e Acessibilidade
- **Desafio Atual:** Toda a UI está em português, com textos embutidos nos componentes.
- **Melhoria Proposta:**
  - Introduzir **i18n** (ex.: react-i18next) com dicionários `pt`/`en`.
  - Reforçar acessibilidade: `aria-labels`, contraste de cores e navegação por teclado nos gráficos e tabelas.

---

## 9. 🔐 Segurança e Robustez do Fallback LLM
- **Desafio Atual:** Quando a conta OpenRouter fica sem créditos (HTTP 402), o pipeline degrada para o fallback determinístico — funcional, mas limitado.
- **Melhoria Proposta:**
  - Expandir o `_fallback_intent` para cobrir mais padrões de linguagem natural (filtros, comparações, anomalias).
  - Melhorar `_build_text_summary` com mais métricas e interpretações automáticas.
  - Registo explícito no `system_logs` quando o fallback é usado, para diagnóstico.

---

## 10. 📤 Exportação Avançada (Excel com Insights + PDF com Perguntas Sugeridas)
- **Desafio Atual:** O export Excel é apenas a tabela formatada; o PDF inclui gráficos e insights mas não as perguntas sugeridas de forma destacada.
- **Melhoria Proposta:**
  - **Excel:** adicionar folhas com resumo executivo, insights e perguntas sugeridas, além dos dados.
  - **PDF:** destacar as perguntas sugeridas numa secção final "Continue a análise" com layout mais apelativo.