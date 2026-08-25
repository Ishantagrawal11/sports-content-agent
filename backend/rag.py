import os

import chromadb
from google import genai
from dotenv import load_dotenv


# =========================================================
# ENVIRONMENT
# =========================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")


# =========================================================
# GEMINI CLIENT
# =========================================================

gemini_client = genai.Client(
    api_key=GEMINI_API_KEY
)


# =========================================================
# CHROMADB
# =========================================================

chroma_client = chromadb.PersistentClient(
    path="./chroma_db"
)


collection = chroma_client.get_or_create_collection(
    name="sports_knowledge"
)


# =========================================================
# ADD DOCUMENTS
# =========================================================

def add_documents(documents):
    """
    Add sports knowledge documents to ChromaDB.
    """

    if not documents:
        return

    ids = []
    texts = []
    metadatas = []

    for index, document in enumerate(documents):

        text = document.get(
            "content",
            ""
        ).strip()

        if not text:
            continue

        url = document.get(
            "url",
            ""
        )

        title = document.get(
            "title",
            "Sports Source"
        )

        document_id = (
            f"sports_{abs(hash(url + text))}"
        )

        ids.append(document_id)
        texts.append(text)

        metadatas.append(
            {
                "title": title,
                "url": url
            }
        )

    if not texts:
        return

    collection.upsert(
        ids=ids,
        documents=texts,
        metadatas=metadatas
    )


# =========================================================
# RETRIEVE DOCUMENTS
# =========================================================

def retrieve_documents(
    query,
    n_results=5
):
    """
    Retrieve the most relevant sports
    documents from ChromaDB.
    """

    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[query],
        n_results=min(
            n_results,
            collection.count()
        )
    )

    documents = results.get(
        "documents",
        [[]]
    )[0]

    metadatas = results.get(
        "metadatas",
        [[]]
    )[0]

    retrieved = []

    for document, metadata in zip(
        documents,
        metadatas
    ):

        retrieved.append(
            {
                "content": document,
                "title": metadata.get(
                    "title",
                    "Sports Source"
                ),
                "url": metadata.get(
                    "url",
                    ""
                )
            }
        )

    return retrieved


# =========================================================
# BUILD RAG CONTEXT
# =========================================================

def build_rag_context(
    query,
    n_results=5
):
    """
    Retrieve relevant documents and convert
    them into context for the LLM.
    """

    documents = retrieve_documents(
        query,
        n_results
    )

    if not documents:
        return "", []

    context = ""

    for index, document in enumerate(
        documents,
        start=1
    ):

        context += f"""
SOURCE {index}

TITLE:
{document["title"]}

URL:
{document["url"]}

CONTENT:
{document["content"]}

----------------------------------------
"""

    return context, documents


# =========================================================
# RAG STATUS
# =========================================================

def rag_status():

    return {
        "collection": "sports_knowledge",
        "documents": collection.count()
    }