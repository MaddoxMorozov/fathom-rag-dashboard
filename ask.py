import argparse
import sys
from src.rag_engine import rag_engine

def main():
    parser = argparse.ArgumentParser(description="Ask questions about your Fathom calls.")
    parser.add_argument("question", type=str, help="The question you want to ask")
    args = parser.parse_args()

    print(f"\nThinking about: {args.question}...\n")
    response = rag_engine.query(args.question)
    print("--- Answer ---")
    print(response)
    print("--------------\n")

if __name__ == "__main__":
    main()
