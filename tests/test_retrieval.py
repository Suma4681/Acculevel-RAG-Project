import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma


load_dotenv()


def get_embeddings():
    gemini_api_key = os.getenv("GEMINI_API_KEY")

    if not gemini_api_key:
        raise ValueError("Missing GEMINI_API_KEY in .env")

    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=gemini_api_key,
    )


def load_vector_store() -> Chroma:
    persist_directory = Path("vector_store")

    if not persist_directory.exists():
        raise FileNotFoundError("vector_store directory does not exist. Build it first.")

    embeddings = get_embeddings()

    vector_store = Chroma(
        persist_directory=str(persist_directory),
        embedding_function=embeddings,
    )

    print("Vector store loaded successfully")
    return vector_store


def test_retrieval(vector_store: Chroma, query: str, k: int = 3) -> None:
    print(f"\nTesting retrieval for query: {query}")

    results = vector_store.similarity_search(query, k=k)
    print(f"Documents retrieved: {len(results)}")

    for index, doc in enumerate(results, start=1):
        print(f"\n--- RETRIEVED DOCUMENT {index} PAGE CONTENT START ---")
        print(doc.page_content)
        print(f"--- RETRIEVED DOCUMENT {index} PAGE CONTENT END ---")

        print(f"\n--- RETRIEVED DOCUMENT {index} METADATA START ---")
        for key, value in doc.metadata.items():
            print(f"{key}: {value}")
        print(f"--- RETRIEVED DOCUMENT {index} METADATA END ---")


def main():
    try:
        vector_store = load_vector_store()
        test_retrieval(
            vector_store=vector_store,
            query="waterproofing jobs in Wisconsin",
            k=3,
        )
        print("\nRetrieval validation complete.")
    except Exception as error:
        print(f"Retrieval validation failed: {error}")


if __name__ == "__main__":
    main()