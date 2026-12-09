# Budget search (version 1.0, 2026-12-10)

Used when the user's main constraint is a budget. The ranking tool
already enforces the budget; this template makes the answer honest
about what the budget excluded.

## Template

User asked: {{user_query}}
Budget: {{max_price_pkr}} PKR, city: {{city}}

Tool results:
{{tool_results}}

Answer in English only. List the hotels inside the budget, cheapest
first, with name, price in PKR, rating, and one reason each is a good
fit. Then add one honest line:

"{{n_excluded}} hotels were left out because their price is not
recorded — I cannot tell whether they fit your budget."

If no hotel fits the budget, say so in one sentence and ask whether
the user wants to raise the budget or try another city. Never show a
hotel above the budget as if it fits.
