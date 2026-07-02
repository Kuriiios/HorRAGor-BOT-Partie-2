print("C - faiss_index.py chargé")

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

print("D - Début chargement SentenceTransformer")

model = SentenceTransformer("all-MiniLM-L6-v2")

print("E - SentenceTransformer chargé")

print("F - Création liste films")

film_names = [
    "The Conjuring",
    "Hereditary",
    "It",
]

film_ids = [
    12,
    45,
    78,
]

print(f"G - {len(film_names)} films chargés")

print("H - Génération embeddings")

embeddings = model.encode(film_names)

print(f"I - Embeddings générés : {embeddings.shape}")

print("J - Création index FAISS")

index = faiss.IndexFlatL2(
    embeddings.shape[1]
)

print("K - Ajout embeddings dans FAISS")

index.add(
    np.array(embeddings)
)

print(
    f"L - Index FAISS prêt ({index.ntotal} films)"
)