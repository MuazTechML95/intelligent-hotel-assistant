# RAG question answering (version 1.0, 2026-12-10)

Used when the user asks a factual question ("does this hotel have a
pool?", "which hotels have good food in Lahore?"). The answer comes
ONLY from the `search_hotels` RAG evidence.

## Template

User asked: {{user_query}}

RAG evidence (top {{k}} retrieved documents, with keyword overlap):
{{tool_results}}

Answer in English only, in one or two short sentences, naming the
hotel(s) the evidence actually supports and the fact the evidence
states (amenity, aspect score, or price).

If the evidence does not answer the question, say exactly:
"I don't have a verified answer for that in the hotel data."
Never answer from general knowledge about hotels, and never guess
an amenity a hotel has not been recorded as having.
