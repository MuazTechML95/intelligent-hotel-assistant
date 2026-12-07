# Human Spot-Check — Recommender Evaluation

**Kaam tumhara hai (sirf 10 minute):** neeche 3 queries ke top-5 results hain (blend variant, asal system output).
Har hotel ke samne 'Tumhari raaye' mein sirf **HAAN** (ye hotel is sawal ka durust jawab hai) ya **NAHI** likhna hai —
apni asal samajh se, proxy label ko dekhe baghair pehle apna faisla likho, phir milao.
Phir Muse ko ye file wapas bhej dena — agreement % nikaal kar EVALUATION\_RESULTS.md mein shamil ho jaye ga.

## Query 1: "hotels in Lahore under 30000"

| # | Hotel | City | Score | Proxy label (baad mein milana) | Tumhari raaye (HAAN/NAHI) |
| --- | --- | --- | --- | --- | --- |
| 1 | Royal Swiss Lahore | Lahore | 0.762 | Relevant (rating 1.00 of scale) | han |
| 2 | Four Points by Sheraton Lahore | Lahore | 0.729 | Relevant (rating 0.92 of scale) | hn |
| 3 | Crown Hotel | Lahore | 0.712 | Relevant (rating 0.88 of scale) | han |
| 4 | Panoramic Hotel Lahore | Lahore | 0.706 | Relevant (rating 0.88 of scale) | han |
| 5 | Lawrence view Hotel | Lahore | 0.704 | Relevant (rating 0.90 of scale) | han |

## Query 4: "hotel with good food in Lahore"

| # | Hotel | City | Score | Proxy label (baad mein milana) | Tumhari raaye (HAAN/NAHI) |
| --- | --- | --- | --- | --- | --- |
| 1 | Royal Swiss Lahore | Lahore | 0.755 | Relevant (rating 1.00 of scale) |  |
| 2 | Four Points by Sheraton Lahore | Lahore | 0.747 | Relevant (rating 0.92 of scale) |  |
| 3 | Luxus Grand Hotel Lahore | Lahore | 0.661 | Relevant (rating 0.89 of scale) |  |
| 4 | Avari Hotel | Lahore | 0.613 | Relevant (rating 0.96 of scale) |  |
| 5 | Crown Hotel | Lahore | 0.611 | Relevant (rating 0.88 of scale) |  |

## Query 10: "hotel with good staff in Karachi"

| # | Hotel | City | Score | Proxy label (baad mein milana) | Tumhari raaye (HAAN/NAHI) |
| --- | --- | --- | --- | --- | --- |
| 1 | Pearl Continental Hotel | Karachi | 0.585 | Not relevant (below quality threshold / no data) |  |
| 2 | Avari Towers | Karachi | 0.566 | Not relevant (below quality threshold / no data) |  |
| 3 | Marriott Hotel | Karachi | 0.562 | Relevant (aspect staff 80) |  |
| 4 | Nishat Hotel | Karachi | 0.5 | Not relevant (below quality threshold / no data) |  |
| 5 | Nizari Girls Hostel | Karachi | 0.5 | Not relevant (below quality threshold / no data) |  |

**Agreement:** (Muaz ke labels ke baad bhara jaye ga) —/15 match.

Note: proxy label ek dataset-rule hai; tumhari raaye asal insani faisla hai. Dono ka muqabla hi is spot-check ka maqsad hai.