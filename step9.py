def rewrite_query(query):
    """Clean up a raw query. No LLM yet, just simple rules."""
    # Lowercase
    q = query.lower().strip()
    
    # Remove punctuation
    q = q.replace("?", "").replace("!", "").replace(".", "")
    
    # Remove common filler words
    stopwords = {"where", "is", "the", "a", "an", "how", "does", "do",
                 "what", "why", "can", "you", "tell", "me", "about",
                 "show", "find", "explain"}
    
    words = q.split()
    cleaned = [w for w in words if w not in stopwords]
    
    return " ".join(cleaned) if cleaned else q


# Test
queries = [
    "Where is login defined?",
    "How does authentication work?",
    "Can you show me UserService?",
    "What does authenticate do?",
    "login",
]

for q in queries:
    print(f"Original: {q}")
    print(f"Rewritten: {rewrite_query(q)}")
    print()def rewrite_query(query):
    """Clean up a raw query. No LLM yet, just simple rules."""
    # Lowercase
    q = query.lower().strip()
    
    # Remove punctuation
    q = q.replace("?", "").replace("!", "").replace(".", "")
    
    # Remove common filler words
    stopwords = {"where", "is", "the", "a", "an", "how", "does", "do",
                 "what", "why", "can", "you", "tell", "me", "about",
                 "show", "find", "explain"}
    
    words = q.split()
    cleaned = [w for w in words if w not in stopwords]
    
    return " ".join(cleaned) if cleaned else q


# Test
queries = [
    "Where is login defined?",
    "How does authentication work?",
    "Can you show me UserService?",
    "What does authenticate do?",
    "login",
]

for q in queries:
    print(f"Original: {q}")
    print(f"Rewritten: {rewrite_query(q)}")
    print()