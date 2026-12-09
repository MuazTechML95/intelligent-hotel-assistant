# Missing information (version 1.0, 2026-12-10)

Used when the user's message cannot run as a search yet because the
one thing the ranking needs is missing. Ask for ONE thing only.

## Template

User asked: {{user_query}}
What is known so far: {{known_preferences}}
What is missing: {{missing_field}} (one of: city, budget)

Answer in English only, in one short question, e.g.:
"Which city are you looking in — Lahore, Karachi, Islamabad, or
somewhere else?"
or:
"What is your maximum budget per night in PKR?"

Do not list hotels, do not guess a city or budget, and do not ask
for more than one thing at a time.
