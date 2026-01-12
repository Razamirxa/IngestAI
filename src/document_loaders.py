"""
Document loaders for various file types.
"""
import os
import tempfile
from typing import List, Optional
from dataclasses import dataclass

from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
    CSVLoader,
    JSONLoader,
    UnstructuredMarkdownLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document


@dataclass
class LoadedDocument:
    """Represents a loaded document with metadata."""
    content: str
    source: str
    doc_type: str
    page_number: Optional[int] = None
    metadata: Optional[dict] = None


class DocumentProcessor:
    """Process and load documents from various file types."""
    
    SUPPORTED_EXTENSIONS = {
        ".pdf": "PDF Document",
        ".docx": "Word Document",
        ".doc": "Word Document (Legacy)",
        ".txt": "Text File",
        ".md": "Markdown File",
        ".csv": "CSV File",
        ".json": "JSON File",
    }
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", " ", ""]
        )
    
    def get_file_extension(self, filename: str) -> str:
        """Get the file extension from filename."""
        return os.path.splitext(filename)[1].lower()
    
    def is_supported(self, filename: str) -> bool:
        """Check if the file type is supported."""
        ext = self.get_file_extension(filename)
        return ext in self.SUPPORTED_EXTENSIONS
    
    def load_file(self, file_path: str, filename: str) -> List[LoadedDocument]:
        """Load a file and return list of LoadedDocument objects."""
        ext = self.get_file_extension(filename)
        
        try:
            if ext == ".pdf":
                return self._load_pdf(file_path, filename)
            elif ext in [".docx", ".doc"]:
                return self._load_docx(file_path, filename)
            elif ext == ".txt":
                return self._load_text(file_path, filename)
            elif ext == ".md":
                return self._load_markdown(file_path, filename)
            elif ext == ".csv":
                return self._load_csv(file_path, filename)
            elif ext == ".json":
                return self._load_json(file_path, filename)
            else:
                raise ValueError(f"Unsupported file type: {ext}")
        except Exception as e:
            raise Exception(f"Error loading file {filename}: {str(e)}")
    
    def load_from_uploaded_file(self, uploaded_file) -> List[LoadedDocument]:
        """Load from Streamlit uploaded file object."""
        # Save to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=self.get_file_extension(uploaded_file.name)) as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_path = tmp_file.name
        
        try:
            documents = self.load_file(tmp_path, uploaded_file.name)
            return documents
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def _load_pdf(self, file_path: str, filename: str) -> List[LoadedDocument]:
        """Load PDF document."""
        loader = PyPDFLoader(file_path)
        pages = loader.load()
        
        documents = []
        for i, page in enumerate(pages):
            documents.append(LoadedDocument(
                content=page.page_content,
                source=filename,
                doc_type="PDF",
                page_number=i + 1,
                metadata=page.metadata
            ))
        return documents
    
    def _load_docx(self, file_path: str, filename: str) -> List[LoadedDocument]:
        """Load Word document."""
        loader = Docx2txtLoader(file_path)
        docs = loader.load()
        
        documents = []
        for doc in docs:
            documents.append(LoadedDocument(
                content=doc.page_content,
                source=filename,
                doc_type="Word Document",
                metadata=doc.metadata
            ))
        return documents
    
    def _load_text(self, file_path: str, filename: str) -> List[LoadedDocument]:
        """Load text file."""
        loader = TextLoader(file_path, encoding='utf-8')
        docs = loader.load()
        
        documents = []
        for doc in docs:
            documents.append(LoadedDocument(
                content=doc.page_content,
                source=filename,
                doc_type="Text File",
                metadata=doc.metadata
            ))
        return documents
    
    def _load_markdown(self, file_path: str, filename: str) -> List[LoadedDocument]:
        """Load markdown file."""
        loader = UnstructuredMarkdownLoader(file_path)
        docs = loader.load()
        
        documents = []
        for doc in docs:
            documents.append(LoadedDocument(
                content=doc.page_content,
                source=filename,
                doc_type="Markdown",
                metadata=doc.metadata
            ))
        return documents
    
    def _load_csv(self, file_path: str, filename: str) -> List[LoadedDocument]:
        """Load CSV file."""
        loader = CSVLoader(file_path)
        docs = loader.load()
        
        documents = []
        for doc in docs:
            documents.append(LoadedDocument(
                content=doc.page_content,
                source=filename,
                doc_type="CSV",
                metadata=doc.metadata
            ))
        return documents
    
    def _load_json(self, file_path: str, filename: str) -> List[LoadedDocument]:
        """Load JSON file."""
        try:
            loader = JSONLoader(
                file_path=file_path,
                jq_schema='.',
                text_content=False
            )
            docs = loader.load()
        except Exception:
            # Fallback to text loader for simple JSON
            loader = TextLoader(file_path, encoding='utf-8')
            docs = loader.load()
        
        documents = []
        for doc in docs:
            documents.append(LoadedDocument(
                content=doc.page_content,
                source=filename,
                doc_type="JSON",
                metadata=doc.metadata
            ))
        return documents
    
    def split_documents(self, documents: List[LoadedDocument]) -> List[Document]:
        """Split documents into chunks for vector storage."""
        langchain_docs = []
        for doc in documents:
            langchain_docs.append(Document(
                page_content=doc.content,
                metadata={
                    "source": doc.source,
                    "doc_type": doc.doc_type,
                    "page_number": doc.page_number,
                    **(doc.metadata or {})
                }
            ))
        
        return self.text_splitter.split_documents(langchain_docs)
    
    def get_combined_text(self, documents: List[LoadedDocument]) -> str:
        """Get combined text from all documents."""
        return "\n\n".join([doc.content for doc in documents])
