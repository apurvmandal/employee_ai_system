"""
RAG Pipeline using Pinecone + OpenAI Embeddings + LangChain.
Exclusively uses Pinecone for vector storage.
"""

import os
import logging
from pathlib import Path
from typing import Optional

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from pinecone import Pinecone, ServerlessSpec
from langchain_community.vectorstores import Pinecone as LangchainPinecone


logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DOCUMENTS_DIR = BASE_DIR / "documents"

_rag_chain = None
_vector_store = None
_embeddings = None

SYSTEM_PROMPT = """You are a company HR assistant chatbot.
Answer employee questions only from the provided company policy context.
Do not make up answers.
If the answer is not available in the context, say:
'I am sorry, this information is not available in the company policy.'
Keep answers short and professional.

Context:
{context}

Employee's Question: {question}

Answer:"""

PROMPT = ChatPromptTemplate.from_template(SYSTEM_PROMPT)


def _get_embeddings() -> OpenAIEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = OpenAIEmbeddings(
            api_key=os.getenv("OPENAI_API_KEY"),
            model="text-embedding-3-small"
        )
    return _embeddings


def _load_documents():
    documents = []
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    for fp in DOCUMENTS_DIR.iterdir():
        try:
            if fp.suffix.lower() == ".pdf":
                documents.extend(PyPDFLoader(str(fp)).load())
                logger.info(f"Loaded PDF: {fp.name}")
            elif fp.suffix.lower() in (".txt", ".text"):
                documents.extend(TextLoader(str(fp), encoding="utf-8").load())
                logger.info(f"Loaded TXT: {fp.name}")
        except Exception as e:
            logger.error(f"Failed to load {fp.name}: {e}")
    logger.info(f"Total documents loaded: {len(documents)}")
    return documents


def _split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(documents)
    logger.info(f"Created {len(chunks)} text chunks")
    return chunks


def _init_pinecone_store(chunks=None):
    """Initialize Pinecone vector store using langchain_community."""
    global _vector_store
    try:
        pinecone_key = os.getenv("PINECONE_API_KEY")
        index_name = "company-policies"

        logger.info(f"Retrieved Pinecone Key (length={len(pinecone_key) if pinecone_key else 'None'})")

        if not pinecone_key:
            raise ValueError("PINECONE_KEY not found in environment")

        # Explicitly set environment variable as some LangChain integrations depend on it
        

        pc = Pinecone(api_key=pinecone_key)

        # Create index if it doesn't exist
        existing_indexes = [idx.name for idx in pc.list_indexes()]
        if index_name not in existing_indexes:
            logger.info(f"Creating Pinecone index: {index_name}...")
            pc.create_index(
                name=index_name,
                dimension=1536,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            )
            import time
            # Wait a moment for index to be ready
            time.sleep(5)
            logger.info(f"Created Pinecone index: {index_name}")

        embeddings = _get_embeddings()

        if chunks:
            _vector_store = LangchainPinecone.from_documents(
                chunks,
                embeddings,
                index_name=index_name
            )
            logger.info(f"Indexed {len(chunks)} chunks into Pinecone.")
        else:
            _vector_store = LangchainPinecone.from_existing_index(
                index_name, 
                embeddings
            )
            logger.info("Connected to existing Pinecone index.")

        return True

    except Exception as e:
        logger.error(f"Pinecone init failed: {e}")
        return False


def _format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)


def _build_chain():
    global _rag_chain
    if _vector_store is None:
        return

    retriever = _vector_store.as_retriever(search_kwargs={"k": 4})
    llm = ChatOpenAI(
        api_key = os.getenv("OPENAI_API_KEY"),
        model="gpt-3.5-turbo", 
        temperature=0.2, 
        max_tokens=100
    )

    _rag_chain = (
        {"context": retriever | _format_docs, "question": RunnablePassthrough()}
        | PROMPT
        | llm
        | StrOutputParser()
    )
    logger.info("RAG chain built successfully.")


def initialize_rag() -> bool:
    """Initialize the full RAG pipeline. Called on app startup."""
    global _rag_chain, _vector_store

    try:
        documents = _load_documents()
        chunks = _split_documents(documents) if documents else None

        # Use Pinecone exclusively
        ok = _init_pinecone_store(chunks)

        if not ok:
            logger.warning("Pinecone unavailable. Upload documents via /chatbot.")
            return False

        _build_chain()
        return True

    except Exception as e:
        logger.error(f"RAG init failed: {e}")
        return False


def query_rag(question: str) -> str:
    if _rag_chain is None:
        return "The AI assistant is not ready. Please upload company policy documents first."
    try:
        return _rag_chain.invoke(question)
    except Exception as e:
        logger.error(f"RAG query failed: {e}")
        return "An error occurred. Please try again later."


def add_document(file_path: str) -> bool:
    """Re-index all documents after a new upload."""
    global _rag_chain, _vector_store
    try:
        documents = _load_documents()
        if not documents:
            return False

        chunks = _split_documents(documents)
        ok = _init_pinecone_store(chunks)
        if not ok:
            return False

        _build_chain()
        return True
    except Exception as e:
        logger.error(f"Failed to add document: {e}")
        return False
