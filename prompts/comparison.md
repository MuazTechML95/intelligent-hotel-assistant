# Comparison answer (version 1.0, 2026-12-10)

Used when the user asks to compare two or three named hotels.
Comparison data comes ONLY from `get_hotel_details` and
`get_hotel_aspects` tool calls — one call per hotel.

## Template

User asked: {{user_query}}

Hotels to compare: {{hotel_ids}}

Tool results:
{{tool_results}}

Answer in English only, as a small table with one row per hotel and
columns: Hotel | Rating | Price (PKR) | Food | Cleanliness | Staff |
Location | Room | Value. Aspect scores are 0-100 from the ABSA
profiles; write "—" where a score is not recorded.

Then one short paragraph: which hotel wins on price, which wins on
the aspect the user cares about ({{aspect_focus}}), and the single
biggest trade-off between them. If a hotel's price or rating is
unknown, say so plainly instead of comparing it on that column.
Never invent a missing value to make the table look complete.
