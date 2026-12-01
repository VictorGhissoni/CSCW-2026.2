DEFAULT_LLM_PATTERN = "|".join([
    # Modelos e plataformas específicas (case-insensitive)
    r"chat\s?gpt",
    r"\bgpt",
    r"openai",
    r"claude",
    r"gemini",
    r"\bllm",
])
DEFAULT_STRICT_AI = True  # equivale a (?-i:\bAI\b)

DEFAULT_BIZ_PATTERN = "|".join([
    # 1. Estruturação, planejamento e lançamento
    r"business plan",
    r"startup",
    r"start-up",
    r"go-to-market",

    # 2. Identidade empreendedora e operação própria (EN / PT)
    r"entrepreneur",
    r"my business",
    r"side hustle",
    r"empreend",
    r"negócio",

    # 3. Análise de mercado e concorrência
    r"market research",
    r"competitor",
])

DEFAULT_CONSELHO_PATTERN = "|".join([
    # 1. Interação dialógica ou uso direto próximo a uma IA (janela de até 40 caracteres)
    r"\b(?:ask(?:ed|ing)?|prompt(?:ed|ing)?|use[ds]?|using|consult(?:ed|ing)?|talk(?:ed|ing)?\s+to|chat(?:ted|ting)?\s+with).{0,40}\b(?:chat\s?gpt|gpt|claude|gemini|llm|ai)\b",

    # 2. Papéis de aconselhamento e mentoria atribuídos ao interlocutor
    r"\b(?:advice|advisor|adviser|mentor|co-?founder|consultant)\b",

    # 3. Dinâmicas cognitivas, validação e simulação de papéis
    r"\b(?:sounding board|second opinion|brainstorm(?:ing)?|feedback|validat(?:e|ing|ion)|roleplay|persona)\b",
])

DEFAULT_NEG_PATTERN = "|".join([
    # 1. Autopromoção, produtos e wrappers de IA
    r"\bour ai\b",
    r"\b(?:ai|chat\s?gpt|gpt|claude|gemini|llm)[\s-]+(?:saas|enabled?|based|powered|tools?|apps?|platforms?|startups?|compan(?:y|ies)|softwares?|systems?|experts?|products?|newsletters?|driven|solutions?|chatbots?|coach(?:ing|es)?|companions?)\b",
    r"\bmicro[\s-]?saas\b",
    r"\bTTS[\s-]+ai\b",
    r"\bsell(?:ing)?[\s-]+ai[\s-]+generated\b",
    r"\b(?:ask|dm|pm|message)\s+me\s+(?:for\s+(?:the\s+)?link|via\s+(?:pm|dm)|if\s+(?:you(?:'re| are)\s+)?interested)\b",
    r"\b(?:i|we)(?:'ve| have)?\s+(?:created|built|developed|launched|made)\s+(?:[\w-]+\s+)?(?:ai|tool|app|platform|saas|product|software|bot|chatbot|site|website|service)\b",

    # 2. Recrutamento, busca de sócios humanos e currículo
    r"\b(?:seeking|looking for|need(?:ing)?|hiring|searching for|recruiting|in search of)\b.{0,50}\b(?:co-?founder|developer|dev|programmer|engineer|cto|partner|advisor|adviser|mentor|consultant)\b",
    r"\b(?:dev|developer|engineer|co-?founder)\s+with\s+(?:ai|no-?code)\b",
    r"\bi\s+(?:was|am|'m)\s+(?:an?\s+)?(?:advisor|adviser|consultant|mentor)\b",

    # 3. Engenharia, programação e infraestrutura técnica
    r"\bcoding\b",
    r"\bai(?:\s*/\s*|\s+and\s+)ml\b",
    r"\b(?:iot|blockchain|web3|nft|metaverse|smart\s+cit(?:y|ies)|predictive\s+analytics|supply\s+chain\s+tracking|machine\s+learning|deep\s+learning|computer\s+vision|big\s+data)\b",

    # 4. Pitches de validação de ideia, enquetes e prompts colados
    r"\b(?:do you guys|would you be willing|would you mind taking a look|would you be interested in|curious to hear your thoughts)\b",
    r"\b(?:came up with the idea of|idea of creating)\b",
    r"\b(?:write a reddit post|new chat\s+model)\b",
    r"\bwould you buy\b",
])

DEFAULT_MIN_CHARS = 300