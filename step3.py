import os
import tree_sitter_python as tspython
from tree_sitter import Language, Parser

PY_LANGUAGE = Language(tspython.language())
parser = Parser(PY_LANGUAGE)


def scan_repo(root):
    """Find all .py files, skipping venv and cache folders."""
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        # Skip these folders
        dirnames[:] = [d for d in dirnames if d not in ("venv", "__pycache__", ".git", "node_modules")]
        for f in filenames:
            if f.endswith(".py"):
                files.append(os.path.join(dirpath, f))
    return files


def extract_chunks(code, tree, file_path):
    """Walk the tree, pull out functions and classes with metadata."""
    chunks = []

    def walk(node, parent_class=None):
        if node.type == "function_definition":
            name_node = node.child_by_field_name("name")
            name = code[name_node.start_byte:name_node.end_byte]
            chunk_text = code[node.start_byte:node.end_byte]
            full_name = f"{parent_class}.{name}" if parent_class else name

            chunks.append({
                "file": file_path,
                "name": full_name,
                "type": "method" if parent_class else "function",
                "start_line": node.start_point[0] + 1,
                "end_line": node.end_point[0] + 1,
                "content": chunk_text,
            })

        elif node.type == "class_definition":
            name_node = node.child_by_field_name("name")
            class_name = code[name_node.start_byte:name_node.end_byte]
            chunk_text = code[node.start_byte:node.end_byte]

            chunks.append({
                "file": file_path,
                "name": class_name,
                "type": "class",
                "start_line": node.start_point[0] + 1,
                "end_line": node.end_point[0] + 1,
                "content": chunk_text,
            })

            # Recurse into class body with parent_class set
            for child in node.children:
                walk(child, parent_class=class_name)
            return

        for child in node.children:
            walk(child, parent_class=parent_class)

    walk(tree.root_node)
    return chunks


def extract_imports(code, tree):
    """Pull out all import statements."""
    imports = []

    def walk(node):
        if node.type in ("import_statement", "import_from_statement"):
            text = code[node.start_byte:node.end_byte]
            imports.append(text.strip())
        for child in node.children:
            walk(child)

    walk(tree.root_node)
    return imports


# ---- Main ----
import json

root = "test_repo"
py_files = scan_repo(root)
print(f"Found {len(py_files)} Python files\n")

all_chunks = []
all_imports = {}

for path in py_files:
    with open(path, "r", encoding="utf-8") as f:
        code = f.read()
    tree = parser.parse(bytes(code, "utf8"))

    chunks = extract_chunks(code, tree, path)
    imports = extract_imports(code, tree)

    all_chunks.extend(chunks)
    all_imports[path] = imports

with open("chunks.json", "w", encoding="utf-8") as f:
    json.dump(all_chunks, f, indent=2)

with open("imports.json", "w", encoding="utf-8") as f:
    json.dump(all_imports, f, indent=2)

print(f"Saved {len(all_chunks)} chunks to chunks.json")
print(f"Saved imports to imports.json")