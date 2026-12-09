import os
import io
import json
import zipfile
import tree_sitter_python as tspython
from tree_sitter import Language, Parser

PY_LANGUAGE = Language(tspython.language())
parser = Parser(PY_LANGUAGE)

UPLOAD_DIR = "uploads"


def process_upload(tenant_id, zip_bytes):
    """Extract ZIP, parse all .py files, save chunks per tenant."""
    tenant_dir = os.path.join(UPLOAD_DIR, tenant_id)
    os.makedirs(tenant_dir, exist_ok=True)

    # Extract zip
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        z.extractall(tenant_dir)

    # Find all .py files
    py_files = []
    for dirpath, dirnames, filenames in os.walk(tenant_dir):
        dirnames[:] = [d for d in dirnames if d not in ("venv", "__pycache__", ".git", "node_modules")]
        for f in filenames:
            if f.endswith(".py"):
                py_files.append(os.path.join(dirpath, f))

    # Parse each file into chunks
    all_chunks = []
    all_imports = {}

    for path in py_files:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            code = f.read()
        tree = parser.parse(bytes(code, "utf8"))

        chunks = extract_chunks(code, tree, path)
        imports = extract_imports(code, tree)

        all_chunks.extend(chunks)
        all_imports[path] = imports

    # Save to per-tenant files
    chunks_path = f"chunks_{tenant_id}.json"
    imports_path = f"imports_{tenant_id}.json"

    with open(chunks_path, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, indent=2)
    with open(imports_path, "w", encoding="utf-8") as f:
        json.dump(all_imports, f, indent=2)

    return {
        "num_files": len(py_files),
        "num_chunks": len(all_chunks),
        "chunks_path": chunks_path,
        "imports_path": imports_path,
    }


def extract_chunks(code, tree, file_path):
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
            for child in node.children:
                walk(child, parent_class=class_name)
            return
        for child in node.children:
            walk(child, parent_class=parent_class)

    walk(tree.root_node)
    return chunks


def extract_imports(code, tree):
    imports = []

    def walk(node):
        if node.type in ("import_statement", "import_from_statement"):
            text = code[node.start_byte:node.end_byte]
            imports.append(text.strip())
        for child in node.children:
            walk(child)

    walk(tree.root_node)
    return imports