from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec

load_dotenv()


class PineconeVectorClient:
    """Client for Pinecone vector DB operations.

    Inputs:
    - api_key: Pinecone API key (str).
    - index_name: Pinecone index name (str).
    - dimension: Vector dimension for a new index (int, default 1536).
    - metric: Similarity metric (str, default "cosine").
    - cloud: Pinecone cloud provider for serverless index (str, default "aws").
    - region: Pinecone region for serverless index (str, default "us-east-1").

    Outputs:
    - Provides methods returning dictionaries from Pinecone SDK for:
      upsert, fetch, query, delete, index statistics, and index list.
    """

    def __init__(
        self,
        api_key: str,
        index_name: str,
        dimension: int = 1536,
        metric: str = "cosine",
        cloud: str = "aws",
        region: str = "us-east-1",
    ) -> None:
        self.pc = Pinecone(api_key=api_key)
        self.index_name = index_name

        existing_indexes = [item["name"] for item in self.pc.list_indexes()]
        if index_name not in existing_indexes:
            self.pc.create_index(
                name=index_name,
                dimension=dimension,
                metric=metric,
                spec=ServerlessSpec(cloud=cloud, region=region),
            )

        self.index = self.pc.Index(index_name)

    def upsert_vectors(self, vectors: List[Dict[str, Any]], namespace: str = "default") -> Dict[str, Any]:
        """Insert or update vectors.

        Input:
        - vectors: List like [{"id": str, "values": List[float], "metadata": dict}, ...].
        - namespace: Namespace name (str).

        Output:
        - Dict with upsert status, including count of processed vectors.
        """
        return self.index.upsert(vectors=vectors, namespace=namespace)

    def fetch_vector(self, vector_id: str, namespace: str = "default") -> Dict[str, Any]:
        """Fetch vector by ID.

        Input:
        - vector_id: Vector identifier (str).
        - namespace: Namespace name (str).

        Output:
        - Dict containing found vector data.
        """
        return self.index.fetch(ids=[vector_id], namespace=namespace)

    def query_vector(
        self,
        vector: List[float],
        top_k: int = 10,
        filter_dict: Optional[Dict[str, Any]] = None,
        namespace: str = "default",
    ) -> Dict[str, Any]:
        """Search for similar vectors.

        Input:
        - vector: Query vector values (List[float]).
        - top_k: Number of nearest matches to return (int).
        - filter_dict: Optional metadata filter (dict or None).
        - namespace: Namespace name (str).

        Output:
        - Dict with matches, scores, and metadata.
        """
        return self.index.query(
            vector=vector,
            top_k=top_k,
            filter=filter_dict,
            namespace=namespace,
            include_metadata=True,
        )

    def delete_vector(self, vector_id: str, namespace: str = "default") -> Dict[str, Any]:
        """Delete one vector by ID.

        Input:
        - vector_id: Vector identifier (str).
        - namespace: Namespace name (str).

        Output:
        - Dict with delete operation result.
        """
        return self.index.delete(ids=[vector_id], namespace=namespace)

    def delete_all_vectors(self, namespace: str = "default") -> Dict[str, Any]:
        """Delete all vectors from namespace.

        Input:
        - namespace: Namespace name (str).

        Output:
        - Dict with delete operation result.
        """
        return self.index.delete(delete_all=True, namespace=namespace)

    def describe_index_stats(self) -> Dict[str, Any]:
        """Return index statistics.

        Input:
        - None.

        Output:
        - Dict with vector counts and namespace stats.
        """
        return self.index.describe_index_stats()

    def list_indexes(self) -> List[Dict[str, Any]]:
        """Return available indexes.

        Input:
        - None.

        Output:
        - List of index descriptors.
        """
        return list(self.pc.list_indexes())

    def delete_index(self) -> None:
        """Delete current index by name.

        Input:
        - None.

        Output:
        - None. Removes the index from Pinecone.
        """
        self.pc.delete_index(self.index_name)


def _demo() -> None:
    pinecone_key = os.getenv("PINECONE_API_KEY")
    index_name = os.getenv("PINECONE_INDEX_NAME", "test-index")
    cloud = os.getenv("PINECONE_CLOUD", "aws")
    region = os.getenv("PINECONE_REGION", "us-east-1")

    if not pinecone_key:
        raise ValueError("PINECONE_API_KEY is empty. Fill it in .env file.")

    client = PineconeVectorClient(
        api_key=pinecone_key,
        index_name=index_name,
        dimension=1536,
        metric="cosine",
        cloud=cloud,
        region=region,
    )

    vector_1 = [0.01] * 1536
    vector_2 = [0.02] * 1536

    upsert_result = client.upsert_vectors(
        vectors=[
            {
                "id": "vector1",
                "values": vector_1,
                "metadata": {"category": "pizza", "text": "Пепперони и сыр"},
            },
            {
                "id": "vector2",
                "values": vector_2,
                "metadata": {"category": "drink", "text": "Газировка и лед"},
            },
        ]
    )
    print("Upsert result:", upsert_result)

    fetched = client.fetch_vector("vector1")
    print("Fetch vector1:", fetched)

    query_result = client.query_vector(vector=vector_1, top_k=2)
    print("Query result:", query_result)

    stats = client.describe_index_stats()
    print("Index stats:", stats)


if __name__ == "__main__":
    _demo()
