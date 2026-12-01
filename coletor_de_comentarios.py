import datetime as dt
import hashlib
import json
import logging
import os
import time
import pandas as pd
import requests

BASE_URL = "https://arctic-shift.photon-reddit.com/api"
INPUT_CSV = "candidatos_limpos.csv"
OUT_COMMENTS_CSV = "comentarios_validos.csv"
OUT_POSTS_CSV = "posts_validos_com_comentarios.csv"
OUT_LOG_FILE = "coleta_comentarios.log"
OUT_LOG_CSV = "log_coleta_comentarios.csv"
CACHE_DIR = "cache_comentarios"
SALT = "troque-este-sal-aleatorio"  # Mesmo sal usado na anonimização dos posts

HEADERS = {
    "User-Agent": "UFRJ-CSCW-Research-LLMs-Entrepreneurship/1.0"
}


def setup_logger() -> logging.Logger:
    logger = logging.getLogger("coleta_comentarios")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    fh = logging.FileHandler(OUT_LOG_FILE, mode="w", encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    return logger


logger = setup_logger()


def hash_author(author: str) -> str:
    if not author or str(author) in ("[deleted]", "[removed]", "nan"):
        return "deleted"
    return hashlib.sha256(f"{SALT}:{author}".encode("utf-8")).hexdigest()[:16]


def iso_utc(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def get_with_retry(url: str, params: dict, max_retries: int = 5) -> dict:
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=60)
            if resp.status_code == 429:
                wait = int(resp.headers.get("Retry-After", 10 * attempt))
                logger.warning(f"Rate limit (429) para link_id={params.get('link_id')}. Aguardando {wait}s...")
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            wait = 3 * attempt
            logger.warning(
                f"Erro de rede para link_id={params.get('link_id')} ({e}) — "
                f"tentativa {attempt}/{max_retries} em {wait}s..."
            )
            time.sleep(wait)
    raise RuntimeError(f"Falha após {max_retries} tentativas para params={params}")


def fetch_all_comments(post_id: str) -> tuple[list[dict], int]:
    """Busca todos os comentários de um post no Arctic Shift, paginando por created_utc."""
    clean_id = str(post_id).removeprefix("t3_")
    after = None
    seen = set()
    all_rows = []
    pages = 0

    while True:
        pages += 1
        params = {
            "link_id": clean_id,
            "limit": 100,
            "sort": "asc",
        }
        if after:
            params["after"] = after

        payload = get_with_retry(f"{BASE_URL}/comments/search", params)
        batch = payload.get("data", [])
        new_rows = [c for c in batch if c.get("id") not in seen]

        if not new_rows:
            break

        for c in new_rows:
            seen.add(c["id"])
            all_rows.append(c)

        if pages > 1:
            logger.info(f"  [{clean_id}] Página {pages}: +{len(new_rows)} comentários (acumulado: {len(all_rows)})")

        if len(batch) < 100:
            break

        after = iso_utc(new_rows[-1]["created_utc"])
        time.sleep(0.8)

    return all_rows, pages


def build_structured_comments(post_id: str, raw_comments: list[dict]) -> tuple[list[dict], dict]:
    """Calcula profundidade na árvore, limpa removidos, anonimiza autores e retorna estatísticas de descarte."""
    by_fullname = {f"t1_{c['id']}": c for c in raw_comments if "id" in c}

    def get_depth(c: dict) -> int:
        d = 0
        curr = c
        visited = set()
        while curr.get("parent_id") in by_fullname and curr["parent_id"] not in visited:
            visited.add(curr["parent_id"])
            curr = by_fullname[curr["parent_id"]]
            d += 1
        return d

    raw_sorted = sorted(raw_comments, key=lambda x: x.get("created_utc", 0))
    structured = []
    stats = {"brutos": len(raw_comments), "validos": 0, "descartados_removidos": 0, "descartados_bot": 0}

    for c in raw_sorted:
        body = (c.get("body") or "").strip()
        author = str(c.get("author") or "")

        if author == "AutoModerator":
            stats["descartados_bot"] += 1
            continue
        if not body or body in ("[removed]", "[deleted]"):
            stats["descartados_removidos"] += 1
            continue

        created_ts = c.get("created_utc")
        created_str = (
            dt.datetime.fromtimestamp(created_ts, tz=dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            if created_ts
            else ""
        )

        structured.append({
            "post_id": str(post_id).removeprefix("t3_"),
            "comment_id": c.get("id"),
            "parent_id": c.get("parent_id"),
            "depth": get_depth(c),
            "created_date": created_str,
            "score": c.get("score", 0),
            "author_hash": hash_author(author),
            "is_submitter": bool(c.get("is_submitter", False)),
            "body": body,
        })

    stats["validos"] = len(structured)
    return structured, stats


def main():
    start_time = time.time()
    os.makedirs(CACHE_DIR, exist_ok=True)
    df = pd.read_csv(INPUT_CSV)
    validos = df[df["status"] == "valido"].copy()
    logger.info(f"Iniciando coleta de comentários | Posts válidos: {len(validos)}")

    all_comments_flat = []
    threads_by_post = {}
    counts_by_post = {}
    audit_logs = []

    for idx, row in enumerate(validos.itertuples(), start=1):
        pid = str(row.id).removeprefix("t3_")
        subreddit = getattr(row, "subreddit", "")
        expected_comments = int(getattr(row, "num_comments", 0) or 0)
        cache_file = os.path.join(CACHE_DIR, f"{pid}.json")

        origem = "api"
        pages = 0
        erro_msg = ""

        try:
            if expected_comments == 0:
                origem = "pulado_zero_comentarios"
                structured = []
                stats = {"brutos": 0, "validos": 0, "descartados_removidos": 0, "descartados_bot": 0}
            elif os.path.exists(cache_file):
                origem = "cache"
                with open(cache_file, "r", encoding="utf-8") as f:
                    structured = json.load(f)
                stats = {
                    "brutos": len(structured),
                    "validos": len(structured),
                    "descartados_removidos": 0,
                    "descartados_bot": 0,
                }
            else:
                raw, pages = fetch_all_comments(pid)
                structured, stats = build_structured_comments(pid, raw)
                with open(cache_file, "w", encoding="utf-8") as f:
                    json.dump(structured, f, ensure_ascii=False, indent=2)
                time.sleep(0.8)

            logger.info(
                f"[{idx}/{len(validos)}] r/{subreddit} | id={pid} | origem={origem} | "
                f"esperado_csv={expected_comments} | brutos={stats['brutos']} | "
                f"validos={stats['validos']} (removidos={stats['descartados_removidos']}, "
                f"bots={stats['descartados_bot']})"
            )

        except Exception as e:
            origem = "erro"
            erro_msg = str(e)
            structured = []
            stats = {"brutos": 0, "validos": 0, "descartados_removidos": 0, "descartados_bot": 0}
            logger.error(f"[{idx}/{len(validos)}] r/{subreddit} | id={pid} | FALHA: {erro_msg}")

        all_comments_flat.extend(structured)
        threads_by_post[pid] = json.dumps(structured, ensure_ascii=False)
        counts_by_post[pid] = stats["validos"]

        audit_logs.append({
            "ordem": idx,
            "post_id": pid,
            "subreddit": subreddit,
            "origem": origem,
            "paginas_api": pages,
            "num_comments_csv": expected_comments,
            "comentarios_brutos": stats["brutos"],
            "comentarios_validos": stats["validos"],
            "descartados_removidos": stats["descartados_removidos"],
            "descartados_bot": stats["descartados_bot"],
            "erro": erro_msg,
        })

    # 1) Salva tabela plana de comentários
    df_comments = pd.DataFrame(all_comments_flat)
    df_comments.to_csv(OUT_COMMENTS_CSV, index=False, encoding="utf-8")

    # 2) Salva os posts válidos enriquecidos
    validos["id_clean"] = validos["id"].astype(str).str.removeprefix("t3_")
    validos["comentarios_uteis_coletados"] = validos["id_clean"].map(counts_by_post).fillna(0).astype(int)
    validos["comentarios_json"] = validos["id_clean"].map(threads_by_post)
    validos.drop(columns=["id_clean"]).to_csv(OUT_POSTS_CSV, index=False, encoding="utf-8")

    # 3) Salva log estruturado por post (ótimo para preencher Tabela 1 e Seção 4.2 do artigo)
    df_log = pd.DataFrame(audit_logs)
    df_log.to_csv(OUT_LOG_CSV, index=False, encoding="utf-8")

    elapsed = time.time() - start_time
    logger.info("=" * 65)
    logger.info(f"Coleta finalizada em {elapsed:.1f}s")
    logger.info(f"Posts processados: {len(validos)} | Erros: {(df_log['origem'] == 'erro').sum()}")
    logger.info(f"Comentários brutos retornados: {df_log['comentarios_brutos'].sum()}")
    logger.info(
        f"Descartados: {df_log['descartados_removidos'].sum()} removidos/deletados, "
        f"{df_log['descartados_bot'].sum()} bots"
    )
    logger.info(f"Comentários válidos salvos em {OUT_COMMENTS_CSV}: {len(df_comments)}")
    logger.info(f"Logs salvos em {OUT_LOG_FILE} e {OUT_LOG_CSV}")


if __name__ == "__main__":
    main()