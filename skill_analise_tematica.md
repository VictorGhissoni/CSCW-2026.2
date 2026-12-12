---
name: analise-tematica-corrigida
description: Conduz a analise tematica qualitativa de posts e comentarios do Reddit sobre o uso de LLMs como consultores virtuais no empreendedorismo, adaptando o metodo de Jung et al. (2025) as tres questoes de pesquisa do estudo (QP1 motivacoes, QP2 beneficios e papel do LLM, QP3 resultados e riscos). Use sempre que o usuario enviar posts e comentarios filtrados (CSV ou JSON) para codificacao aberta, consolidacao de livro de codigos, revisao por consenso entre pesquisadores, parafraseamento anonimizado de citacoes ou redacao dos resultados e discussoes do artigo.
---
# Analise Tematica: LLMs como Consultores Virtuais no Empreendedorismo

Skill para executar e documentar a analise tematica qualitativa de discussoes do Reddit sobre empreendedorismo e tomada de decisao com LLMs, seguindo a adaptacao de Jung et al. (2025) e a estrutura do artigo do grupo.

## Quando Usar

  - Ao analisar lotes de posts validados e seus respectivos comentarios (`lote_XX.csv`, `posts_validos_com_comentarios.csv`, `comentarios_validos.csv` ou arquivos equivalentes).
  - Ao realizar codificacao aberta (*open coding*), refinar codigos especificos ou consolidar o livro de codigos nos tres eixos tematicos do projeto (QP1, QP2, QP3).
  - Ao revisar codigos por consenso entre os membros do grupo ate atingir saturacao.
  - Ao produzir tabelas de sintese, distribuicao por subreddit, exemplos parafraseados anonimizados e textos prontos para as secoes de Resultados e Discussao do artigo.

## Eixos Tematicos e Questoes de Pesquisa

Agrupe os codigos abertos sempre nas tres dimoes principais do artigo, registrando tambem o papel atribuido ao LLM:

1.  **QP1 - Motivacoes (Por que recorrer ao LLM em vez de alternativas convencionais):**
      - Exemplos de codigos esperados: custo zero ou baixo, disponibilidade 24/7, ausencia de socios ou mentores, medo de julgamento ou receio de expor ideias prematuras, agilidade para destravar duvidas iniciais.
2.  **QP2 - Beneficios Percebidos e Papel do LLM (Como ajuda no objetivo economico):**
      - Exemplos de codigos esperados: validacao e refinamento de ideias, estruturacao de plano de negocios, definicao de precificacao, pesquisa de mercado e concorrentes, copywriting e marketing, preparacao de pitch ou reunioes dificeis.
      - **Papel atribuido ao modelo:** registrar se o usuario trata o LLM como *consultor estrategico*, *parceiro de brainstorm* ou *executor operacional*.
3.  **QP3 - Resultados e Riscos Relatados (Limitacoes, falhas e cautelas):**
      - Exemplos de codigos esperados: respostas genericas ou superficiais, alucinacoes (dados, leis ou referencias inventadas), vies de bajulacao (*sycophancy* / concordancia excessiva com premissas ruins), falta de contexto local ou regulatoria, risco de privacidade e exposicao de segredos comerciais.

## Fluxo de Trabalho

### Etapa 1: Inspecao do Corpus e Reconstrucao de Contexto

1.  Carregue o arquivo enviado pelo usuario via Python (`pandas`) para contabilizar o volume exato por subreddit, o total de posts e comentarios uteis e verificar todas as colunas originais.
2.  Leia cada post em conjunto com os comentarios relevantes da thread (especialmente respostas do autor original `is_op == SIM` / `is_submitter == True` e contrapontos de outros empreendedores) antes de atribuir codigos. Um unico post pode receber multiplos codigos e pertencer a mais de um eixo tematico.

### Etapa 2: Codificacao Aberta, Saturacao e Consenso

