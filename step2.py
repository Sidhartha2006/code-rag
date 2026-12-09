import tree_sitter_python as tspython
from tree_sitter import Language, Parser

# Load the Python language
PY_LANGUAGE = Language(tspython.language())
parser = Parser(PY_LANGUAGE)

# Read the file
with open("sample.py", "r") as f:
    code = f.read()

# Parse it into a tree
tree = parser.parse(bytes(code, "utf8"))

# Walk the tree and find functions + classes
def walk(node):
    if node.type == "function_definition":
        name_node = node.child_by_field_name("name")
        name = code[name_node.start_byte:name_node.end_byte]
        print(f"FOUND FUNCTION: {name}")
        print(f"  Starts at line: {node.start_point[0] + 1}")
        print(f"  Ends at line:   {node.end_point[0] + 1}")
        print()

    elif node.type == "class_definition":
        name_node = node.child_by_field_name("name")
        name = code[name_node.start_byte:name_node.end_byte]
        print(f"FOUND CLASS: {name}")
        print(f"  Starts at line: {node.start_point[0] + 1}")
        print(f"  Ends at line:   {node.end_point[0] + 1}")
        print()

    for child in node.children:
        walk(child)

print("=== Walking the tree ===\n")
walk(tree.root_node)
