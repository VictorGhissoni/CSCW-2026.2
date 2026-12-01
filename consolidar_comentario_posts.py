import glob
import json
import os
import pandas as pd

POSTS_CSV = "candidatos_limpos.csv"
COMMENTS_CSV = "comentarios_validos.csv"
CACHE_DIR = "cache_comentarios"
OUT_CSV = "corpus_consolidado_triagem.csv"


def load_comments(valid_ids: set[str]) -> pd.DataFrame:
    if os.path.exists(COMMENTS_CSV):
        df_c = pd.read_csv(COMMENTS_CSV)
        df_c["post_id"] = df_c["post_id"].astype(str).str.removeprefix("t3_")
        return df_c[df_c["post_id"].isin(valid_ids)].copy()

    rows = []
    for path in glob.glob(os.path.join(CACHE_DIR, "*.json")):
        pid = os.path.splitext(os.path.basename(path))[0].removeprefix("t3_")
        if pid not in valid_ids:
            continue
        with open(path, "r", encoding="utf-8") as f:
            for item in json.load(f):
                item["post_id"] = pid
                rows.append(item)

    return pd.DataFrame(rows)


def order_thread_tree(comments_df: pd.DataFrame) -> list[dict]:
    if comments_df.empty:
        return []

    records = comments_df.to_dict(orient="records")
    records.sort(key=lambda r: str(r.get("created_date", "")))
    by_id = {f"t1_{r['comment_id']}": r for r in records if r.get("comment_id")}
    children, roots = {}, []

    for r in records:
        parent = str(r.get("parent_id", ""))
        if parent in by_id:
            children.setdefault(parent, []).append(r)
        else:
            roots.append(r)

    ordered = []

    def dfs(node: dict):
        ordered.append(node)
        for child in children.get(f"t1_{node.get('comment_id')}", []):
            dfs(child)

    for root in roots:
        dfs(root)
    return ordered


def main():
    df_posts = pd.read_csv(POSTS_CSV)
    validos = df_posts[df_posts["status"] == "valido"].copy()
    validos["id_clean"] = validos["id"].astype(str).str.removeprefix("t3_")
    valid_ids = set(validos["id_clean"])

    df_comments = load_comments(valid_ids)
    comments_by_post = (
        {pid: grp for pid, grp in df_comments.groupby("post_id")}
        if not df_comments.empty
        else {}
    )

    rows = []
    validos = validos.sort_values(["subreddit", "created_date"]).reset_index(drop=True)

    for post in validos.itertuples():
        pid = post.id_clean
        ordered_comments = order_thread_tree(comments_by_post.get(pid, pd.DataFrame()))

        rows.append({
            "post_id": pid,
            "comment_id": "",
            "tipo_item": "POST",
            "subreddit": post.subreddit,
            "created_date": post.created_date,
            "depth": 0,
            "is_op": "SIM",
            "score": post.score,
            "titulo_ou_contexto": str(post.title or ""),
            "texto": str(post.selftext or ""),
            "codigos_abertos": "",
            "qp1_motivacao": "",
            "qp2_beneficio": "",
            "papel_llm": "",
            "qp3_risco": "",
            "observacoes": str(getattr(post, "comentario", "") or ""),
        })

        for com in ordered_comments:
            depth = int(com.get("depth", 0) or 0)
            is_op = bool(com.get("is_submitter", False))
            indent = "    " * min(depth, 6) + ("↳ " if depth > 0 else "")
            prefix_op = "[OP] " if is_op else ""

            rows.append({
                "post_id": pid,
                "comment_id": com.get("comment_id", ""),
                "tipo_item": "COMENTARIO",
                "subreddit": post.subreddit,
                "created_date": com.get("created_date", ""),
                "depth": depth,
                "is_op": "SIM" if is_op else "NAO",
                "score": com.get("score", 0),
                "titulo_ou_contexto": f"Re: {str(post.title or '')[:70]}",
                "texto": f"{indent}{prefix_op}{str(com.get('body', '')).strip()}",
                "codigos_abertos": "",
                "qp1_motivacao": "",
                "qp2_beneficio": "",
                "papel_llm": "",
                "qp3_risco": "",
                "observacoes": "",
            })

    df_out = pd.DataFrame(rows)
    df_out.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")
    print(f"Salvo em {OUT_CSV}: {len(df_out)} linhas ({len(validos)} posts + {len(df_comments)} comentários)")


if __name__ == "__main__":
    main()