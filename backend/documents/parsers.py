import io
import PyPDF2
import docx

class BaseParser:
    def parse(self, file_obj):
        raise NotImplementedError

class PDFParser(BaseParser):
    def parse(self, file_obj):
        chunks = []
        reader = PyPDF2.PdfReader(file_obj)
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                chunks.append({
                    "content": text.strip(),
                    "metadata": {"page": i + 1, "source": "pdf"}
                })
        return chunks

class DocxParser(BaseParser):
    def parse(self, file_obj):
        chunks = []
        doc = docx.Document(file_obj)
        for i, para in enumerate(doc.paragraphs):
            if para.text.strip():
                chunks.append({
                    "content": para.text.strip(),
                    "metadata": {"paragraph": i + 1, "source": "docx"}
                })
        return chunks

class TextParser(BaseParser):
    def parse(self, file_obj):
        content = file_obj.read().decode('utf-8', errors='ignore')
        return [{"content": content.strip(), "metadata": {"source": "txt"}}]

class MarkdownParser(TextParser):
    pass

def get_parser(file_type):
    file_type = file_type.lower()
    if file_type == 'pdf':
        return PDFParser()
    elif file_type == 'docx':
        return DocxParser()
    elif file_type in ['txt', 'text']:
        return TextParser()
    elif file_type in ['md', 'markdown']:
        return MarkdownParser()
    else:
        raise ValueError(f"Unsupported file type: {file_type}")
