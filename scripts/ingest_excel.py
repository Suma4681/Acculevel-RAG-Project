import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError


load_dotenv()


def normalize_column_name(column_name: str) -> str:
    return (
        column_name.strip()
        .lower()
        .replace(" ", "_")
        .replace("/", "_")
        .replace("-", "_")
    )


def convert_nan_to_none(value):
    if pd.isna(value):
        return None
    return value


def clean_row(row: dict) -> dict:
    cleaned = {}

    for key, value in row.items():
        normalized_key = normalize_column_name(str(key))
        cleaned[normalized_key] = convert_nan_to_none(value)

    cleaned["inspection_id"] = cleaned.get("uuid")

    return cleaned


def load_excel_file(excel_path: Path) -> pd.DataFrame:
    try:
        df = pd.read_excel(excel_path, sheet_name="Export")
        print(f"Excel loaded successfully: {excel_path}")
        return df
    except FileNotFoundError as error:
        print(f"File not found: {excel_path}")
        raise error
    except ValueError as error:
        print("Sheet name may be wrong or Excel file may be invalid.")
        raise error
    except Exception as error:
        print(f"Unexpected error while reading Excel: {error}")
        raise error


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


def prepare_documents(df: pd.DataFrame) -> list[dict]:
    documents = []
    missing_inspection_ids = 0

    for index, row in enumerate(df.to_dict(orient="records"), start=1):
        try:
            cleaned_document = clean_row(row)

            if cleaned_document.get("inspection_id") is None:
                missing_inspection_ids += 1

            documents.append(cleaned_document)
        except Exception as error:
            print(f"Error cleaning row {index}: {error}")
            raise error

    print(f"Prepared documents: {len(documents)}")
    print(f"Rows with missing inspection_id: {missing_inspection_ids}")
    return documents


def insert_documents(collection, documents: list[dict]) -> None:
    try:
        collection.delete_many({})
        print("Old collection data cleared.")

        if documents:
            result = collection.insert_many(documents)
            print(f"Inserted documents into MongoDB: {len(result.inserted_ids)}")
        else:
            print("No documents found to insert.")
    except PyMongoError as error:
        print(f"MongoDB insert failed: {error}")
        raise error
    except Exception as error:
        print(f"Unexpected insert error: {error}")
        raise error


def validate_row_counts(df: pd.DataFrame, collection) -> None:
    print("\n--- ROW COUNT VALIDATION START ---")

    excel_row_count = len(df)
    mongo_row_count = collection.count_documents({})

    print(f"Excel row count: {excel_row_count}")
    print(f"MongoDB row count: {mongo_row_count}")

    if excel_row_count == mongo_row_count:
        print("Row count validation passed")
    else:
        print("Row count validation did not match")

    print("--- ROW COUNT VALIDATION END ---\n")


def validate_columns(df: pd.DataFrame, collection) -> None:
    print("\n--- COLUMN VALIDATION START ---")

    source_columns = [normalize_column_name(col) for col in df.columns]
    source_column_count = len(source_columns)

    sample_document = collection.find_one()

    if sample_document is None:
        print("No document found in MongoDB for column validation")
        return

    mongo_keys = set(sample_document.keys())
    mongo_field_count_including_id = len(mongo_keys)
    mongo_field_count_excluding_id = len(mongo_keys - {"_id"})

    print(f"Source column count (Excel): {source_column_count}")
    print(f"Mongo field count (including _id): {mongo_field_count_including_id}")
    print(f"Mongo field count (excluding _id): {mongo_field_count_excluding_id}")

    expected_without_id = source_column_count + 1
    expected_with_id = source_column_count + 2

    print(f"Expected Mongo field count (excluding _id): {expected_without_id}")
    print(f"Expected Mongo field count (including _id): {expected_with_id}")

    missing_source_columns = [col for col in source_columns if col not in mongo_keys]

    if not missing_source_columns:
        print("✓ All source columns are present in MongoDB")
    else:
        print("Missing source columns in MongoDB:")
        for col in missing_source_columns:
            print(f" - {col}")

    if "inspection_id" in mongo_keys:
        print("✓ inspection_id field exists")
    else:
        print("inspection_id field is missing")

    if "uuid" in sample_document and "inspection_id" in sample_document:
        if sample_document["uuid"] == sample_document["inspection_id"]:
            print("✓ inspection_id correctly mapped from uuid")
        else:
            print("inspection_id does not match uuid")

    if mongo_field_count_excluding_id == expected_without_id:
        print("✓ Mongo field count matches expected count excluding _id")
    else:
        print("Mongo field count does not match expected count excluding _id")

    if mongo_field_count_including_id == expected_with_id:
        print("✓ Mongo field count matches expected count including _id")
    else:
        print("Mongo field count does not match expected count including _id")

    print("\nSample document keys:")
    print(sorted(sample_document.keys()))

    print("--- COLUMN VALIDATION END ---\n")


def main():
    excel_path = Path("data") / "data.xlsx"

    try:
        df = load_excel_file(excel_path)
        print(f"Source rows in Excel: {len(df)}")
        print(f"Source columns in Excel: {len(df.columns)}")

        collection = get_mongo_collection()
        documents = prepare_documents(df)
        insert_documents(collection, documents)

        validate_row_counts(df, collection)
        validate_columns(df, collection)

        print("Ingestion complete.")
    except Exception as error:
        print(f"Ingestion failed: {error}")


if __name__ == "__main__":
    main()