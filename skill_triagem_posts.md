---
name: triagem-posts-llm-negocios
description: "Triagem e classificacao de posts de redes sociais (como Reddit) sobre o uso de LLMs (ChatGPT, Claude, Gemini) como conselheiros de negocios ou mentores empreendedores. Use esta skill sempre que o usuario enviar lotes de posts candidatos (CSV ou texto) para classificar entre valido, ruido ou revisar, ou pedir para preparar, fatiar ou consolidar arquivos de triagem para esse estudo."
---
# Triagem de Posts: LLMs como Conselheiros de Negocios

Classifica posts candidatos de empreendedores e gestores entre `valido`, `ruido` ou `revisar`, gerando justificativas padronizadas e devolvendo obrigatoriamente um arquivo `.csv` baixavel compativel com o pipeline de consolidacao.

## Quando Usar

- O usuario anexa ou cola um lote de posts (CSV ou texto com `id`, `subreddit`, `title`, `selftext`) pedindo triagem ou classificacao.
- O usuario solicita preparar lotes pendentes ou consolidar resultados de triagem com rastreamento de origem.

## Rubrica de Classificacao

Analise o titulo e o corpo de cada post e atribua estritamente um dos tres status abaixo:

- **`valido`**: O autor (empreendedor, fundador, autonomo ou gestor) relata uma experiencia real, duvida ou processo em que usou ou pretende usar um LLM como interlocutor estrategico para pensar o proprio negocio. Inclui geracao ou validacao de ideias, plano de negocios, precificacao, estrategia de marketing e vendas, posicionamento, analise de concorrentes, tomada de decisao ou simulacao de papeis (mentor, co-founder, sounding board).
- **`ruido`**:
  - Autopromocao, lancamento, divulgacao velada ("ask me via PM") ou pedido de feedback/beta testers de produto, ferramenta ou wrapper de IA criado pelo proprio autor.
  - Uso puramente operacional ou tecnico sem aconselhamento de negocios (escrever codigo, automatizar planilhas, chatbots de suporte ao cliente, gerar imagens ou videos).
  - Recrutamento de socios ou funcionarios humanos, divulgacao de curriculo ou discussoes abstratas e noticias sobre IA sem aplicacao pratica ao negocio do autor.
  - Mencao acidental (URL de imagem/API como `labs.openai.com`, assinatura ou termo homonimo).
- **`revisar`**: Casos limitrofes em que o post mistura relato de uso como conselheiro com mencao a um produto proprio, ou quando o texto e curto ou ambiguo demais para distinguir aconselhamento estrategico de execucao operacional.

## Formato de Saida

1. **Gere e entregue obrigatoriamente um arquivo `.csv` baixavel** (por exemplo, `triagem_gemini_XX.csv`, correspondendo ao numero do lote recebido) usando o interpretador Python (`df.to_csv("triagem_gemini_XX.csv", index=False, encoding="utf-8-sig")`). Nunca devolva o resultado apenas como bloco de texto ou arquivo `.txt`.
2. O arquivo `.csv` deve conter exatamente as colunas `id,status,comentario`, preservando a ordem e os valores exatos da coluna `id` original:

```csv
id,status,comentario
abc123,valido,[IA como conselheiro de pricing] Usou ChatGPT para estruturar faixas de preco do servico
def456,ruido,[Autopromocao de SaaS] Autor divulga ferramenta propria de validacao e pede contato via PM
ghi789,revisar,[Caso limitrofe] Menciona uso do Claude para estrategia mas inclui link de produto proprio
```

3. Use tags curtas entre colchetes no inicio de `comentario` para facilitar a auditoria posterior (ex: `[IA como conselheiro de negocios]`, `[Validacao de ideia com LLM]`, `[Autopromocao de SaaS]`, `[Uso tecnico/operacional]`, `[Recrutamento humano]`, `[URL/Mencao acidental]`, `[Caso limitrofe]`).
4. Na mensagem que acompanha o arquivo `.csv`, apresente apenas um breve resumo numerico com a contagem de `valido`, `ruido` e `revisar` processados naquela rodada.

## Cuidados e Restricoes

- Nunca altere, trunque ou reordene os valores da coluna `id`.
- Nunca invente posts ou pule linhas do lote enviado; cada `id` de entrada deve ter exatamente uma linha correspondente na saida.
- Se o texto contiver virgulas ou quebras de linha no comentario, deixe o `pandas` escapar automaticamente os campos ao exportar para `.csv` em `utf-8-sig`.
