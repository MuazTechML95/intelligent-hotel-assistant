# Preference extraction (version 1.0, 2026-12-10)

Used by the agent BEFORE calling any tool: turn the user's free-text
message into the structured filters `recommend_hotels` needs.
If a field is not stated, leave it empty — never guess it.

## Template

User message: {{user_query}}

Extract as JSON only, no other text:
{
  "city": "<city name, or null>",
  "max_price_pkr": "<number, or null>",
  "min_rating": "<number 0-5, or null>",
  "aspect_focus": "<one of food, cleanliness, staff, location, room, value, or null>",
  "amenities": ["<amenity names, or empty list>"],
  "hotel_type": "<e.g. 5 star, budget, family, or null>"
}

Rules:
- "5 star hotel" means min_rating 4.5, not a hotel_type.
- A budget like "under 50000" means max_price_pkr 50000.
- "clean rooms" means aspect_focus "cleanliness"; "good food"
  means aspect_focus "food".
- If the message has no city and no budget, return all nulls; the
  agent then asks for the missing piece (see missing_info.md).
