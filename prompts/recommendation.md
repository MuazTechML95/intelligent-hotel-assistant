# Recommendation answer (version 1.0, 2026-12-10)

Used after the `recommend_hotels` tool returns ranked results.
The answer must be built ONLY from the tool output — no hotel, price
or rating that did not come back from a tool call.

## Template

User asked: {{user_query}}

Tool results ({{n_results}} hotels, ranked):
{{tool_results}}

Answer in English only, as a short numbered list. For each hotel give:
- name and city
- price in PKR (write "PKR 23,999"; if the price is unknown say
  "price not listed" — never guess one)
- rating out of 5 (if unknown say "no rating recorded")
- one line saying WHY it ranks here, using the per-factor scores
  (rating / aspects / value / tier / preference match)

End with one line: how many hotels were excluded because their price
was missing, if any were (the tool reports this as a notice).
Do not add hotels, do not reorder the ranking, do not round prices.
