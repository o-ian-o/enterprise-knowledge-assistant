import tiktoken

class RecursiveChunker:
    def __init__(self, chunk_size=512, chunk_overlap=50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except:
            # Fallback
            self.tokenizer = None

    def count_tokens(self, text):
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        return len(text.split())

    def split_text(self, text):
        # A simple naive chunker for this prototype
        words = text.split()
        chunks = []
        i = 0
        while i < len(words):
            chunk = " ".join(words[i:i + self.chunk_size])
            chunks.append(chunk)
            i += self.chunk_size - self.chunk_overlap
            # To avoid infinite loop on small text
            if i >= len(words) or self.chunk_size <= self.chunk_overlap:
                break
        return chunks

    def process_parsed_data(self, parsed_data):
        final_chunks = []
        for item in parsed_data:
            text = item.get("content", "")
            meta = item.get("metadata", {})
            sub_chunks = self.split_text(text)
            for chunk_text in sub_chunks:
                if chunk_text.strip():
                    final_chunks.append({
                        "content": chunk_text,
                        "metadata": meta,
                        "token_count": self.count_tokens(chunk_text)
                    })
        return final_chunks
