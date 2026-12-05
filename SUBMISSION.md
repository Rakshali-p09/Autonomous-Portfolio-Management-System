# Problem 5 – Autonomous Portfolio Management System

**Candidate Name:** Rakshali Patidar  
**Institution & Roll Identifier:** VIT-AP University | 23BCE8906  
**GitHub Repository Link:** https://github.com/Rakshali-p09/Autonomous-Portfolio-Management-System  
**Target Code Commit Hash:** `f487140fd09d15c2aa50cac4a4e5650ee84fccea`

## 1. Problem Definition
Manage 50 distinct client accounts for 24 simulated months while preserving mandate suitability, asset authorization, cash reserves, position validity and auditable execution.

## 2. Solution Approach with Use Case
Each month the market marks update, each account is valued, and a mandate-aware planner proposes sells before buys. Independent risk and compliance gates inspect each order. Approved orders pass an idempotent ledger and post-fill state audit. The client receives NAV, fills, rejections and audit events. A deterministic tolerance band limits unnecessary turnover.

## 3. User Interface Design
The deliverable is a command-line evaluation interface. It emits machine-readable JSON with AUM, order outcomes, turnover, drawdown, volatility, Sharpe and runtime. A dashboard is intentionally omitted to prioritize control correctness and reproducibility.

## 4. System Architecture & Technical Approach
The system separates market generation, mandate definition, allocation, risk, compliance, execution, state auditing and orchestration. Decimal arithmetic is used for account balances and units. A seeded geometric-return process generates asset prices. Target-value gaps are translated into fractional-unit orders; the ledger applies cash and position changes atomically.

## 5. Invariants, Concurrency & Edge Conditions
Account identity and instrument authorization are checked independently. Quantities and marks must be finite and positive; cash and positions cannot be negative; cash reserve, concentration and turnover ceilings are enforced at order approval and post-fill. Order IDs are idempotent. Incomplete marks, stale prices, duplicate orders, insufficient units, malformed quantities and invalid ledger state fail closed. Final structural ledger failures are counted separately from passive market drift in cash or concentration weights, which can occur without a new order as prices move. Accounts are processed sequentially, avoiding shared-ledger races in this workload.

## 6. Empirical Benchmarks & Performance Metrics
CI benchmarked Python 3.12.16 on Linux x86_64 (glibc 2.43). Across five seeds (11, 23, 37, 41, 59), 50 clients × 24 months averaged 0.0315 s (0.0226–0.0426 s), 266.2 fills, zero rejections, zero compliance blocks, zero post-fill rollbacks and zero final structural failures. Passive policy-limit drift affected 0–33 accounts (mean 16.4) across seeds. The 500-client × 24-month runs (seeds 11 and 23) averaged 0.2545 s and 1,916.5 fills, with zero rejections, rollbacks, structural failures or final policy-drift accounts. The suite reports AUM, turnover, drawdown, volatility and Sharpe per seed in the workflow log. GitHub Actions runs `make benchmark` on Python 3.12. Synthetic-market results are seed-dependent and are not forecasts.

## 7. Trade-Off Analysis & Scalability Limits
Sequential account processing and in-memory audit events favor determinism and simple recovery over parallel throughput. At 10× scale, valuation and per-order validation remain linear in accounts × assets × months; event retention and Python object overhead are expected pressure points. A production extension would partition accounts by stable client key, use append-only durable events, and parallelize independent account batches while preserving per-account ordering.

## 8. AI Assistance Audit Log
OpenAI ChatGPT was used to help design, implement and review code and tests. All generated code and test assumptions require human review. During development, the initial planner used a fixed target-value gap without an explicit tolerance band, which could create needless monthly churn; the design was revised to add a configurable NAV-relative no-trade band and sell-before-buy sequencing. An early generated planner sized each buy independently, which could over-request cash when several assets were underweight at once. Seed-panel tests exposed repeated cash-reserve rejections. The planner now budgets spendable cash after proposed sells and caps the combined buy quantities before submission. The final test and benchmark results must be generated from the submitted commit.
