# Route Intelligence & Optimization Agent (Module 1)

## 1. Agent Mission

The **Route Intelligence & Optimization Agent** is an autonomous subsystem that deterministically discovers, validates, evaluates, ranks, and explains maritime shipping routes between global seaports.

Crucially, **no random weights or stochastic LLM hallucinations are used for mathematical scoring**. All route intelligence is powered by pure, deterministic Python/Pandas algorithms.

---

## 2. Multi-Criteria Scoring Model

When an origin and destination port are queried, the backend discovers all matching routes in the active dataset and calculates four inverted normalized attributes where **lower physical values yield higher scores**. The frontend displays these backend scores and does not recalculate them:

1. **Ocean Freight Cost** ($C$): Base ocean freight USD.
2. **Transit Duration** ($T$): Estimated days at sea.
3. **Nautical Distance** ($D$): Distance in nautical miles (NM).
4. **Intermediate Transshipments** ($S$): Number of transshipment ports.

### Inverted Min-Max Normalization Formula

For any numerical metric $X$:
$$
X_{norm} = \frac{X - X_{min}}{X_{max} - X_{min}}
$$
$$
Score(X) = 1.0 - X_{norm}
$$

*Zero-Division Protection:* When all routes on a corridor have identical values ($X_{max} == X_{min}$), $Score(X) = 1.0$ (100% perfect rating).

### Balanced Composite Score Formula

The agent calculates a composite **Balanced Score** (0 to 100) using these required maritime trade weights:
$$
\text{Balanced Score} = 100 \times (0.40 \times \text{Score}(C) + 0.35 \times \text{Score}(T) + 0.15 \times \text{Score}(D) + 0.10 \times \text{Score}(S))
$$

- **Cost Weight:** 40%
- **Transit Duration Weight:** 35%
- **Nautical Distance Weight:** 15%
- **Transshipment Handling Weight:** 10%

---

## 3. Category Identification & Ranking

The agent deterministically identifies three distinct category leaders:
1. **Cheapest Route**: Lowest base ocean freight USD. Tie-breakers: transit days &rarr; distance.
2. **Fastest Route**: Shortest transit duration in days. Tie-breakers: base freight &rarr; transshipments.
3. **Balanced Route**: Highest composite balanced score. Tie-breakers: lowest freight &rarr; transit days.

All candidate routes are then sorted and assigned deterministic rank positions (1 to $N$).

---

## 4. Trade-Off Explanation Generator

The agent evaluates numerical differences between the cheapest, fastest, and balanced candidates to construct transparent, factual trade-off rationales:

For the checked-in Chennai → Rotterdam records, the formula produces a 61.7 score for R001 and 60.0 for R004, so R001 is selected as the BALANCED leader. The explanation reports the selected route's calculated score, the next-highest route and score, and the score difference, alongside the route's actual freight, transit, distance, and transshipment values.

---

## 5. Dataset Validation Specifications

Every route dataset uploaded to the engine must adhere to strict validation rules:
- **Columns**: `route_id`, `origin`, `destination`, `distance_nm`, `transit_days`, `transshipments`, `route_type`, `base_freight_usd`.
- **Integrity**: No empty values, unique route IDs, origin != destination.
- **Domains**: `distance_nm > 0`, `transit_days > 0`, `base_freight_usd >= 0`, `transshipments >= 0`.
- **Service Consistency**:
  - If `route_type == "Direct"`, `transshipments` MUST equal `0`.
  - If `route_type == "Transshipment"`, `transshipments` MUST be `>= 1`.
