import json
import networkx as nx

# Load imports
with open("imports.json", "r", encoding="utf-8") as f:
    imports = json.load(f)

print(f"Loaded imports for {len(imports)} files\n")

# Build the graph
G = nx.DiGraph()  # Directed graph: A imports B ≠ B imports A

for file_path, import_list in imports.items():
    # Add the file as a node
    G.add_node(file_path)
    
    # For each import statement, try to find the target file
    for imp in import_list:
        # Very simple resolution:
        # "from auth import login"  → "auth" → look for auth.py or test_repo/auth.py
        # "from services.user_service import UserService" → "services/user_service"
        
        parts = imp.split()
        if "from" in parts:
            # from X import Y
            module = parts[parts.index("from") + 1]
        elif "import" in parts:
            # import X
            module = parts[parts.index("import") + 1]
        else:
            continue
        
        # Convert module path to file path
        # "services.user_service" → "test_repo/services/user_service.py"
        # "auth" → "test_repo/auth.py"
        module_path = module.replace(".", "/") + ".py"
        
        # Try to find matching file in our graph
        for existing in imports.keys():
            normalized = existing.replace("\\", "/")
            if normalized.endswith(module_path):
                G.add_edge(file_path, existing)
                break


# Print the graph
print("=== Import Graph ===")
for node in G.nodes():
    neighbors = list(G.successors(node))
    print(f"{node}:")
    if not neighbors:
        print("  (no imports)")
    else:
        for n in neighbors:
            print(f"  → {n}")
    print()


# Test: what does main.py depend on?
print("=== Dependencies of main.py ===")
main_file = [n for n in G.nodes() if "main.py" in n][0]
deps = nx.descendants(G, main_file)
for d in deps:
    print(f"  {d}")


# Test: what depends on user_service.py?
print("\n=== Files that depend on user_service.py ===")
user_service = [n for n in G.nodes() if "user_service.py" in n][0]
dependents = nx.ancestors(G, user_service)
for d in dependents:
    print(f"  {d}")