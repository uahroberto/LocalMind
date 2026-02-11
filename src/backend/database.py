"""
Database module for vector storage and retrieval using PostgreSQL with pgvector.

Provides VectorDB class for managing document embeddings and similarity search.
"""

from typing import Any, List, Tuple

import psycopg2
from psycopg2.extensions import connection as Connection
from psycopg2.extras import Json

from src.config.settings import settings


class VectorDB:
    """Vector database client for storing and searching document embeddings."""

    def __init__(self) -> None:
        """Initialize database connection."""
        try:
            self.conn: Connection = psycopg2.connect(
                settings.get_db_connection_string()
            )
            self.conn.autocommit = False
        except psycopg2.Error as e:
            raise ConnectionError(f"Failed to connect to database: {e}")

    def init_db(self) -> None:
        """
        Initialize database schema.

        Creates documents table with vector column and HNSW index for similarity search.
        """
        try:
            with self.conn.cursor() as cur:
                # Enable pgvector extension
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

                # Create documents table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS documents (
                        id SERIAL PRIMARY KEY,
                        content TEXT NOT NULL,
                        metadata JSONB,
                        embedding VECTOR(1024)
                    );
                """)

                # Create HNSW index for fast cosine similarity search
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS documents_embedding_idx
                    ON documents
                    USING hnsw (embedding vector_cosine_ops);
                """)

                self.conn.commit()
        except psycopg2.Error as e:
            self.conn.rollback()
            raise RuntimeError(f"Failed to initialize database: {e}")

    def insert_document(
        self,
        content: str,
        metadata: dict[str, Any],
        embedding: List[float]
    ) -> int:
        """
        Insert a document with its embedding into the database.

        Args:
            content: The document text content
            metadata: Document metadata (e.g., source, page number)
            embedding: Vector embedding of the document

        Returns:
            The ID of the inserted document

        Raises:
            RuntimeError: If insertion fails
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO documents (content, metadata, embedding)
                    VALUES (%s, %s, %s)
                    RETURNING id;
                    """,
                    (content, Json(metadata), embedding)
                )
                doc_id = cur.fetchone()[0]
                self.conn.commit()
                return doc_id
        except psycopg2.Error as e:
            self.conn.rollback()
            raise RuntimeError(f"Failed to insert document: {e}")

    def search_similar(
        self,
        query_embedding: List[float],
        k: int = 5
    ) -> List[Tuple[str, dict[str, Any]]]:
        """
        Search for documents similar to the query embedding.

        Args:
            query_embedding: Vector embedding of the search query
            k: Number of similar documents to retrieve

        Returns:
            List of tuples containing (content, metadata) for similar documents

        Raises:
            RuntimeError: If search fails
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT content, metadata
                    FROM documents
                    ORDER BY embedding <=> %s
                    LIMIT %s;
                    """,
                    (query_embedding, k)
                )
                results = cur.fetchall()
                return [(row[0], row[1]) for row in results]
        except psycopg2.Error as e:
            raise RuntimeError(f"Failed to search documents: {e}")

    def close(self) -> None:
        """Close the database connection."""
        if self.conn:
            self.conn.close()

    def __enter__(self) -> "VectorDB":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.close()
