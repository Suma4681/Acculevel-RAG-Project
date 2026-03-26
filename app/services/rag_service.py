import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from pymongo import MongoClient
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
import google.generativeai as genai


load_dotenv()


STATE_NORMALIZATION = {
    "wi": "wisconsin",
    "wisconsin": "wisconsin",
    "wi.": "wisconsin",

    "il": "illinois",
    "illinois": "illinois",
    "ill": "illinois",

    "in": "indiana",
    "indiana": "indiana",

    "mi": "michigan",
    "michigan": "michigan",

    "mo": "missouri",
    "missouri": "missouri",
    "mo.": "missouri",

    "oh": "ohio",
    "ohio": "ohio",

    "va": "virginia",
    "virginia": "virginia",
    "va.": "virginia",

    "wv": "west virginia",
    "west virginia": "west virginia",

    "pa": "pennsylvania",
    "pennsylvania": "pennsylvania",

    "ky": "kentucky",
    "kentucky": "kentucky",

    "ia": "iowa",
    "iowa": "iowa",

    "mn": "minnesota",
    "minnesota": "minnesota",

    "ms": "mississippi",
    "mississippi": "mississippi",

    "tx": "texas",
    "texas": "texas",

    "tn": "tennessee",
    "tennessee": "tennessee",

    "ar": "arkansas",
    "arkansas": "arkansas",

    "ok": "oklahoma",
    "oklahoma": "oklahoma",

    "ne": "nebraska",
    "nebraska": "nebraska",

    "ks": "kansas",
    "kansas": "kansas",

    "md": "maryland",
    "maryland": "maryland",
}


KNOWN_FRANCHISES = [
    "cia", "cin", "cky", "cmi", "coh", "cwi", "eky",
    "nil", "nwmo", "pa", "semo", "southernil", "swmo", "va",
]


KNOWN_JOB_TYPES = {
    "waterproofing": "Waterproofing",
    "structure repair": "Structure repair",
    "foundation repair": "Structure repair",
    "slabjacking": "Slabjacking",
    "egress windows": "Egress Windows",
    "commercial jobs": "Commercial Jobs",
}


KNOWN_SOURCE_KEYWORDS = [
    "home solutions",
    "modernize",
    "stone canyon ai",
    "acculevel website",
    "acculevel social media",
    "website",
    "phone call",
    "self gen",
    "lead lab",
    "leads forward",
    "home advisor",
    "buyerlink",
    "google",
    "google lsa",
    "camp_ppc",
    "camp ppc",
    "oishan",
    "vize",
]


STATUS_MAPPING = {
    "converted": "Converted Job",
    "converted job": "Converted Job",
    "cancelled": "Canceled",
    "canceled": "Canceled",
    "cancel": "Canceled",
    "ran": "Ran",
    "unran": "Unran",
}


def get_mongo_collection():
    mongo_uri = os.getenv("MONGO_URI")
    mongo_db = os.getenv("MONGO_DB")
    mongo_collection = os.getenv("MONGO_COLLECTION")

    if not mongo_uri or not mongo_db or not mongo_collection:
        raise ValueError("Missing MongoDB environment variables in .env")

    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    db = client[mongo_db]
    return db[mongo_collection]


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

    return Chroma(
        persist_directory=str(persist_directory),
        embedding_function=embeddings,
    )


def safe_value(value: Any) -> str:
    if value is None:
        return "None"
    return str(value)


def mongo_record_to_context(record: dict) -> str:
    return f"""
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
Original Source: {safe_value(record.get("original_source"))}
Vendor: {safe_value(record.get("vendor"))}
Job Price: {safe_value(record.get("job_price"))}
Lost Job: {safe_value(record.get("lost_job"))}
New Status: {safe_value(record.get("new_status"))}
Final Status: {safe_value(record.get("finalstatus"))}
Lead Status: {safe_value(record.get("lead_status"))}
CXR Cancellation Reason: {safe_value(record.get("cxr_cancellation_reason"))}
Unified Cancellation Reason: {safe_value(record.get("unified_cancellation_reason"))}
CXR: {safe_value(record.get("cxr"))}
Service Cancellation Reason: {safe_value(record.get("service_cancellation_reason"))}
Job Type: {safe_value(record.get("job_type"))}
PA: {safe_value(record.get("pa"))}
""".strip()


def normalize_state_query(question: str) -> list[str]:
    question_lower = question.lower()
    matched_states = []

    for raw_value, canonical_value in STATE_NORMALIZATION.items():
        if raw_value in question_lower:
            matched_states.append(canonical_value)

    return list(set(matched_states))


def extract_possible_inspection_id(question: str) -> str | None:
    patterns = [
        r"inspection\s+([a-zA-Z0-9]{6,10})",
        r"uuid\s+([a-zA-Z0-9]{6,10})",
        r"id\s+([a-zA-Z0-9]{6,10})",
    ]

    for pattern in patterns:
        match = re.search(pattern, question, re.IGNORECASE)
        if match:
            return match.group(1).upper()

    fallback = re.search(r"\b[a-zA-Z0-9]{6,10}\b", question)
    if fallback:
        return fallback.group(0).upper()

    return None