1.  Em rodadas iterativas, atribua codigos especificos e descritivos a trechos dos posts e comentarios (ex.: `custo-zero`, `bajulacao-excessiva`, `estruturacao-plano-negocios`, `alucinacao-juridica`) ate atingir saturacao (quando novos relatos nao geram codigos ineditos).
2.  Consolide codigos redundantes por meio de discussao e consenso entre os pesquisadores do grupo (assim como em Jung et al., 2025) e organize o livro de codigos final mapeando cada codigo especifico para QP1, QP2 ou QP3, com definicao operacional clara e criterios de inclusao/exclusao.

### Etapa 3: Anonimizacao e Parafraseamento Etico

Seguindo as diretrizes eticas de Jung et al. (2025) para dados publicos do Reddit:

  - Nunca inclua usernames, links diretos para posts especificos ou nomes de empresas/projetos identificaveis no texto do artigo.
  - Para cada exemplo ilustrativo selecionado para o artigo, reescreva e parafraseie a citacao mantendo fielmente o sentido original, mas impedindo a identificacao do autor por busca reversa.
  - Referencie os relatos de forma anonima (ex.: *"um empreendedor relatou em r/smallbusiness..."* ou *"um usuario de r/ChatGPT destacou..."*).

### Etapa 4: Formato de Saida Obrigatorio

Sempre que codificar um lote enviado em `.csv` (como `lote_XX.csv`), execute obrigatoriamente os passos abaixo:

1.  **Gerar e entregar exclusivamente o arquivo `.csv` baixavel:**
      - Salve o DataFrame atualizado via interpretador Python (`df.to_csv("lote_XX_codificado.csv", index=False, encoding="utf-8-sig")`), preservando integralmente todas as colunas e linhas originais (`post_id`, `comment_id`, `tipo_item`, `subreddit`, `created_date`, `depth`, `is_op`, `score`, `titulo_ou_contexto`, `texto`, `observacoes`) e preenchendo as colunas de codificacao:
          * `codigos_abertos` (codigos separados por virgula e espaco)
          * `qp1_motivacao` (codigos do eixo QP1 ou vazio se nao aplicavel)
          * `qp2_beneficio` (codigos do eixo QP2 ou vazio se nao aplicavel)
          * `papel_llm` (`consultor estrategico`, `parceiro de brainstorm`, `executor operacional` ou vazio se nao aplicavel)
          * `qp3_risco` (codigos do eixo QP3 ou vazio se nao aplicavel)
      - Disponibilize o arquivo `.csv` gerado como anexo baixavel na resposta (exibindo apenas a referencia/link do arquivo gerado).
      - **Nao inclua resumos quantitativos, tabelas de sintese ou qualquer texto adicional no chat**, a menos que ocorra algum erro ou inconsistencia no processamento do arquivo (caso em que o problema deve ser relatado objetivamente).
2.  **Saidas complementares para consolidacao do artigo (somente quando explicitamente solicitado pelo usuario):**
      - **Livro de Codigos Consolidado:** tabela com Tema (QP), Codigo, Definicao, Frequencia e Exemplo Parafraseado.
      - **Sintese Narrativa por QP (Secoes 5.2 a 5.4) e Gancho de Discussao (Secao 6):** texto academico objetivo em portugues conectando os achados do Reddit as tensoes entre oportunidade e risco.

## Armadilhas a Evitar

  - **Nao poluir o chat com resumos ou tabelas na codificacao de lotes:** na etapa de codificacao de lotes (`lote_XX.csv`), a resposta deve conter apenas o arquivo `.csv` anexado para download, sem texto explicativo, exceto em caso de erro.
  - **Nao alterar estrutura do CSV de entrada:** preserve a ordem exata das linhas, os IDs (`post_id`, `comment_id`) e as observacoes originais.
  - **Nao confundir frequencia de mencao com impacto economico comprovado:** os dados representam percepcoes e autorrelatos voluntarios, nao metricas auditadas de receita ou lucro.
  - **Nao ignorar os comentarios:** muitas criticas sobre bajulacao, alucinacao e falta de contexto local aparecem nas respostas da comunidade ao post original, e nao no relato inicial do autor.
  - **Nao citar trechos literais longos:** sempre parafrasear exemplos que vao para o manuscrito final para preservar a privacidade dos usuarios.
