# Retrieval benchmark (hit-rate@3)

| Method | Hit-rate@3 |
|---|---|
| baseline (MiniLM dense) | 2/10 |
| multilingual dense | 3/10 |
| BM25 only | 3/10 |
| hybrid (RRF) | 3/10 |
| hybrid + rerank | 3/10 |

## Per query

| # | Query | baseline (MiniLM dense) | multilingual dense | BM25 only | hybrid (RRF) | hybrid + rerank |
|---|---|---|---|---|---|---|
| 1 | WF-T1477TP washing machine capacity எவ்வளவு k | miss | miss | miss | miss | miss |
| 2 | child lock ஐ எப்படி activate பண்ணுவது? | miss | miss | miss | miss | miss |
| 3 | Water supply failure ஆனால் என்ன check பண்ண வே | miss | miss | miss | miss | miss |
| 4 | அதிகபட்சம் எவ்வளவு hot water temperature use  | miss | miss | miss | miss | miss |
| 5 | Delay Start மூலம் எத்தனை hours தாமதப்படுத்தலா | miss | miss | miss | miss | miss |
| 6 | Inlet hoses எத்தனை வருடத்திற்கு ஒருமுறை மாற்ற | miss | miss | miss | miss | miss |
| 7 | Bleach dispenser maximum capacity என்ன? | miss | miss | miss | miss | miss |
| 8 | Incremental model யார் முன்மொழிந்தார்? | HIT | HIT | HIT | HIT | HIT |
| 9 | Women's Reservation Bill எந்த ஆண்டு அறிமுகப்ப | HIT | HIT | HIT | HIT | HIT |
| 10 | Vishakha case என்ன policy உருவாக்கியது? | miss | HIT | HIT | HIT | HIT |

## Notes

(write 3 lines: what improved, what still fails, why)
