import voyageai

vo = voyageai.Client(api_key="pa-a7hvwrO-bTC8TB42Ls3k3KeNnpg6SVWgKZoGPiWkFvI")

def embed_texts(texts):
    result = vo.embed(
        texts=texts,
        model="voyage-3.5"
    )
    return result.embeddings