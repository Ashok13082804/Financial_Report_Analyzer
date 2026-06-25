"""
src/rag_engine.py
RAG / NLP search and response engine.
Uses token relevance searching to locate contexts and provides responses.
Integrates optional google-generativeai API calls if GEMINI_API_KEY is defined,
falling back to a local rules-based NLP answer synthesizer.
"""

import os
import re
import math
from collections import Counter

# Optional Gemini SDK (modern google.genai package)
try:
    from google import genai
except ImportError:
    genai = None

# Common financial term definitions for instant search matching
FINANCIAL_GLOSSARY = {
    "ebitda": "EBITDA stands for Earnings Before Interest, Taxes, Depreciation, and Amortization. It is a metric used to evaluate a company's operating performance without the impact of capital structure, tax rates, or non-cash items like depreciation.",
    "roe": "ROE (Return on Equity) measures a corporation's profitability by revealing how much profit a company generates with the money shareholders have invested. Formula: Net Income / Shareholder's Equity.",
    "roa": "ROA (Return on Assets) is an indicator of how profitable a company is relative to its total assets. It gives an idea as to how efficient management is at using its assets to generate earnings. Formula: Net Income / Total Assets.",
    "altman z-score": "The Altman Z-Score is a formula for predicting bankruptcy. It combines five common business ratios to estimate the probability that a company will enter bankruptcy within two years. A score above 3.0 indicates safety; below 1.8 indicates distress.",
    "current ratio": "The Current Ratio is a liquidity ratio that measures a company's ability to cover its short-term obligations with its short-term assets. Formula: Current Assets / Current Liabilities.",
    "quick ratio": "The Quick Ratio (Acid-Test Ratio) measures a company's ability to meet its short-term obligations with its most liquid assets (excludes inventory). Formula: (Current Assets - Inventory) / Current Liabilities.",
    "debt-to-equity": "The Debt-to-Equity (D/E) Ratio is a leverage ratio that calculates the weight of total debt against total shareholder equity. Formula: Total Debt / Total Shareholders' Equity.",
    "working capital": "Working Capital is the difference between a company's current assets and current liabilities. It represents the operational liquidity available to a business."
}

def split_text_into_chunks(text, chunk_size=800, overlap=150):
    """
    Split text into overlapping chunks of rough character lengths.
    """
    words = text.split()
    chunks = []
    
    # Simple word-based chunker
    i = 0
    while i < len(words):
        chunk_words = words[i:i + chunk_size]
        chunks.append(" ".join(chunk_words))
        if i + chunk_size >= len(words):
            break
        i += (chunk_size - overlap)
        
    return chunks

def compute_similarity(query_tokens, chunk_tokens):
    """
    Computes simple Jaccard/keyword match similarity between query tokens and a chunk.
    """
    if not query_tokens:
        return 0.0
    intersection = len(query_tokens.intersection(chunk_tokens))
    union = len(query_tokens.union(chunk_tokens))
    return float(intersection) / float(union) if union else 0.0

def retrieve_contexts(query, doc_text, top_n=3):
    """
    Finds the most relevant text chunks matching the query keywords.
    """
    if not doc_text:
        return []
        
    chunks = split_text_into_chunks(doc_text)
    if not chunks:
        return []
        
    # Clean and tokenize query
    query_clean = re.sub(r"[^\w\s]", "", query.lower())
    query_tokens = set([w for w in query_clean.split() if len(w) > 3]) # ignore short stop-like words
    
    scored_chunks = []
    for chunk in chunks:
        chunk_clean = re.sub(r"[^\w\s]", "", chunk.lower())
        chunk_tokens = set(chunk_clean.split())
        score = compute_similarity(query_tokens, chunk_tokens)
        scored_chunks.append((score, chunk))
        
    # Sort by score descending
    scored_chunks = sorted(scored_chunks, key=lambda x: x[0], reverse=True)
    
    # Return top N non-zero matching chunks
    results = [chunk for score, chunk in scored_chunks[:top_n] if score > 0]
    
    # If no keywords matched, just return the first few chunks
    if not results:
        results = chunks[:min(top_n, len(chunks))]
        
    return results

def ask_assistant(query, doc_text, kpi_summary=""):
    """
    Coordinates RAG search over document text.
    If Gemini API key is available, queries Gemini with contextual grounding.
    Otherwise, synthesizes a rule-based response.
    """
    # 1. Check glossary for quick match
    q_lower = query.lower()
    for term, def_text in FINANCIAL_GLOSSARY.items():
        if term in q_lower and ("definition" in q_lower or "define" in q_lower or "what is" in q_lower):
            return {
                "answer": f"**Definition of {term.upper()}**:\n\n{def_text}\n\n*Source: Financial Assistant Glossary*",
                "contexts": ["Financial assistant built-in glossary search match."]
            }
            
    # 2. Retrieve document contexts
    contexts = retrieve_contexts(query, doc_text, top_n=3)
    
    # 3. Check for Gemini Key
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key and genai:
        try:
            client = genai.Client(api_key=api_key)
            
            context_block = "\n---\n".join(contexts)
            prompt = f"""You are FinSight, a professional AI Financial Assistant on an enterprise platform.
You are helping a CFO/financial analyst analyze an uploaded financial report.

Here is the context extracted from the uploaded financial statement:
{context_block}

Current Calculated KPIs (if applicable):
{kpi_summary}

User Question: {query}

Please answer the question accurately using the provided financial context and metrics.
Be clear, professional, and direct. Explain calculations if appropriate.
"""
            response = client.models.generate_content(
                model="gemini-1.5-flash",
                contents=prompt
            )
            return {
                "answer": response.text,
                "contexts": contexts
            }
        except Exception as e:
            # Fall back to local solver if API fails
            pass
            
    # 4. Local NLP synthesizer (fallback)
    # Check if they are asking about revenue, income, or general status
    answer_parts = []
    
    if "revenue" in q_lower or "sales" in q_lower:
        answer_parts.append("Based on the financial statement analysis, I located discussions and data regarding **Revenue**.")
    if "income" in q_lower or "profit" in q_lower:
        answer_parts.append("I found statements detailing the **Net Income / Profitability** profiles of the organization.")
    if "risk" in q_lower or "bankruptcy" in q_lower or "bankruptcy risk" in q_lower:
        answer_parts.append("For **Risk Assessment**, we computed the Altman Z-score and checked the leverage ratios. Please review the 'Forecasting & Risk Studio' tab for details on capital stability.")
        
    # Append the retrieved document segments
    if contexts:
        answer_parts.append("\nHere are the most relevant excerpts found in the uploaded document:")
        for idx, ctx in enumerate(contexts):
            # clean context chunk size to display nicely in chat
            snippet = ctx[:400] + "..." if len(ctx) > 400 else ctx
            answer_parts.append(f"> **Excerpt {idx+1}**: \"{snippet.strip()}\"")
            
    if kpi_summary:
        answer_parts.append(f"\nHere is a summary of the extracted financial stats:\n{kpi_summary}")
        
    answer_parts.append("\n*Disclaimer: This response is generated by the local rules-based RAG matching engine. Set the GEMINI_API_KEY environment variable to enable full LLM reasoning.*")
    
    return {
        "answer": "\n\n".join(answer_parts),
        "contexts": contexts
    }
