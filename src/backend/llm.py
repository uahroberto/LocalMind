"""
LLM client module for interacting with Ollama.

Provides functions for generating embeddings and text responses.
"""

from typing import List

import ollama

from src.config.settings import settings


def get_embedding(text: str) -> List[float]:
    """
    Generate embedding vector for the given text using Ollama.

    Args:
        text: Input text to embed

    Returns:
        List of floats representing the embedding vector

    Raises:
        RuntimeError: If embedding generation fails
    """
    try:
        client = ollama.Client(host=settings.OLLAMA_HOST)
        response = client.embeddings(
            model=settings.EMBEDDING_MODEL,
            prompt=text
        )
        return response["embedding"]
    except Exception as e:
        raise RuntimeError(f"Failed to generate embedding: {e}")


def generate_response(prompt: str, context: str) -> str:
    """
    Generate a response using Ollama LLM with the given context.

    Constructs a Spanish-language prompt instructing the model to answer
    based on provided context.

    Args:
        prompt: User's question
        context: Retrieved context from document search

    Returns:
        Generated response text

    Raises:
        RuntimeError: If response generation fails
    """
    system_prompt = (
        "Usa el siguiente contexto para responder a la pregunta. "
        "Si no sabes la respuesta basándote en el contexto, "
        "di claramente que no lo sabes.\n\n"
        f"Contexto:\n{context}\n\n"
        f"Pregunta: {prompt}\n\n"
        "Respuesta:"
    )

    try:
        client = ollama.Client(host=settings.OLLAMA_HOST)
        response = client.generate(
            model=settings.LLM_MODEL,
            prompt=system_prompt
        )
        return response["response"]
    except Exception as e:
        raise RuntimeError(f"Failed to generate response: {e}")


def stream_response(prompt: str, context: str):
    """
    Generate a streaming response using Ollama LLM.

    Args:
        prompt: User's question
        context: Retrieved context from document search

    Yields:
        Chunks of the generated response

    Raises:
        RuntimeError: If streaming fails
    """
    system_prompt = (
        "Usa el siguiente contexto para responder a la pregunta. "
        "Si no sabes la respuesta basándote en el contexto, "
        "di claramente que no lo sabes.\n\n"
        f"Contexto:\n{context}\n\n"
        f"Pregunta: {prompt}\n\n"
        "Respuesta:"
    )

    try:
        client = ollama.Client(host=settings.OLLAMA_HOST)
        stream = client.generate(
            model=settings.LLM_MODEL,
            prompt=system_prompt,
            stream=True
        )
        for chunk in stream:
            if "response" in chunk:
                yield chunk["response"]
    except Exception as e:
        raise RuntimeError(f"Failed to stream response: {e}")
