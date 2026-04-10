import json
import os

from langchain_core.documents import Document
from langchain_core.prompts import PromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM

KNOWLEDGE_BASE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_base.json")

PROMPT_TEMPLATE = PromptTemplate(
    input_variables=["context", "question"],
    template=(
        "Answer the question based on the context below. "
        "Keep your answer concise (2-4 sentences).\n\n"
        "Context: {context}\n\n"
        "Question: {question}\n\n"
        "Answer:"
    ),
)

GENERAL_PROMPT_TEMPLATE = PromptTemplate(
    input_variables=["question"],
    template=(
        "Answer the following question concisely (2-4 sentences).\n\n"
        "Question: {question}\n\n"
        "Answer:"
    ),
)


class QAEngine:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
        )
        self.vector_store = None
        self.llm = OllamaLLM(model="llama3.2", temperature=0.3)
        self._load_knowledge_base()

    def _load_knowledge_base(self):
        with open(KNOWLEDGE_BASE_PATH, "r") as f:
            raw_docs = json.load(f)

        if not raw_docs:
            return

        documents = [
            Document(
                page_content=doc["content"],
                metadata={"topic": doc["topic"]},
            )
            for doc in raw_docs
        ]
        self.vector_store = FAISS.from_documents(documents, self.embeddings)

    def get_answer(self, question: str) -> dict:
        if self.vector_store is None:
            return {
                "question": question,
                "answer": "No knowledge base available.",
                "context": "",
                "confidence": 0.0,
            }

        results = self.vector_store.similarity_search_with_score(question, k=1)

        if not results:
            return {
                "question": question,
                "answer": "I don't have enough information to answer that question.",
                "context": "",
                "confidence": 0.0,
            }

        doc, distance = results[0]
        confidence = round(1 / (1 + distance), 4)

        if confidence < 0.45:
            # No good match in knowledge base — let Llama answer directly
            prompt = GENERAL_PROMPT_TEMPLATE.format(question=question)
            answer = self.llm.invoke(prompt).strip()
            return {
                "question": question,
                "answer": answer,
                "context": "general",
                "confidence": confidence,
            }

        # Use Llama to generate a proper answer from the retrieved context
        prompt = PROMPT_TEMPLATE.format(
            context=doc.page_content,
            question=question,
        )
        answer = self.llm.invoke(prompt).strip()

        return {
            "question": question,
            "answer": answer,
            "context": doc.metadata.get("topic", ""),
            "confidence": confidence,
        }


# Singleton instance
qa_engine = QAEngine()
