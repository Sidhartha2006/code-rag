import json

with open("chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

print(f"Loaded {len(chunks)} chunks\n")


def keyword_search(query, chunks):
    """Simple keyword search: count how many query words appear in each chunk."""
    query_words = query.lower().split()
    scored = []

    for chunk in chunks:
        text = (chunk["name"] + " " + chunk["content"]).lower()
        score = 0
        for word in query_words:
            if word in text:
                score += 1
        if score > 0:
            scored.append((score, chunk))

    scored.sort(key=lambda x: -x[0])
    return scored


queries = [
    "login",
    "authenticate user",
    "start the app",
    "UserService",
]

for q in queries:
    print(f"\n=== Query: '{q}' ===")
    results = keyword_search(q, chunks)
    if not results:
        print("  No matches")
        continue
    for score, chunk in results[:3]:
        print(f"  Score {score}: [{chunk['type']}] {chunk['name']} in {chunk['file']}")