from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

class TFIDFRetriever:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TFIDFRetriever, cls).__new__(cls)
            cls._instance.vectorizer = TfidfVectorizer()
            cls._instance.tfidf_matrix = None
            cls._instance.document_mapping = [] # maps matrix index to DocumentChunk id
            cls._instance.is_fitted = False
        return cls._instance

    def fit_all_chunks(self):
        from documents.models import DocumentChunk
        chunks = list(DocumentChunk.objects.all())
        if not chunks:
            return
        
        texts = [c.content for c in chunks]
        self.tfidf_matrix = self.vectorizer.fit_transform(texts)
        self.document_mapping = [{"id": c.id, "content": c.content, "metadata": c.metadata, "document_title": c.version.document.title} for c in chunks]
        self.is_fitted = True

    def search(self, query, top_k=5, filter_doc_ids=None):
        if not self.is_fitted:
            self.fit_all_chunks()
        
        if not self.is_fitted:
            return []
            
        query_vec = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        
        # Sort by similarity
        indices = np.argsort(similarities)[::-1]
        
        results = []
        for idx in indices:
            score = float(similarities[idx])
            if score == 0:
                continue
                
            doc_info = self.document_mapping[idx]
            
            # Apply filter if needed (simulated for simplicity, normally you'd filter before argsort)
            # if filter_doc_ids and doc_info['metadata'].get('document_id') not in filter_doc_ids:
            #     continue
                
            results.append({
                "id": str(doc_info["id"]),
                "content": doc_info["content"],
                "metadata": doc_info["metadata"],
                "document_title": doc_info["document_title"],
                "score": score,
                "distance": 1.0 - score # invert score to simulate distance
            })
            
            if len(results) >= top_k:
                break
                
        return results
