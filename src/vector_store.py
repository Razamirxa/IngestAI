"""
Vector database integrations for Pinecone and Qdrant.
"""
import uuid
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from abc import ABC, abstractmethod

from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings


@dataclass
class VectorDocument:
    """Document to be stored in vector database."""
    id: str
    content: str
    embedding: List[float]
    metadata: Dict[str, Any]


class VectorStoreBase(ABC):
    """Abstract base class for vector stores."""
    
    @abstractmethod
    def create_collection(self, collection_name: str, dimension: int) -> bool:
        """Create a new collection/index."""
        pass
    
    @abstractmethod
    def add_documents(self, documents: List[Document], collection_name: str) -> int:
        """Add documents to the collection."""
        pass
    
    @abstractmethod
    def search(self, query: str, collection_name: str, top_k: int = 5) -> List[Dict]:
        """Search for similar documents."""
        pass
    
    @abstractmethod
    def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection."""
        pass
    
    @abstractmethod
    def list_collections(self) -> List[str]:
        """List all collections."""
        pass


class PineconeVectorStore(VectorStoreBase):
    """Pinecone vector store implementation."""
    
    def __init__(self, api_key: str, environment: str = "us-east-1", openai_api_key: str = None):
        from pinecone import Pinecone, ServerlessSpec
        
        self.pc = Pinecone(api_key=api_key)
        self.environment = environment
        self.embeddings = OpenAIEmbeddings(
            api_key=openai_api_key,
            model="text-embedding-3-small"
        ) if openai_api_key else None
        self.ServerlessSpec = ServerlessSpec
    
    def create_collection(self, collection_name: str, dimension: int = 1536) -> bool:
        """Create a new Pinecone index."""
        try:
            # Check if index exists
            existing_indexes = [idx.name for idx in self.pc.list_indexes()]
            if collection_name in existing_indexes:
                return True
            
            self.pc.create_index(
                name=collection_name,
                dimension=dimension,
                metric="cosine",
                spec=self.ServerlessSpec(
                    cloud="aws",
                    region=self.environment
                )
            )
            return True
        except Exception as e:
            raise Exception(f"Failed to create Pinecone index: {str(e)}")
    
    def add_documents(self, documents: List[Document], collection_name: str, namespace: str = "default") -> int:
        """Add documents to Pinecone index."""
        if not self.embeddings:
            raise ValueError("OpenAI API key required for embeddings")
        
        try:
            index = self.pc.Index(collection_name)
            
            # Generate embeddings
            texts = [doc.page_content for doc in documents]
            embeddings = self.embeddings.embed_documents(texts)
            
            # Prepare vectors for upsert
            vectors = []
            for i, (doc, embedding) in enumerate(zip(documents, embeddings)):
                vector_id = str(uuid.uuid4())
                vectors.append({
                    "id": vector_id,
                    "values": embedding,
                    "metadata": {
                        "content": doc.page_content[:4000],  # Pinecone metadata limit
                        **doc.metadata
                    }
                })
            
            # Batch upsert
            batch_size = 100
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                index.upsert(vectors=batch, namespace=namespace)
            
            return len(vectors)
        except Exception as e:
            raise Exception(f"Failed to add documents to Pinecone: {str(e)}")
    
    def search(self, query: str, collection_name: str, top_k: int = 5, namespace: str = "default") -> List[Dict]:
        """Search for similar documents in Pinecone."""
        if not self.embeddings:
            raise ValueError("OpenAI API key required for embeddings")
        
        try:
            index = self.pc.Index(collection_name)
            
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # Search
            results = index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True,
                namespace=namespace
            )
            
            documents = []
            for match in results.matches:
                documents.append({
                    "id": match.id,
                    "score": match.score,
                    "content": match.metadata.get("content", ""),
                    "metadata": match.metadata
                })
            
            return documents
        except Exception as e:
            raise Exception(f"Failed to search Pinecone: {str(e)}")
    
    def delete_collection(self, collection_name: str) -> bool:
        """Delete a Pinecone index."""
        try:
            self.pc.delete_index(collection_name)
            return True
        except Exception as e:
            raise Exception(f"Failed to delete Pinecone index: {str(e)}")
    
    def list_collections(self) -> List[str]:
        """List all Pinecone indexes."""
        try:
            return [idx.name for idx in self.pc.list_indexes()]
        except Exception as e:
            raise Exception(f"Failed to list Pinecone indexes: {str(e)}")


class QdrantVectorStore(VectorStoreBase):
    """Qdrant vector store implementation."""
    
    def __init__(self, url: str = "http://localhost:6333", api_key: str = None, openai_api_key: str = None):
        from qdrant_client import QdrantClient
        from qdrant_client.models import VectorParams, Distance
        
        # Configure client with longer timeout for cloud instances
        self.client = QdrantClient(
            url=url, 
            api_key=api_key,
            timeout=60  # 60 seconds timeout for cloud operations
        )
        self.VectorParams = VectorParams
        self.Distance = Distance
        self.embeddings = OpenAIEmbeddings(
            api_key=openai_api_key,
            model="text-embedding-3-small"
        ) if openai_api_key else None
    
    def create_collection(self, collection_name: str, dimension: int = 1536) -> bool:
        """Create a new Qdrant collection."""
        from qdrant_client.models import PayloadSchemaType
        
        try:
            # Check if collection exists
            collections = self.client.get_collections().collections
            if any(c.name == collection_name for c in collections):
                # Ensure index exists on existing collection
                self._ensure_source_index(collection_name)
                return True
            
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=self.VectorParams(
                    size=dimension,
                    distance=self.Distance.COSINE
                )
            )
            
            # Create payload index for filtering by source
            self._ensure_source_index(collection_name)
            
            return True
        except Exception as e:
            raise Exception(f"Failed to create Qdrant collection: {str(e)}")
    
    def _ensure_source_index(self, collection_name: str):
        """Ensure payload index exists for source field."""
        from qdrant_client.models import PayloadSchemaType
        
        try:
            self.client.create_payload_index(
                collection_name=collection_name,
                field_name="source",
                field_schema=PayloadSchemaType.KEYWORD
            )
        except Exception:
            # Index might already exist, ignore error
            pass
    
    def add_documents(self, documents: List[Document], collection_name: str) -> int:
        """Add documents to Qdrant collection."""
        from qdrant_client.models import PointStruct
        import time
        
        if not self.embeddings:
            raise ValueError("OpenAI API key required for embeddings")
        
        try:
            # Generate embeddings in smaller batches to avoid OpenAI rate limits
            texts = [doc.page_content for doc in documents]
            embeddings = self.embeddings.embed_documents(texts)
            
            # Prepare points for upsert
            points = []
            for i, (doc, embedding) in enumerate(zip(documents, embeddings)):
                point = PointStruct(
                    id=str(uuid.uuid4()),
                    vector=embedding,
                    payload={
                        "content": doc.page_content,
                        **doc.metadata
                    }
                )
                points.append(point)
            
            # Batch upsert with smaller batch size for cloud reliability
            batch_size = 20  # Smaller batches for cloud instances
            for i in range(0, len(points), batch_size):
                batch = points[i:i + batch_size]
                self.client.upsert(
                    collection_name=collection_name,
                    points=batch,
                    wait=True  # Wait for operation to complete
                )
                # Small delay between batches to avoid overwhelming the cloud
                if i + batch_size < len(points):
                    time.sleep(0.5)
            
            return len(points)
        except Exception as e:
            raise Exception(f"Failed to add documents to Qdrant: {str(e)}")
    
    def search(self, query: str, collection_name: str, top_k: int = 5) -> List[Dict]:
        """Search for similar documents in Qdrant."""
        if not self.embeddings:
            raise ValueError("OpenAI API key required for embeddings")
        
        try:
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # Search
            results = self.client.search(
                collection_name=collection_name,
                query_vector=query_embedding,
                limit=top_k
            )
            
            documents = []
            for result in results:
                documents.append({
                    "id": result.id,
                    "score": result.score,
                    "content": result.payload.get("content", ""),
                    "metadata": result.payload
                })
            
            return documents
        except Exception as e:
            raise Exception(f"Failed to search Qdrant: {str(e)}")
    
    def delete_collection(self, collection_name: str) -> bool:
        """Delete a Qdrant collection."""
        try:
            self.client.delete_collection(collection_name)
            return True
        except Exception as e:
            raise Exception(f"Failed to delete Qdrant collection: {str(e)}")
    
    def list_collections(self) -> List[str]:
        """List all Qdrant collections."""
        try:
            collections = self.client.get_collections().collections
            return [c.name for c in collections]
        except Exception as e:
            raise Exception(f"Failed to list Qdrant collections: {str(e)}")
    
    def get_documents_by_source(self, collection_name: str) -> Dict[str, List[Dict]]:
        """Get all documents grouped by source (URL or file)."""
        try:
            # Scroll through all points in the collection
            all_points = []
            offset = None
            
            while True:
                results, offset = self.client.scroll(
                    collection_name=collection_name,
                    limit=100,
                    offset=offset,
                    with_payload=True,
                    with_vectors=False
                )
                all_points.extend(results)
                
                if offset is None:
                    break
            
            # Group by source
            sources = {}
            for point in all_points:
                source = point.payload.get("source", "unknown")
                doc_type = point.payload.get("doc_type", "unknown")
                title = point.payload.get("title", source)
                
                if source not in sources:
                    sources[source] = {
                        "source": source,
                        "title": title,
                        "doc_type": doc_type,
                        "chunk_count": 0,
                        "point_ids": []
                    }
                
                sources[source]["chunk_count"] += 1
                sources[source]["point_ids"].append(point.id)
            
            return sources
        except Exception as e:
            raise Exception(f"Failed to get documents from Qdrant: {str(e)}")
    
    def delete_by_source(self, collection_name: str, source: str) -> int:
        """Delete all points with a specific source."""
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        
        try:
            # Ensure index exists before filtering
            self._ensure_source_index(collection_name)
            
            # Delete points matching the source
            result = self.client.delete(
                collection_name=collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="source",
                            match=MatchValue(value=source)
                        )
                    ]
                ),
                wait=True
            )
            return result
        except Exception as e:
            raise Exception(f"Failed to delete documents from Qdrant: {str(e)}")
    
    def delete_by_ids(self, collection_name: str, point_ids: List[str]) -> bool:
        """Delete specific points by their IDs."""
        try:
            self.client.delete(
                collection_name=collection_name,
                points_selector=point_ids,
                wait=True
            )
            return True
        except Exception as e:
            raise Exception(f"Failed to delete points from Qdrant: {str(e)}")
    
    def get_collection_stats(self, collection_name: str) -> Dict:
        """Get statistics for a collection."""
        try:
            info = self.client.get_collection(collection_name)
            
            # Get vector config
            vector_size = 1536
            distance = "Cosine"
            if info.config and info.config.params and info.config.params.vectors:
                vectors_config = info.config.params.vectors
                if hasattr(vectors_config, 'size'):
                    vector_size = vectors_config.size
                if hasattr(vectors_config, 'distance'):
                    distance = str(vectors_config.distance.name) if hasattr(vectors_config.distance, 'name') else str(vectors_config.distance)
            
            # Get segments count
            segments = info.segments_count if hasattr(info, 'segments_count') else 0
            
            return {
                "points_count": info.points_count,
                "segments": segments,
                "vector_size": vector_size,
                "distance": distance,
                "status": info.status.name if hasattr(info.status, 'name') else str(info.status)
            }
        except Exception as e:
            raise Exception(f"Failed to get collection stats: {str(e)}")


def get_vector_store(
    db_type: str,
    pinecone_api_key: str = None,
    pinecone_environment: str = "us-east-1",
    qdrant_url: str = "http://localhost:6333",
    qdrant_api_key: str = None,
    openai_api_key: str = None
) -> VectorStoreBase:
    """Factory function to get the appropriate vector store."""
    if db_type.lower() == "pinecone":
        if not pinecone_api_key:
            raise ValueError("Pinecone API key is required")
        return PineconeVectorStore(
            api_key=pinecone_api_key,
            environment=pinecone_environment,
            openai_api_key=openai_api_key
        )
    elif db_type.lower() == "qdrant":
        return QdrantVectorStore(
            url=qdrant_url,
            api_key=qdrant_api_key,
            openai_api_key=openai_api_key
        )
    else:
        raise ValueError(f"Unsupported vector database type: {db_type}")
