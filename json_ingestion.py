# JSON Ingestion Script using LangChain and In-Memory Vector Database
# This script loads the ingestion_data.json file and stores it in an in-memory vector database

import json
import os
from langchain_openai import OpenAIEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

def load_json_documents(file_path: str):
    """Load documents from JSON file and convert to LangChain Document format"""
    print(f"Loading documents from: {file_path}")
    
    with open(file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
    
    documents = []
    for item in data:
        # Create Document object with content and metadata
        doc = Document(
            page_content=item["content"],
            metadata=item["metadata"]
        )
        documents.append(doc)
    
    print(f"Successfully loaded {len(documents)} documents")
    return documents

def create_text_splitter():
    """Create text splitter for optimal chunking"""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,  # Maximum chunk size
        chunk_overlap=200,  # Overlap between chunks for context
        length_function=len,
        separators=["\n\n", "\n", " ", ""]  # Split on paragraphs, then lines, then words
    )
    return text_splitter

def split_documents(documents, text_splitter):
    """Split documents into chunks"""
    print("Splitting documents into chunks...")
    
    split_docs = text_splitter.split_documents(documents)
    print(f"Split {len(documents)} documents into {len(split_docs)} chunks")
    
    return split_docs

def create_vector_store():
    """Create in-memory vector store with OpenAI embeddings"""
    print("Creating in-memory vector store...")
    
    # Initialize OpenAI embeddings
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    
    # Create in-memory vector store
    vector_store = InMemoryVectorStore(embeddings)
    
    print("Vector store created successfully")
    return vector_store

def add_documents_to_store(vector_store, documents):
    """Add documents to the vector store"""
    print("Adding documents to vector store...")
    
    vector_store.add_documents(documents)
    print(f"Successfully added {len(documents)} document chunks to vector store")
    
    return vector_store

def test_vector_store(vector_store):
    """Test the vector store with sample queries"""
    print("\n" + "="*50)
    print("TESTING VECTOR STORE")
    print("="*50)
    
    # Test query 1
    test_query1 = "What is the deductible for the Gold plan?"
    print(f"\nTest query 1: {test_query1}")
    
    similar_docs1 = vector_store.similarity_search(test_query1, k=3)
    print(f"Found {len(similar_docs1)} similar documents:")
    
    for i, doc in enumerate(similar_docs1, 1):
        print(f"\n--- Document {i} ---")
        print(f"Content: {doc.page_content}")
        print(f"Metadata: {doc.metadata}")
    
    # Test query 2
    test_query2 = "roadside assistance towing"
    print(f"\nTest query 2: {test_query2}")
    
    similar_docs2 = vector_store.similarity_search(test_query2, k=2)
    print(f"Found {len(similar_docs2)} similar documents:")
    
    for i, doc in enumerate(similar_docs2, 1):
        print(f"\n--- Document {i} ---")
        print(f"Content: {doc.page_content}")
        print(f"Metadata: {doc.metadata}")
    
    # Test query 3
    test_query3 = "How long does it take to process a claim?"
    print(f"\nTest query 3: {test_query3}")
    
    similar_docs3 = vector_store.similarity_search(test_query3, k=2)
    print(f"Found {len(similar_docs3)} similar documents:")
    
    for i, doc in enumerate(similar_docs3, 1):
        print(f"\n--- Document {i} ---")
        print(f"Content: {doc.page_content}")
        print(f"Metadata: {doc.metadata}")

def main():
    """Main function to run the complete ingestion process"""
    print("Starting JSON Document Ingestion Process")
    print("="*50)
    
    # Step 1: Load JSON documents
    documents = load_json_documents("ingestion_data.json")
    
    # Step 2: Create text splitter
    text_splitter = create_text_splitter()
    
    # Step 3: Split documents into chunks
    split_docs = split_documents(documents, text_splitter)
    
    # Step 4: Create vector store
    vector_store = create_vector_store()
    
    # Step 5: Add documents to vector store
    vector_store = add_documents_to_store(vector_store, split_docs)
    
    # Step 6: Test the vector store
    test_vector_store(vector_store)
    
    # Step 7: Display final statistics
    print("\n" + "="*50)
    print("INGESTION COMPLETE")
    print("="*50)
    print(f"Total documents loaded: {len(documents)}")
    print(f"Total chunks created: {len(split_docs)}")
    print(f"Documents stored in vector store: {len(vector_store.docstore._dict)}")
    
    return vector_store

if __name__ == "__main__":
    # Check if OpenAI API key is set
    if not os.environ.get("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY environment variable not set!")
        print("Please set your OpenAI API key before running this script.")
        print("You can set it by running: export OPENAI_API_KEY='your-api-key-here'")
        exit(1)
    
    # Run the ingestion process
    vector_store = main() 