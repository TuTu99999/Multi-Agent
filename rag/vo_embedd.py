import voyageai

vo = voyageai.Client(api_key="pa-a7hvwrO-bTC8TB42Ls3k3KeNnpg6SVWgKZoGPiWkFvI")

def embed(texts):
    response = vo.embed(
        texts,
        model="voyage-3.5",
        input_type="document"
    )
    return response.embeddings