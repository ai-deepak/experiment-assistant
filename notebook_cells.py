# Notebook Cells for JSON Ingestion
# Copy and paste these cells into your rag.ipynb notebook

# Cell 1: Import additional modules for JSON processing
import json
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Cell 2: Load and process JSON documents
def load_json_documents(file_path: str):
    """Load documents from JSON file and convert to LangChain Document format"""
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
    
    return documents

# Load the documents
documents = load_json_documents("ingestion_data.json")
print(f"Loaded {len(documents)} documents")
print("Sample document:")
print(documents[0])

# Cell 3: Create text splitter and split documents
# Create text splitter for optimal chunk sizes
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,  # Maximum chunk size
    chunk_overlap=200,  # Overlap between chunks for context
    length_function=len,
    separators=["\n\n", "\n", " ", ""]  # Split on paragraphs, then lines, then words
)

# Split documents into chunks
split_docs = text_splitter.split_documents(documents)
print(f"Split {len(documents)} documents into {len(split_docs)} chunks")
print("Sample chunk:")
print(split_docs[0])

# Cell 4: Add documents to vector store
# Add the split documents to the in-memory vector store
vector_store.add_documents(split_docs)
print(f"Successfully added {len(split_docs)} document chunks to vector store")

# Cell 5: Test the vector store with similarity search
# Test query to verify the ingestion worked
test_query = "What is the deductible for the Gold plan?"
print(f"Test query: {test_query}")

# Perform similarity search
similar_docs = vector_store.similarity_search(test_query, k=3)
print(f"\nFound {len(similar_docs)} similar documents:")
for i, doc in enumerate(similar_docs, 1):
    print(f"\n--- Document {i} ---")
    print(f"Content: {doc.page_content}")
    print(f"Metadata: {doc.metadata}")

# Cell 6: Verify all documents are stored and test more queries
# Check what's in the vector store
print("Vector store statistics:")
print(f"Total documents stored: {len(vector_store.docstore._dict)}")

# Test another query to show different results
test_query2 = "roadside assistance towing"
print(f"\nTest query 2: {test_query2}")

similar_docs2 = vector_store.similarity_search(test_query2, k=2)
print(f"\nFound {len(similar_docs2)} similar documents:")
for i, doc in enumerate(similar_docs2, 1):
    print(f"\n--- Document {i} ---")
    print(f"Content: {doc.page_content}")
    print(f"Metadata: {doc.metadata}")

# Test a third query
test_query3 = "How long does it take to process a claim?"
print(f"\nTest query 3: {test_query3}")

similar_docs3 = vector_store.similarity_search(test_query3, k=2)
print(f"\nFound {len(similar_docs3)} similar documents:")
for i, doc in enumerate(similar_docs3, 1):
    print(f"\n--- Document {i} ---")
    print(f"Content: {doc.page_content}")
    print(f"Metadata: {doc.metadata}")

# Cell 7: Display final statistics
print("\n" + "="*50)
print("INGESTION COMPLETE")
print("="*50)
print(f"Total documents loaded: {len(documents)}")
print(f"Total chunks created: {len(split_docs)}")
print(f"Documents stored in vector store: {len(vector_store.docstore._dict)}") 