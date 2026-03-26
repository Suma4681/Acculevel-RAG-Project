import os
import time
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from langchain_core.documents import Document
from pathlib import Path
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma

load_dotenv()


def get_mongo_collection():
    mongo_uri = os.getenv("MONGO_URI")
    mongo_db = os.getenv("MONGO_DB")
    mongo_collection = os.getenv("MONGO_COLLECTION")

    if not mongo_uri or not mongo_db or not mongo_collection:
        raise ValueError("Missing MongoDB environment variables in .env")

    try:
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        db = client[mongo_db]
        collection = db[mongo_collection]
        print("MongoDB connection successful")
        return collection
    except PyMongoError as error:
        print(f"MongoDB connection failed: {error}")
        raise error
    except Exception as error:
        print(f"Unexpected MongoDB error: {error}")
        raise error


def fetch_records(collection) -> list[dict]:
    try:
        records = list(collection.find({}))
        print(f"Records fetched from MongoDB: {len(records)}")
        return records
    except Exception as error:
        print(f"Failed to fetch records: {error}")
        raise error


def safe_value(value):
    if value is None:
        return "None"
    return str(value)


def record_to_text(record: dict) -> str:
    text = f"""
Inspection ID: {safe_value(record.get("inspection_id"))}
UUID: {safe_value(record.get("uuid"))}
Reference: {safe_value(record.get("reference"))}
Created Date: {safe_value(record.get("created_date"))}
Customer Name: {safe_value(record.get("customer_name"))}
Phone: {safe_value(record.get("phone"))}
Email: {safe_value(record.get("email"))}
Client Address: {safe_value(record.get("client_address"))}
City: {safe_value(record.get("city"))}
State: {safe_value(record.get("state"))}
ZipCode: {safe_value(record.get("zipcode"))}
Franchise: {safe_value(record.get("franchise"))}
Job Price: {safe_value(record.get("job_price"))}
Job Type: {safe_value(record.get("job_type"))}
Lead Status: {safe_value(record.get("lead_status"))}
New Status: {safe_value(record.get("new_status"))}
Final Status: {safe_value(record.get("finalstatus"))}
Original Source: {safe_value(record.get("original_source"))}
Vendor: {safe_value(record.get("vendor"))}
PA: {safe_value(record.get("pa"))}
CXR: {safe_value(record.get("cxr"))}
Lost Job: {safe_value(record.get("lost_job"))}
CXR Cancellation Reason: {safe_value(record.get("cxr_cancellation_reason"))}
Service Cancellation Reason: {safe_value(record.get("service_cancellation_reason"))}
Unified Cancellation Reason: {safe_value(record.get("unified_cancellation_reason"))}
""".strip()

    return text


def record_to_metadata(record: dict) -> dict:
    metadata = {
        "inspection_id": safe_value(record.get("inspection_id")),
        "uuid": safe_value(record.get("uuid")),
        "reference": safe_value(record.get("reference")),
        "customer_name": safe_value(record.get("customer_name")),
        "city": safe_value(record.get("city")),
        "state": safe_value(record.get("state")),
        "franchise": safe_value(record.get("franchise")),
        "job_type": safe_value(record.get("job_type")),
        "finalstatus": safe_value(record.get("finalstatus")),
        "original_source": safe_value(record.get("original_source")),
    }
    return metadata


def record_to_document(record: dict) -> Document:
    text = record_to_text(record)
    metadata = record_to_metadata(record)

    return Document(
        page_content=text,
        metadata=metadata
    )


def build_documents(records: list[dict]) -> list[Document]:
    documents = [record_to_document(record) for record in records]
    print(f"LangChain documents created: {len(documents)}")
    return documents


def print_sample_document(documents: list[Document]) -> None:
    if not documents:
        print("No LangChain documents available")
        return

    sample_document = documents[0]

    print("\n--- SAMPLE DOCUMENT PAGE CONTENT START ---")
    print(sample_document.page_content)
    print("--- SAMPLE DOCUMENT PAGE CONTENT END ---\n")

    print("--- SAMPLE DOCUMENT METADATA START ---")
    for key, value in sample_document.metadata.items():
        print(f"{key}: {value}")
    print("--- SAMPLE DOCUMENT METADATA END ---\n")




def build_chroma_vector_store(documents: list[Document]) -> None:
    gemini_api_key = os.getenv("GEMINI_API_KEY")

    if not gemini_api_key:
        raise ValueError("Missing GEMINI_API_KEY in .env")

    persist_directory = Path("vector_store")
    persist_directory.mkdir(exist_ok=True)

    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=gemini_api_key,
    )

    batch_size = 100
    vector_store = None

    for start_index in range(0, len(documents), batch_size):
        end_index = start_index + batch_size
        batch = documents[start_index:end_index]

        print(f"Processing batch {start_index} to {end_index - 1}")

        try:
            if vector_store is None:
                vector_store = Chroma.from_documents(
                    documents=batch,
                    embedding=embeddings,
                    persist_directory=str(persist_directory),
                )
            else:
                vector_store.add_documents(batch)

            print(f"Batch inserted successfully: {len(batch)} documents")

            time.sleep(5)

        except Exception as error:
            print(f"Batch failed for range {start_index} to {end_index - 1}: {error}")
            raise error

    print(f"Vector store created successfully at: {persist_directory}")
def main():
    try:
        collection = get_mongo_collection()
        records = fetch_records(collection)
        documents = build_documents(records)
        print_sample_document(documents)
        build_chroma_vector_store(documents)
        print("Part 5 complete.")
    except Exception as error:
        print(f"Build process failed: {error}")


if __name__ == "__main__":
    main()