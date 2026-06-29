import json
import os
import re
from langchain_core.tools import tool

def load_golden_records():
    """Loads the golden records from a local JSON file."""
    filepath = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../data/golden_records.json'))
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r") as f:
        return json.load(f)

STOP_WORDS = {
    "what", "is", "the", "a", "an", "by", "in", "of", "for", "to",
    "how", "much", "many", "are", "do", "does", "which", "who", "has",
    "have", "can", "could", "would", "should", "me", "my", "show",
    "tell", "give", "get", "find", "list", "all", "from", "with",
    "this", "that", "it", "its", "be", "was", "were", "been",
}

@tool
def search_golden_records(query: str) -> str:
    """
    Retrieves the most relevant past analyst questions and their verified SQL answers from the Golden Knowledge Base.
    Use this tool before writing SQL to see how similar questions were answered in the past.
    """
    top_k = 2
    records = load_golden_records()
    if not records:
        return "No golden knowledge available."
    
    query_tokens = set(re.findall(r'\w+', query.lower())) - STOP_WORDS
    
    scored_records = []
    for record in records:
        record_tokens = set(re.findall(r'\w+', record["question"].lower())) - STOP_WORDS
        score = len(query_tokens.intersection(record_tokens))
        scored_records.append((score, record))
        
    scored_records.sort(key=lambda x: x[0], reverse=True)
    top_records = [r[1] for r in scored_records[:top_k] if r[0] > 0]
    
    if not top_records:
        return "No relevant golden records found for this query."
        
    context_str = "Here are some relevant past examples of Question -> SQL pairings to guide you:\n\n"
    for i, r in enumerate(top_records):
        context_str += f"Example {i+1}:\n"
        context_str += f"Question: {r['question']}\n"
        context_str += f"SQL: {r['sql']}\n"
        context_str += f"Explanation: {r.get('explanation', '')}\n\n"
        
    return context_str.strip()
