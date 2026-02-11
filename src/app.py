"""
LocalMind - Private RAG System Frontend.

Streamlit application for document ingestion and question answering.
"""

import os
import tempfile
from typing import List, Dict, Any

import streamlit as st

from src.backend.database import VectorDB
from src.backend.ingestion import process_document
from src.backend.llm import get_embedding, stream_response


# Page configuration
st.set_page_config(
    page_title="LocalMind - RAG Privado",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


def initialize_database() -> VectorDB:
    """Initialize database connection and schema."""
    try:
        db = VectorDB()
        db.init_db()
        return db
    except Exception as e:
        st.error(f"Error al conectar con la base de datos: {e}")
        st.stop()


def initialize_session_state() -> None:
    """Initialize Streamlit session state variables."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "db" not in st.session_state:
        st.session_state.db = initialize_database()


def render_sidebar() -> None:
    """Render sidebar with document upload functionality."""
    with st.sidebar:
        st.title("📚 Gestión de Documentos")
        st.markdown("---")

        # File uploader
        uploaded_file = st.file_uploader(
            "Subir documento",
            type=["pdf", "txt"],
            help="Sube archivos PDF o TXT para procesarlos"
        )

        # Process button
        if uploaded_file is not None:
            if st.button("🔄 Procesar Documento", use_container_width=True):
                process_uploaded_file(uploaded_file)

        st.markdown("---")
        st.markdown("""
        ### ℹ️ Instrucciones
        1. Sube un documento PDF o TXT
        2. Haz clic en "Procesar Documento"
        3. Espera a que se complete el procesamiento
        4. Haz preguntas sobre el contenido
        """)

        # Statistics
        if st.session_state.get("total_chunks", 0) > 0:
            st.markdown("---")
            st.markdown("### 📊 Estadísticas")
            st.metric("Fragmentos procesados", st.session_state.total_chunks)


def process_uploaded_file(uploaded_file: Any) -> None:
    """
    Process an uploaded file and store it in the database.

    Args:
        uploaded_file: Streamlit uploaded file object
    """
    with st.spinner("Procesando documento..."):
        try:
            # Save file temporarily
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=os.path.splitext(uploaded_file.name)[1]
            ) as tmp_file:
                tmp_file.write(uploaded_file.getvalue())
                tmp_path = tmp_file.name

            # Process document
            chunks_count = process_document(tmp_path, st.session_state.db)

            # Update statistics
            if "total_chunks" not in st.session_state:
                st.session_state.total_chunks = 0
            st.session_state.total_chunks += chunks_count

            # Clean up
            os.unlink(tmp_path)

            st.success(
                f"✅ Documento procesado exitosamente. "
                f"Se crearon {chunks_count} fragmentos."
            )

        except Exception as e:
            st.error(f"❌ Error al procesar el documento: {e}")


def render_chat_interface() -> None:
    """Render the main chat interface."""
    st.title("🧠 LocalMind - Asistente RAG Privado")
    st.markdown("Pregunta sobre tus documentos de forma privada y segura")
    st.markdown("---")

    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat input
    if prompt := st.chat_input("Escribe tu pregunta..."):
        # Add user message to history
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate and display assistant response
        with st.chat_message("assistant"):
            try:
                # Get query embedding
                query_embedding = get_embedding(prompt)

                # Search for similar documents
                similar_docs = st.session_state.db.search_similar(
                    query_embedding,
                    k=5
                )

                if not similar_docs:
                    response = (
                        "No encontré información relevante en los documentos. "
                        "Por favor, sube documentos relacionados con tu pregunta."
                    )
                    st.markdown(response)
                else:
                    # Prepare context from similar documents
                    context = "\n\n".join([doc[0] for doc in similar_docs])

                    # Stream the response
                    response_placeholder = st.empty()
                    full_response = ""

                    for chunk in stream_response(prompt, context):
                        full_response += chunk
                        response_placeholder.markdown(full_response + "▌")

                    response_placeholder.markdown(full_response)
                    response = full_response

            except Exception as e:
                response = f"Error al generar respuesta: {e}"
                st.error(response)

        # Add assistant response to history
        st.session_state.messages.append({"role": "assistant", "content": response})


def main() -> None:
    """Main application entry point."""
    # Initialize session state
    initialize_session_state()

    # Render sidebar
    render_sidebar()

    # Render main chat interface
    render_chat_interface()


if __name__ == "__main__":
    main()
