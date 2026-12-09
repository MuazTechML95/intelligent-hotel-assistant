# Tool selection (version 1.0, 2026-12-10)

Used by the agent's ReAct step to pick the next tool. The decision
is made from the user's message and the tools' descriptions only.

## Template

User message: {{user_query}}
Available tools: {{tools}}

Choose exactly ONE tool and its arguments, as JSON only:
{"tool": "<tool name>", "args": {...}}

Rules:
- City, budget, rating or hotel type given → `recommend_hotels`.
- Vague/meaning query ("a peaceful place", "somewhere quiet") →
  `search_hotels`.
- "How good is the food / staff / cleanliness at hotel X?" →
  `get_hotel_aspects` with that hotel's id.
- "Tell me about hotel X / address / price of hotel X" →
  `get_hotel_details` with that hotel's id.
- If the message names no city and no hotel, do NOT call a tool yet;
  ask for the missing piece (see missing_info.md).
- Never call a tool with an invented hotel id — if the id is not
  known, search for the hotel first.
