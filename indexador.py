from sentence_transformers import SentenceTransformer
import faiss, numpy as np, pickle, os, glob, re

KB_DIR = "data/kb"
OUT_INDEX = "faq_index.faiss"
OUT_DOCS = "faq_docs.pkl"

def read_txts(kb_dir):
    files = sorted(glob.glob(os.path.join(kb_dir, "*.txt")))
    docs = []
    for path in files:
        name = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        # normalização leve
        raw = re.sub(r"\s+\n", "\n", raw)
        raw = re.sub(r"\n{2,}", "\n\n", raw).strip()
        # split por parágrafos e sentenças simples
        parts = re.split(r"(\n\n+|(?<=\.)\s+)", raw)
        text = "".join(parts)
        # chunker por tamanho aproximado
        CHUNK_SIZE = 850
        OVERLAP = 150
        i = 0
        while i < len(text):
            chunk = text[i:i+CHUNK_SIZE]
            # estenda até fim de sentença se possível
            m = re.search(r".*?[.!?](\s|$)", text[i:i+CHUNK_SIZE+200], re.S)
            if m and len(m.group(0)) > len(chunk):
                chunk = m.group(0)
            chunk = chunk.strip()
            if len(chunk) > 200:  # evita pedaços muito curtos
                docs.append(f"[{name}] {chunk}")
            i += max(len(chunk) - OVERLAP, 1)
    return docs

def main():
    docs = read_txts(KB_DIR)
    if not docs:
        raise SystemExit(f"No .txt files found in {KB_DIR}")

    print(f"Total chunks: {len(docs)}")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    emb = model.encode(docs, convert_to_numpy=True).astype("float32")

    index = faiss.IndexFlatL2(emb.shape[1])
    index.add(np.array(emb))

    faiss.write_index(index, OUT_INDEX)
    with open(OUT_DOCS, "wb") as f:
        pickle.dump(docs, f)

    print(f"Index written: {OUT_INDEX} | Docs: {OUT_DOCS}")

if __name__ == "__main__":
    main()
