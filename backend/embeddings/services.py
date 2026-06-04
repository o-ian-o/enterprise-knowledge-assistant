from sentence_transformers import SentenceTransformer
from django.conf import settings

class EmbeddingService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
            cls._instance._init_model()
        return cls._instance

    def _init_model(self):
        model_name = getattr(settings, 'EMBEDDING_MODEL', 'all-MiniLM-L6-v2')
        self.model = SentenceTransformer(model_name)
    
    def generate_embeddings(self, texts):
        if not isinstance(texts, list):
            texts = [texts]
        embeddings = self.model.encode(texts)
        return embeddings.tolist()

    def embed_document_chunks(self, version_id):
        from documents.models import DocumentVersion, DocumentChunk
        from .vector_store import VectorStoreService

        version = DocumentVersion.objects.get(id=version_id)
        chunks = version.chunks.all()
        
        if not chunks:
            return

        texts = [c.content for c in chunks]
        embeddings = self.generate_embeddings(texts)
        
        ids = [str(c.id) for c in chunks]
        metadatas = []
        for c in chunks:
            meta = c.metadata.copy()
            meta.update({
                "version_id": version.id,
                "document_id": version.document.id,
                "document_title": version.document.title,
                "chunk_index": c.chunk_index
            })
            metadatas.append(meta)

        # Store in ChromaDB
        store = VectorStoreService()
        store.add_documents(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)

        # Update DB with embedding IDs
        for i, c in enumerate(chunks):
            c.embedding_id = ids[i]
        
        DocumentChunk.objects.bulk_update(chunks, ['embedding_id'])
