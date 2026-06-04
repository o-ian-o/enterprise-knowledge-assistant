import chromadb
from django.conf import settings
import os

class VectorStoreService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VectorStoreService, cls).__new__(cls)
            cls._instance._init_client()
        return cls._instance

    def _init_client(self): 
        persist_dir = getattr(settings, 'CHROMA_PERSIST_DIR', './chroma_data')
        os.makedirs(persist_dir, exist_ok=True)
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(name='document_chunks')

    def add_documents(self, ids, embeddings, documents, metadatas):
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

    def search(self, query_embedding, n_results=5, where_filter=None):
        kwargs = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"]
        }
        if where_filter:
            kwargs["where"] = where_filter
        
        results = self.collection.query(**kwargs)
        
        # Format results nicely
        formatted_results = []
        if results and results['ids'] and results['ids'][0]:
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    "id": results['ids'][0][i],
                    "content": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "distance": results['distances'][0][i]
                })
        return formatted_results

    def delete_by_version(self, version_id):
        self.collection.delete(
            where={"version_id": version_id}
        )

    def get_collection_stats(self):
        return {
            "count": self.collection.count()
        }
