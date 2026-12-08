# Executive summary: where should PesaPap spend its next acquisition shilling?

**To:** Head of Growth | **From:** Amanda Ireri, junior data analyst | **Data:** 6,997 users, 59,707 transactions, July 2025 to September 2026 (synthetic data)

## The Big Idea

Signups are not the same as customers. **Paid Social brings the most signups (1,180 of 5,093 in mature cohorts) but keeps the fewest (16% still active in month 3); Referral keeps 66%.** Shifting budget toward the channels that retain is the single biggest lever we found.

## Key findings

1. **Retention differs fourfold by channel.** Month-3 retention: Referral 66%, Agent 57%, Organic 43%, Search 34%, Paid Social 16%. The difference is statistically significant (chi-square = 644, p < 0.001, Cramér's V = 0.36); Referral beats Paid Social by 50 points (95% CI 46 to 54).
2. **Cheap signups are not cheap customers.** Cost per retained user is KES 462 in Referral and KES 2,392 in Paid Social. Overall, mature cohorts have returned only KES 0.75 of revenue per KES spent so far. By channel it is 1.46 (Referral), 0.71 (Agent), 0.40 (Search) and 0.26 (Paid Social).
3. **The first week decides who stays.** Users with 3 or more transactions in week 1 are retained at 64% against 27% (association, 95% CI of the gap 35 to 40 points).
4. **A few users carry the value.** Champions are 16.5% of active users but 40.7% of value.
5. **Channel matters more than county.** Value per signup differs by about 25% between the best and worst large county, against a fourfold gap between channels.

## Recommendations

1. **Move 30% of Paid Social and Search spend (about KES 254K a year) into Referral and Agent,** in two steps (10%, then re-measure).
2. **Test a week-1 onboarding nudge** (for example a first-transaction bonus) as an A/B experiment with 3+ transactions in week 1 as the success metric.
3. **Protect Champions and win back Needs-attention users** with targeted offers; do not spend to win back At-risk users, who are 26.4% of active users but only 7.2% of value.
4. **Fix tracking:** 45 users (0.6%) have no recorded channel, and the raw data held duplicate rows, mixed date formats and orphan IDs (see `reports/cleaning_log.csv`).

## Business impact

On last year's spend, the shift is estimated to add **135 to 270 retained users** and **KES 97K to 193K of revenue per year** (cautious case is half of the straight-line estimate, allowing for diminishing returns).

## Limitations

- The data is **synthetic**, built for this project; real results would differ.
- Retention and payback use cohorts with at least 90 days of history (signups to June 2026); newer cohorts are excluded.
- Revenue uses **assumed fee rates** by product, not company accounts, and counts only revenue observed to 30 September 2026, so lifetime value is understated.
- The channel effect is observed, not experimentally proven: users who choose Referral may differ from Paid Social users in ways the data does not show.
- The impact range assumes current efficiency holds at higher spend, which is untested.
