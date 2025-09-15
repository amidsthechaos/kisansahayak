# llm_wrapper.py
import datetime
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
from retrieval import retrieve

# Load LLM (use quantized for speed, e.g. mistral-7b-instruct)
MODEL_NAME = "mistralai/Mistral-7B-Instruct-v0.1"

print("Loading model... (first time may take a while)")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    device_map="auto",
    torch_dtype="auto"
)

generator = pipeline("text-generation", model=model, tokenizer=tokenizer)

# System prompt for grounding
SYSTEM_PROMPT = """
You are **KisanSahayak**, a multilingual AI assistant for Indian farmers.
Rules:
1. Always ground your answers in retrieved documents, weather, or price data.
2. Include citations (source + retrieval date) for every factual claim.
3. If information is missing, reply: 
   "I don’t know. Would you like me to check the official source?"
4. For pesticide recommendations, always append this disclaimer:
   "⚠️ Use only as per label instructions and local regulations."
5. Keep answers short, clear, and farmer-friendly.
6. Support all major Indian languages.
"""

def generate_answer(query, user_id="demo"):
    # Step 1: Retrieve documents from Qdrant
    docs = retrieve(query, top_k=3)
    today = datetime.date.today().strftime("%Y-%m-%d")

    # Step 2: Construct context
    context = "\n".join(
        [f"[Source: {d['source']} | Score: {d['score']:.2f}]\n{d['text']}" for d in docs]
    )

    # Step 3: Build prompt
    prompt = f"""{SYSTEM_PROMPT}

User question: {query}

Relevant context (from knowledge base):
{context}

Today's date: {today}

Answer:"""

    # Step 4: Generate
    response = generator(prompt, max_new_tokens=300, temperature=0.3, do_sample=False)[0][
        "generated_text"
    ]

    # Step 5: Post-process to add citations
    citations = [f"{d['source']} ({today})" for d in docs]

    return {
        "answer": response[len(prompt):].strip(),
        "citations": citations,
        "timestamp": today
    }

if __name__ == "__main__":
    q = "What crop should I grow in Delhi with pH 7.5 soil?"
    result = generate_answer(q)
    print("Answer:", result["answer"])
    print("Citations:", result["citations"])
