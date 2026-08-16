# Prompt de Atualização do Projeto

Cire o projeto com O objetivo de transformar a aplicação numa plataforma de consulta
inteligente de arquivos CSV utilizando agentes de Inteligência
Artificial.

A aplicação continuará utilizando **React** para toda a interface do
utilizador. A camada de IA deverá ser construída com **LangChain**,
enquanto a coordenação dos agentes será realizada através do **CrewAI**.

A arquitetura deve permanecer modular, escalável e preparada para
receber novos agentes futuramente.

------------------------------------------------------------------------

## Objetivo da atualização

Permitir que qualquer utilizador envie um ficheiro compactado (.ZIP)
contendo:

-   um ou mais ficheiros CSV;
-   um dicionário de dados (Data Dictionary) descrevendo as colunas.

Após o processamento, o sistema deverá disponibilizar automaticamente
uma interface conversacional onde o utilizador poderá consultar os dados
utilizando linguagem natural.

O sistema deverá responder utilizando texto, tabelas, gráficos ou uma
combinação destes elementos.

------------------------------------------------------------------------

# Fluxo da aplicação

Implementar o seguinte fluxo:

Importação do ZIP

↓

Extração automática

↓

Leitura dos CSV

↓

Leitura do Data Dictionary

↓

Indexação dos datasets

↓

Inicialização dos agentes

↓

Liberação da interface de consulta

↓

Perguntas em linguagem natural

↓

Resposta gerada pelos agentes

------------------------------------------------------------------------

# Interface React

Adicionar uma nova funcionalidade mantendo o layout atual.

Criar as seguintes páginas.

## Dashboard

Adicionar cartões com:

-   datasets carregados
-   número total de arquivos
-   quantidade total de registros
-   última atualização

Adicionar botão

"Novo Dataset"

------------------------------------------------------------------------

## Importação

Criar uma interface Drag & Drop.

Aceitar apenas arquivos ZIP.

Mostrar:

-   nome do arquivo
-   tamanho
-   progresso
-   mensagens de processamento

Após terminar:

Mostrar

✓ CSV identificado

✓ Dicionário encontrado

✓ Dados carregados

Disponibilizar botão

"Iniciar Consulta"

------------------------------------------------------------------------

## Consulta Inteligente

Esta será a tela principal.

Layout dividido em duas áreas.

### Painel esquerdo

Mostrar:

Informações do Dataset

-   nome
-   arquivos CSV
-   quantidade de linhas
-   quantidade de colunas

Perguntas sugeridas

Exemplos:

-   Qual fornecedor recebeu maior valor?
-   Produto mais comprado
-   Total gasto por mês
-   Cinco maiores fornecedores
-   Crescimento por categoria

------------------------------------------------------------------------

### Painel direito

Criar uma interface semelhante ao ChatGPT.

Cada pergunta inicia uma conversa.

Cada resposta poderá conter:

-   texto
-   tabela
-   gráfico
-   insights automáticos

Adicionar ações:

-   copiar
-   exportar PDF
-   exportar Excel

------------------------------------------------------------------------

# Arquitetura de IA

Utilizar LangChain para construção das chains.

Utilizar CrewAI para orquestração.

Os agentes devem comunicar entre si através de tarefas especializadas.

Implementar inicialmente os seguintes agentes.

------------------------------------------------------------------------

## 1. Upload Agent

Responsável por:

-   validar ZIP
-   extrair arquivos
-   validar estrutura
-   identificar CSV
-   localizar Data Dictionary

Saída:

Estrutura organizada do dataset.

------------------------------------------------------------------------

## 2. Data Understanding Agent

Responsável por:

-   interpretar o Data Dictionary
-   compreender o significado das colunas
-   construir metadados
-   identificar tipos de dados
-   criar contexto para consultas

------------------------------------------------------------------------

## 3. Data Analysis Agent

Responsável por:

-   carregar os CSV
-   executar análises
-   agregações
-   filtros
-   estatísticas

Este agente deverá utilizar ferramentas de análise tabular (ex.: Pandas)
integradas via LangChain Tools.

------------------------------------------------------------------------

## 4. Query Interpretation Agent

Responsável por:

-   compreender perguntas em linguagem natural
-   identificar intenção
-   identificar métricas
-   identificar filtros
-   determinar quais datasets utilizar

------------------------------------------------------------------------

## 5. Visualization Agent

Responsável por decidir automaticamente a melhor forma de apresentar os
resultados.

Pode gerar:

-   texto
-   tabela
-   gráfico de barras
-   gráfico de linhas
-   gráfico de pizza
-   indicadores (KPIs)

Sempre escolher a visualização mais adequada ao tipo de resposta.

------------------------------------------------------------------------

## 6. Insight Agent

Após cada resposta gerar automaticamente observações relevantes.

Exemplos:

-   maior fornecedor
-   tendência de crescimento
-   comportamento sazonal
-   possíveis anomalias
-   maiores variações

------------------------------------------------------------------------

# CrewAI

Criar uma Crew composta pelos agentes acima.

Fluxo esperado:

Upload Agent

↓

Data Understanding Agent

↓

Query Interpretation Agent

↓

Data Analysis Agent

↓

Visualization Agent

↓

Insight Agent

O Crew deverá decidir automaticamente quais agentes executar conforme a
solicitação do utilizador, permitindo fluxos simplificados quando nem
todos forem necessários.

------------------------------------------------------------------------

# Organização do código

Manter uma estrutura organizada.

Exemplo:

``` text
src/

components/

pages/

layouts/

hooks/

services/

api/

agents/

crew/

langchain/

tools/

contexts/

types/

utils/
```

Cada agente deverá ficar isolado.

Evitar lógica de negócio dentro dos componentes React.

------------------------------------------------------------------------

# Requisitos técnicos

Implementar:

-   React moderno utilizando Hooks
-   TypeScript
-   Componentização
-   Context API para estado global
-   React Query para operações assíncronas
-   Upload com progresso
-   Lazy Loading
-   Error Boundaries
-   Suspense
-   Código fortemente tipado

------------------------------------------------------------------------

# Persistência

Preparar a arquitetura para persistência futura.

Criar abstrações para armazenamento dos datasets, histórico de perguntas
e respostas, sem acoplamento à tecnologia de banco de dados.

------------------------------------------------------------------------

# Experiência do utilizador

A atualização deve preservar a identidade visual existente, adicionando
uma experiência semelhante a assistentes modernos de IA.

Garantir:

-   interface responsiva
-   feedback visual durante o processamento
-   mensagens de erro amigáveis
-   animações leves
-   componentes reutilizáveis
-   acessibilidade
-   tema claro/escuro compatível com o projeto atual

------------------------------------------------------------------------

# Escalabilidade

A solução deve ser extensível para suportar novos tipos de ficheiros
(Excel, JSON, Parquet), novos agentes, novos modelos de linguagem
(OpenAI, Gemini, Claude, Llama, Mistral) e novas ferramentas analíticas,
sem necessidade de alterações significativas na arquitetura existente.

------------------------------------------------------------------------

# Resultado esperado

Atualize o projeto existente implementando esta funcionalidade de forma
incremental, sem remover recursos já existentes. O código deve seguir
boas práticas de engenharia de software, princípios SOLID e Clean
Architecture, mantendo separação clara entre interface React,
orquestração de agentes (CrewAI), cadeias de processamento (LangChain) e
lógica de negócio. O resultado deve ser um MVP funcional, modular e
pronto para evolução contínua.
