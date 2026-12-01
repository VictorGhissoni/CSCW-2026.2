import glob
import os
import pandas as pd

BASE_CSV = "candidatos.csv"
SAIDA_MESTRE = "triagem_consolidada.csv"

df_base = pd.read_csv(BASE_CSV, dtype=str).fillna("")
for col in ["status", "comentario", "historico_triagem"]:
    if col not in df_base.columns:
        df_base[col] = ""

# Estrutura em memória por ID: guarda listas de votos e notas por origem
registros = {}
for _, row in df_base.iterrows():
    pid = row["id"].strip()
    registros[pid] = {
        "dados": row.to_dict(),
        "votos": [],       # lista de tuplas (origem, status)
        "notas": [],       # lista de tuplas (origem, comentario)
    }

arquivos_triagem = sorted(
    f for f in glob.glob("*.csv")
    if f not in {BASE_CSV, SAIDA_MESTRE, "candidatos_limpos.csv"}
)

for arq in arquivos_triagem:
    origem = os.path.splitext(os.path.basename(arq))[0]  # ex: "triagem_joao"
    df_t = pd.read_csv(arq, dtype=str).fillna("")
    if "id" not in df_t.columns:
        continue

    for _, row in df_t.iterrows():
        pid = row["id"].strip()
        if pid not in registros:
            continue

        st = row.get("status", "").strip().lower()
        nota = row.get("comentario", "").strip()

        if st:
            registros[pid]["votos"].append((origem, st))
        if nota:
            registros[pid]["notas"].append((origem, nota))

# Consolidação final por post
linhas_finais = []
qtd_conflitos = 0
qtd_notas_mescladas = 0

for pid, info in registros.items():
    row = info["dados"]
    votos = info["votos"]
    notas = info["notas"]

    # 1. Resolve status
    status_unicos = list(dict.fromkeys(st for _, st in votos))
    if len(status_unicos) == 0:
        status_final = ""
    elif len(status_unicos) == 1:
        status_final = status_unicos[0]
    else:
        # Houve divergência entre versões/codificadores
        status_final = "revisar"
        qtd_conflitos += 1

    # 2. Resolve comentários sem perder nenhuma observação
    # Remove duplicatas exatas de texto mantendo a primeira origem que escreveu
    notas_dedup = []
    textos_vistos = set()
    for origem, txt in notas:
        # Evita re-encapsular notas já formatadas em rodadas anteriores
        if txt not in textos_vistos:
            textos_vistos.add(txt)
            notas_dedup.append((origem, txt))

    if len(notas_dedup) > 1:
        qtd_notas_mescladas += 1

    if len(notas_dedup) == 0:
        comentario_final = ""
    elif len(notas_dedup) == 1:
        comentario_final = notas_dedup[0][1]
    else:
        comentario_final = " || ".join(f"[{orig}] {txt}" for orig, txt in notas_dedup)

    # 3. Se houve divergência de status, prefixa o resumo dos votos no comentário para aparecer no visualizador
    if len(status_unicos) > 1:
        resumo_votos = " vs ".join(f"{orig}:{st}" for orig, st in votos)
        prefixo = f"[DIVERGÊNCIA: {resumo_votos}]"
        if prefixo not in comentario_final:
            comentario_final = f"{prefixo} {comentario_final}".strip()

    row["status"] = status_final
    row["comentario"] = comentario_final
    row["historico_triagem"] = "; ".join(f"{orig}:{st}" for orig, st in votos)
    linhas_finais.append(row)

df_final = pd.DataFrame(linhas_finais)
df_final.to_csv(SAIDA_MESTRE, index=False, encoding="utf-8-sig")

print(f"Arquivos consolidados ({len(arquivos_triagem)}): {arquivos_triagem}")
print("Distribuição final:", df_final["status"].replace("", "sem_classificacao").value_counts().to_dict())
print(f"Divergências de status enviadas para 'revisar': {qtd_conflitos}")
print(f"Posts com comentários diferentes unificados: {qtd_notas_mescladas}")