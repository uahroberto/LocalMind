"""
Document ingestion module for processing and storing documents.

Handles loading PDFs and text files, chunking, embedding generation, and storage.
"""

import os
from typing import List

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter

from src.backend.database import VectorDB
from src.backend.llm import get_embedding


def process_document(file_path: str, db: VectorDB) -> int:
    """
    Process a document file and store its chunks in the vector database.

    Supports PDF and TXT files. Chunks the document, generates embeddings,
    and stores them in the database.

    Args:
        file_path: Path to the document file
        db: VectorDB instance for storage

    Returns:
        Number of chunks processed and stored

    Raises:
        ValueError: If file type is not supported
        RuntimeError: If processing fails
    """
    # Determine file type and load document
    file_ext = os.path.splitext(file_path)[1].lower()

    try:
        if file_ext == ".pdf":
            loader = PyPDFLoader(file_path)
        elif file_ext == ".txt":
            loader = TextLoader(file_path, encoding="utf-8")
        else:
            raise ValueError(
                f"Unsupported file type: {file_ext}. Only PDF and TXT are supported."
            )

        documents = loader.load()
    except Exception as e:
        raise RuntimeError(f"Failed to load document: {e}")

    # Split documents into chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )

    chunks = text_splitter.split_documents(documents)

    # Process each chunk
    chunks_processed = 0
    for i, chunk in enumerate(chunks):
        try:
            # Generate embedding for the chunk
            embedding = get_embedding(chunk.page_content)

            # Prepare metadata
            metadata = {
                "source": file_path,
                "chunk_index": i,
                "total_chunks": len(chunks)
            }

            # Add existing metadata from the document
            if hasattr(chunk, "metadata") and chunk.metadata:
                metadata.update(chunk.metadata)

            # Store in database
            db.insert_document(
                content=chunk.page_content,
                metadata=metadata,
                embedding=embedding
            )

            chunks_processed += 1

        except Exception as e:
            # Log error but continue processing other chunks
            print(f"Error processing chunk {i}: {e}")
            continue

    return chunks_processed


def process_multiple_documents(file_paths: List[str], db: VectorDB) -> dict[str, int]:
    """
    Process multiple document files.

    Args:
        file_paths: List of paths to document files
        db: VectorDB instance for storage

    Returns:
        Dictionary mapping file paths to number of chunks processed
    """
    results = {}
    for file_path in file_paths:
        try:
            chunks_count = process_document(file_path, db)
            results[file_path] = chunks_count
        except Exception as e:
            print(f"Failed to process {file_path}: {e}")
            results[file_path] = 0

    return results
