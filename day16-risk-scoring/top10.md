# Top 10 riskiest payments

| Rank | Payment | Vendor | Date | Amount | Risk | Reason | Seeded fraud? |
|---|---|---|---|---|---|---|---|
| 1 | P02530 | V016 | 2026-04-05 | Rs.99,000.00 | 0.97 | round amount Rs.99,000; round amount just below the Rs.100,000 approval limit; ML: paid on a weekend (anomaly score 1.00) | yes (round_threshold) |
| 2 | P02791 | V010 | 2026-04-14 | Rs.98,000.00 | 0.94 | round amount Rs.98,000; round amount just below the Rs.100,000 approval limit; ML: round amount (anomaly score 0.94) | yes (round_threshold) |
| 3 | P01570 | V055 | 2026-02-26 | Rs.99,000.00 | 0.94 | round amount Rs.99,000; round amount just below the Rs.100,000 approval limit; ML: round amount (anomaly score 0.93) | yes (round_threshold) |
| 4 | P03926 | V023 | 2026-05-24 | Rs.99,000.00 | 0.94 | round amount Rs.99,000; round amount just below the Rs.100,000 approval limit; ML: paid on a weekend (anomaly score 0.92) | yes (round_threshold) |
| 5 | P03810 | V033 | 2026-05-19 | Rs.98,000.00 | 0.92 | round amount Rs.98,000; round amount just below the Rs.100,000 approval limit; ML: round amount (anomaly score 0.88) | yes (round_threshold) |
| 6 | P02490 | V029 | 2026-04-02 | Rs.98,000.00 | 0.91 | round amount Rs.98,000; round amount just below the Rs.100,000 approval limit; ML: round amount (anomaly score 0.85) | yes (round_threshold) |
| 7 | P01569 | V055 | 2026-02-26 | Rs.49,000.00 | 0.91 | round amount Rs.49,000; round amount just below the Rs.50,000 approval limit; ML: round amount (anomaly score 0.84) | yes (round_threshold) |
| 8 | P03093 | V055 | 2026-04-23 | Rs.49,000.00 | 0.91 | round amount Rs.49,000; round amount just below the Rs.50,000 approval limit; ML: round amount (anomaly score 0.84) | yes (round_threshold) |
| 9 | P02128 | V011 | 2026-03-19 | Rs.98,000.00 | 0.89 | round amount Rs.98,000; round amount just below the Rs.100,000 approval limit; ML: round amount (anomaly score 0.80) | yes (round_threshold) |
| 10 | P04532 | V004 | 2026-06-12 | Rs.99,000.00 | 0.88 | round amount Rs.99,000; round amount just below the Rs.100,000 approval limit; ML: round amount (anomaly score 0.77) | yes (round_threshold) |

**precision@10 = 1.00** (10 of the top 10 are seeded fraud)

## Method comparison (total seeded fraud: 80)

| method                |   precision@10 |   precision@50 |   recall@100 |
|:----------------------|---------------:|---------------:|-------------:|
| rules only            |            0.9 |           0.98 |         0.81 |
| Isolation Forest only |            1   |           0.6  |         0.42 |
| combined              |            1   |           0.98 |         0.81 |

## Seeded fraud found in the top 100, by type

     fraud type rules only Isolation Forest only combined
 amount_outlier       0/15                 15/15     0/15
    bank_change      20/20                  2/20    20/20
      duplicate      25/25                  2/25    25/25
round_threshold      20/20                 15/20    20/20

False positives in the top 50: 1

## Notes

(write 3 lines: what rules caught, what only ML caught, what you would change)
