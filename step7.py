import json

# Load chunks
with open("chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

print(f"Loaded {len(chunks)} chunks\n")

# Build symbol index: name → list of chunk indices
symbol_index = {}
for idx, chunk in enumerate(chunks):
    name = chunk["name"]
    
    # Store full name (UserService.authenticate)
    symbol_index.setdefault(name, []).append(idx)
    
    # Also store short name for methods (authenticate → same chunk)
    if "." in name:
        short = name.split(".")[-1]
        symbol_index.setdefault(short, []).append(idx)

print(f"Built symbol index with {len(symbol_index)} unique symbols\n")
print("Symbols:", list(symbol_index.keys()))
print()


def symbol_search(query):
    """Find chunks whose name exactly matches a symbol in the query."""
    query_lower = query.lower()
    matches = []
    
    for symbol, indices in symbol_index.items():
        # Check if the symbol appears as a word in the query
        if symbol.lower() in query_lower.split():
            for idx in indices:
                matches.append(chunks[idx])
    
    return matches


# Test queries
queries = [
    "where is login defined",
    "show me UserService",
    "what does authenticate do",
    "how does start_app work",
    "explain the calculator",
]

for q in queries:
    print(f"=== Query: '{q}' ===")
    results = symbol_search(q)
    if not results:
        print("  No exact symbol matches")
    else:
        for chunk in results:
            print(f"  ✓ [{chunk['type']}] {chunk['name']} in {chunk['file']}")
    print()