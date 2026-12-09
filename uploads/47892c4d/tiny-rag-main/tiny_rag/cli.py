import argparse
import sys

from dotenv import load_dotenv

from tiny_rag.rag import TinyRAG

load_dotenv()

def main():
    parser = argparse.ArgumentParser(description="🧠 tiny-rag: 100-line RAG implementation")
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Ingest command
    ingest_parser = subparsers.add_parser("ingest", help="Ingest a text document")
    ingest_parser.add_argument("text", help="The text to ingest")
    
    # Ask command
    ask_parser = subparsers.add_parser("ask", help="Ask a question using RAG")
    ask_parser.add_argument("query", help="Your question")
    
    args = parser.parse_args()
    
    if not os.environ.get("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set.")
        sys.exit(1)
        
    rag = TinyRAG()
    
    if args.command == "ingest":
        rag.ingest(args.text)
        print("Done!")
    elif args.command == "ask":
        answer = rag.ask(args.query)
        print("\nAnswer:")
        print(answer)
    else:
        parser.print_help()

import os

if __name__ == "__main__":
    main()
