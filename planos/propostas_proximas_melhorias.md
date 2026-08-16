# Propostas de Próximas Melhorias — CSV Insight AI

> **Documento de Planeamento Estratégico de Recursos e Funcionalidades**  
> **Localização:** `planos/propostas_proximas_melhorias.md`  
> **Data:** Agosto 2026

---

## 1. 🔗 Suporte Avançado a Multi-Tabelas e Relacionamentos (`Joins` Dinâmicos)
- **Desafio Atual:** Quando o ZIP contém múltiplos CSVs relacionais (ex: `vendas.csv`, `clientes.csv` e `produtos.csv`), a plataforma concatena os ficheiros (`pd.concat`).
- **Melhoria Proposta:** 
  - Implementar deteção automática de chaves primárias e estrangeiras (ex: `cliente_id`, `produto_id`) no `DataUnderstandingAgent`.
  - Permitir que o `DataAnalysisAgent` faça `merge`/`join` automático entre tabelas antes de responder à pergunta.

---

## 2. 📄 Exportação de Relatórios Executivos (PDF / Excel Formatado)
- **Desafio Atual:** O utilizador só pode descarregar o dataset bruto em CSV ou Excel sem formatação gráfica ou relatórios sintetizados.
- **Melhoria Proposta:** 
  - Adicionar um botão no Chat/Dashboard para **"Exportar Relatório em PDF"**.
  - Gerar um documento PDF executivo formatado contendo:
    - Título e resumo executivo da análise.
    - Gráfico em alta resolução renderizado pela análise.
    - Tabela de dados resultantes limpa.
    - Observações e insights de negócio gerados pelo `InsightAgent`.

---

## 3. 📊 Painel de Métricas e Observabilidade dos Agentes (Latência, Tokens e Custos)
- **Desafio Atual:** A atribuição de modelos LLM por agente está funcional, mas não há visibilidade do tempo de resposta ou tokens consumidos por agente por cada consulta.
- **Melhoria Proposta:**
  - Criar um separador de **"Métricas & Observabilidade"** no painel de Definições.
  - Exibir gráficos de latência individual por agente (`QueryInterpretation`, `DataAnalysis`, `Visualization`, `Insight`).
  - Indicar se a resposta foi servida pela cache (`QUERY_CACHE`) ou processada via chamada de LLM.

---

## 4. 📅 Comparação Temporal Automática (MoM / YoY)
- **Desafio Atual:** Consultas de séries temporais mostram a evolução mês a mês sem cálculo automático de taxas de crescimento.
- **Melhoria Proposta:**
  - Enriquecer o `DataAnalysisAgent` para calcular automaticamente variações percentuais em relação ao período anterior (Month-over-Month / Year-over-Year).
  - Incluir indicadores visuais (badges de tendência `+12.4%` / `-5.2%`) no gráfico e na resposta.

---

## 5. 👥 Autenticação de Utilizadores e Workspaces por Projeto
- **Desafio Atual:** O ambiente é monoutilizador com persistência em SQLite local.
- **Melhoria Proposta:**
  - Implementar gestão de utilizadores e autenticação JWT.
  - Permitir a criação de projetos/workspaces com isolamento de datasets e permissões de acesso.
