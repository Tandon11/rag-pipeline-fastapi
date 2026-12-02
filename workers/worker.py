from dotenv import load_dotenv
load_dotenv()

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from google.genai import types
from google import genai

import os

gemini_client = genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)

# Vector Embeddings
embedding_model = HuggingFaceEmbeddings(
    model_name = os.getenv("EMBEDDING_MODEL"),
    encode_kwargs = {"normalize_embeddings": True},
)

vector_db = QdrantVectorStore.from_existing_collection(
    url = "http://localhost:6333",
    collection_name = "rag-demo",
    embedding = embedding_model,
)

async def process_query(user_query:str):
    # Take user input
    print("Searching Chunks", user_query)

    # Relevant chunks from the vector db
    retrieve_results = vector_db.similarity_search(query = user_query)

    context_to_be_augmented = "\n\n\n".join(
        [
            f"Page Content: {result.page_content}\nPage Number: {result.metadata['page_label']}\nFile Location: {result.metadata['source']}" 
            for result in retrieve_results
        ]
    )

    #Augmentation Step
    SYSTEM_PROMPT = f"""
    You are a helpfull AI Assistant who answeres user query based on the available context retrieved from a PDF file along with page_contents and page number.

    You should only ans the user based on the following context and navigate the user to open the right page number to know more.

    Context:
    {context_to_be_augmented}
    """

    #Generation Step
    response = gemini_client.models.generate_content(
        model = "gemini-3.5-flash-lite",  
        contents = user_query,
        config = types.GenerateContentConfig(
            system_instruction = SYSTEM_PROMPT,
        ),
    )

    print(f"🤖: {response.text}")
    return {response.text}