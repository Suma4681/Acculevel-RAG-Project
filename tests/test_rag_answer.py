from app.services.rag_service import answer_question


def main():
    questions = [
    "tell me about inspection 29N736",
    "what is the status of uuid 0086CA",
    "inspection for noel nettey",
    "inspection for Noel Nettey?",
    "show me jobs from franchise NIL",
    "show me jobs from franchise southernil",
    "show me jobs from franchise SWMO in Missouri",
    "show converted jobs from franchise CWI in Wisconsin",
    "show converted jobs from franchise CWI in WI",
    "show structure repair jobs in Michigan",
    "show structure repair jobs in MI",
    "show waterproofing jobs in Wisconsin",
    "show waterproofing jobs in WI",
    "show canceled jobs from Home Solutions",
    "show cancelled jobs from Home Solutions",
    "show converted jobs from Home Solutions",
    "show jobs from Home Solutions in Wisconsin",
    "show jobs from Modernize in Missouri",
    "show ran jobs from franchise SEMO",
    "show unran jobs from franchise SEMO",
    "show slabjacking jobs from franchise CWI",
    "show waterproofing jobs from franchise NIL in Indiana",
    "what inspections came from Acculevel Website",
    "what inspections came from Google LSA",
    "what inspections came from Leads Forward",
    "what inspections came from phone call website",
    "what kinds of jobs are common in Wisconsin",
    "what patterns do you see in canceled jobs",
    "which jobs are related to waterproofing",
    "show converted waterproofing jobs from Home Solutions in Wisconsin",
    "show canceled jobs from Modernize in Missouri",
    "show converted jobs from Home Solutions in Illinois",
    "show converted jobs from Home Solutions in IL",
    "show jobs for customer Abigail Oswald",
    "show jobs for customer Gregory Sherk",
    "show jobs for customer Danilo Kayanan Jr",
    "show me the inspection for Robert Simmons",
    "show jobs from franchise PA in Pennsylvania",
    "show jobs from franchise VA in Virginia",
    "show jobs from franchise CWI in Minnesota",
]

    for question in questions:
        print("\n==============================")
        print(f"QUESTION: {question}")

        result = answer_question(question)

        print("\nANSWER:")
        print(result["answer"])

        print("\nINSPECTION IDS:")
        print(result["inspection_ids"])

        print("\nRETRIEVED RECORD COUNT:")
        print(len(result["retrieved_records"]))
        print("==============================\n")


if __name__ == "__main__":
    main()