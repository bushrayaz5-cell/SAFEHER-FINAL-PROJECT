"""ChromaDB + HuggingFace embeddings + LangGraph Agentic RAG workflow."""
from pathlib import Path
from typing import TypedDict

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq

from core.settings import CHROMA_DIR, EMBEDDING_MODEL, GROQ_API_KEY, GROQ_MODEL

_vectorstore = None


def get_vectorstore():
    global _vectorstore
    if _vectorstore is None:
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        _vectorstore = Chroma(
            collection_name="safeher_documents",
            embedding_function=embeddings,
            persist_directory=CHROMA_DIR,
        )
    return _vectorstore


def ingest_pdf(file_path: str):
    documents = PyPDFLoader(file_path).load()
    if not documents:
        raise ValueError("No readable text was found in this PDF.")
    get_vectorstore().add_documents(documents)
    return len(documents)


class RAGState(TypedDict, total=False):
    question: str
    context: str
    answer: str
    relevant: bool
    attempts: int


def _llm():
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to your .env file.")
    return ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0.1)


async def retrieve_node(state: RAGState):
    docs = get_vectorstore().similarity_search(state["question"], k=4)
    context = "\n\n".join(doc.page_content for doc in docs)
    return {"context": context, "attempts": state.get("attempts", 0)}


async def grade_node(state: RAGState):
    context = state.get("context", "")
    if not context.strip():
        return {"relevant": False}
    prompt = (
        "Decide if the context contains information useful for answering the question. "
        "Reply with only YES or NO.\nQUESTION: " + state["question"] +
        "\nCONTEXT: " + context[:7000]
    )
    response = await _llm().ainvoke(prompt)
    return {"relevant": "YES" in response.content.upper()[:20]}


async def rewrite_node(state: RAGState):
    return {
        "question": state["question"] + " SafeHer safety guidance route planning",
        "attempts": state.get("attempts", 0) + 1,
    }


async def answer_node(state: RAGState):
    context = state.get("context", "")
    if not context.strip():
        return {"answer": "I don't know based on the uploaded documents. Please upload relevant SafeHer documentation."}
    prompt = [
        SystemMessage(content=(
            "Answer using ONLY the supplied document context. If the answer is not in "
            "the context, say: I don't know based on the uploaded documents. "
            "Do not invent emergency contacts, locations, or safety facts.\n\nCONTEXT:\n" + context[:10000]
        )),
        HumanMessage(content=state["question"]),
    ]
    response = await _llm().ainvoke(prompt)
    return {"answer": response.content}


def build_rag_graph():
    graph = StateGraph(RAGState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("grade", grade_node)
    graph.add_node("rewrite", rewrite_node)
    graph.add_node("answer", answer_node)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "grade")

    def choose_next(state: RAGState):
        if state.get("relevant"):
            return "answer"
        if state.get("attempts", 0) < 1:
            return "rewrite"
        return "answer"

    graph.add_conditional_edges("grade", choose_next, {"answer": "answer", "rewrite": "rewrite"})
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("answer", END)
    return graph.compile()


async def ask_documents(question: str):
    app = build_rag_graph()
    return await app.ainvoke({"question": question, "attempts": 0})