def extract_possible_customer_name(question: str) -> str | None:
    patterns = [
        r"inspection for ([a-zA-Z]+(?:\s+[a-zA-Z]+)+)",
        r"about ([a-zA-Z]+(?:\s+[a-zA-Z]+)+)",
        r"for customer ([a-zA-Z]+(?:\s+[a-zA-Z]+)+)",
        r"customer ([a-zA-Z]+(?:\s+[a-zA-Z]+)+)",
    ]

    question_clean = question.strip()

    for pattern in patterns:
        match = re.search(pattern, question_clean, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip()
            candidate = re.sub(r"\?$", "", candidate).strip()
            return candidate

    return None


def extract_possible_franchise(question: str) -> str | None:
    question_lower = question.lower()

    for franchise in KNOWN_FRANCHISES:
        if franchise in question_lower:
            return franchise.upper()

    return None


def extract_possible_job_type(question: str) -> str | None:
    question_lower = question.lower()

    for key, value in KNOWN_JOB_TYPES.items():
        if key in question_lower:
            return value

    return None


def extract_possible_source(question: str) -> str | None:
    question_lower = question.lower()

    for source in KNOWN_SOURCE_KEYWORDS:
        if source in question_lower:
            return source

    return None


def extract_possible_status(question: str) -> str | None:
    question_lower = question.lower()

    for key, value in STATUS_MAPPING.items():
        if key in question_lower:
            return value

    return None


def get_inspection_records(inspection_id: str, limit: int = 5) -> list[dict]:
    collection = get_mongo_collection()

    return list(
        collection.find(
            {
                "$or": [
                    {
                        "inspection_id": {
                            "$regex": f"^{re.escape(inspection_id)}$",
                            "$options": "i",
                        }
                    },
                    {
                        "uuid": {
                            "$regex": f"^{re.escape(inspection_id)}$",
                            "$options": "i",
                        }
                    },
                ]
            }
        ).limit(limit)
    )


def get_customer_records(customer_name: str, limit: int = 10) -> list[dict]:
    collection = get_mongo_collection()

    results = list(
        collection.find(
            {
                "customer_name": {
                    "$regex": f"^{re.escape(customer_name)}$",
                    "$options": "i",
                }
            }
        ).limit(limit)
    )

    return results


def exact_mongo_retrieval(question: str, limit: int = 10) -> list[dict]:
    collection = get_mongo_collection()
    query_conditions = []

    customer = extract_possible_customer_name(question)
    if customer:
        query_conditions.append({
            "customer_name": {"$regex": re.escape(customer), "$options": "i"}
        })

    franchise = extract_possible_franchise(question)
    if franchise:
        query_conditions.append({
            "franchise": {"$regex": f"^{re.escape(franchise)}$", "$options": "i"}
        })

    source = extract_possible_source(question)
    if source:
        query_conditions.append({
            "original_source": {"$regex": re.escape(source), "$options": "i"}
        })

    job_type = extract_possible_job_type(question)
    if job_type:
        query_conditions.append({
            "job_type": {"$regex": re.escape(job_type), "$options": "i"}
        })

    status = extract_possible_status(question)
    if status:
        if status.lower() == "canceled":
            query_conditions.append({
                "$or": [
                    {"finalstatus": {"$regex": "cancel", "$options": "i"}},
                    {"new_status": {"$regex": "cancel", "$options": "i"}},
                    {"lost_job": 1},
                ]
            })
        else:
            query_conditions.append({
                "finalstatus": {"$regex": re.escape(status), "$options": "i"}
            })

    states = normalize_state_query(question)
    if states:
        state_conditions = []

        for normalized_state in states:
            for raw_value, canonical_value in STATE_NORMALIZATION.items():
                if canonical_value == normalized_state:
                    state_conditions.append({
                        "state": {"$regex": f"^{re.escape(raw_value)}$", "$options": "i"}
                    })

        if state_conditions:
            query_conditions.append({"$or": state_conditions})

    if not query_conditions:
        return []

    mongo_query = {"$and": query_conditions}
    return list(collection.find(mongo_query).limit(limit))


def semantic_retrieval(question: str, k: int = 5):
    vector_store = load_vector_store()
    return vector_store.similarity_search(question, k=k)


def convert_semantic_docs_to_records(docs) -> list[dict]:
    records = []

    for doc in docs:
        records.append({
            "inspection_id": doc.metadata.get("inspection_id"),
            "uuid": doc.metadata.get("uuid"),
            "reference": doc.metadata.get("reference"),
            "customer_name": doc.metadata.get("customer_name"),
            "city": doc.metadata.get("city"),
            "state": doc.metadata.get("state"),
            "franchise": doc.metadata.get("franchise"),
            "job_type": doc.metadata.get("job_type"),
            "finalstatus": doc.metadata.get("finalstatus"),
            "original_source": doc.metadata.get("original_source"),
            "context_text": doc.page_content,
        })

    return records


def combine_results(
    exact_records: list[dict],
    semantic_records: list[dict],
    max_results: int = 5,
) -> list[dict]:
    combined = []
    seen_ids = set()

    for record in exact_records + semantic_records:
        inspection_id = record.get("inspection_id")
        key = (
            inspection_id
            if inspection_id
            else f"{record.get('uuid')}::{record.get('reference')}::{record.get('customer_name')}"
        )

        if key not in seen_ids:
            combined.append(record)
            seen_ids.add(key)

        if len(combined) >= max_results:
            break

    return combined


def format_context(records: list[dict]) -> str:
    context_blocks = []

    for index, record in enumerate(records, start=1):
        full_record_text = record.get("context_text") or mongo_record_to_context(record)

        block = f"""
Document {index}
Inspection ID: {safe_value(record.get("inspection_id"))}
UUID: {safe_value(record.get("uuid"))}
Reference: {safe_value(record.get("reference"))}
Customer Name: {safe_value(record.get("customer_name"))}
City: {safe_value(record.get("city"))}
State: {safe_value(record.get("state"))}
Franchise: {safe_value(record.get("franchise"))}
Job Type: {safe_value(record.get("job_type"))}
Final Status: {safe_value(record.get("finalstatus"))}
Original Source: {safe_value(record.get("original_source"))}

Full Record:
{full_record_text}
""".strip()

        context_blocks.append(block)

    return "\n\n".join(context_blocks)


def parse_inspection_ids_from_response(response_text: str) -> list[str]:
    lines = response_text.splitlines()
    capture = False
    collected = []

    for line in lines:
        if line.strip().lower().startswith("inspection ids"):
            capture = True
            remainder = line.split(":", 1)
            if len(remainder) > 1:
                collected.append(remainder[1].strip())
            continue

        if capture and line.strip():
            collected.append(line.strip())

    raw_text = " ".join(collected)
    return [item.strip() for item in raw_text.split(",") if item.strip()]


def generate_grounded_answer(question: str, records: list[dict]) -> dict:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if not gemini_api_key:
        raise ValueError("Missing GEMINI_API_KEY in .env")

    genai.configure(api_key=gemini_api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")

    context = format_context(records)

    prompt = f"""
You are answering questions about inspection data.

Rules:
- Use ONLY the retrieved records below
- Do NOT make up facts
- Do NOT make up inspection IDs
- If no matching records are found, say: No matching records found
- Keep the answer clear, concise, and organized
- For multiple results, format the answer as bullet points
- For each result, include available values for: Customer Name, City, State, Job Type, Final Status
- If a value is missing or None, omit it
- Do NOT include Inspection IDs inside the answer bullets
- Put inspection IDs only in the Inspection IDs section

Return your response in exactly this format:

Answer:
<organized grounded answer>

Inspection IDs:
<comma-separated inspection IDs>

Question:
{question}

Retrieved Records:
{context}
""".strip()

    response = model.generate_content(prompt)
    response_text = response.text.strip()

    answer_section = response_text
    if "Inspection IDs:" in response_text:
        answer_section = response_text.split("Inspection IDs:")[0].strip()

    if answer_section.lower().startswith("answer:"):
        answer_section = answer_section.split(":", 1)[1].strip()

    inspection_ids = parse_inspection_ids_from_response(response_text)

    return {
        "answer": answer_section,
        "inspection_ids": inspection_ids,
        "raw_response": response_text,
    }


def answer_question(question: str) -> dict:
    inspection_id = extract_possible_inspection_id(question)

    if inspection_id:
        inspection_records = get_inspection_records(inspection_id, limit=5)

        if inspection_records:
            result = generate_grounded_answer(question, inspection_records)

            return {
                "question": question,
                "answer": result["answer"],
                "inspection_ids": result["inspection_ids"],
                "retrieved_records": inspection_records,
            }

    customer_name = extract_possible_customer_name(question)

    if customer_name:
        customer_records = get_customer_records(customer_name, limit=5)

        if customer_records:
            result = generate_grounded_answer(question, customer_records)

            return {
                "question": question,
                "answer": result["answer"],
                "inspection_ids": result["inspection_ids"],
                "retrieved_records": customer_records,
            }

    exact_records = exact_mongo_retrieval(question, limit=10)
    semantic_docs = semantic_retrieval(question, k=5)
    semantic_records = convert_semantic_docs_to_records(semantic_docs)

    combined_records = combine_results(
        exact_records=exact_records,
        semantic_records=semantic_records,
        max_results=5,
    )

    result = generate_grounded_answer(question, combined_records)

    return {
        "question": question,
        "answer": result["answer"],
        "inspection_ids": result["inspection_ids"],
        "retrieved_records": combined_records,
    }