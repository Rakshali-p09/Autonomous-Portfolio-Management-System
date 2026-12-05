# Problem 5 – Autonomous Portfolio Management System

**Candidate Name:** Rakshali Patidar  
**Institution & Roll Identifier:** VIT-AP University | 23BCE8906  
**GitHub Repository Link:** https://github.com/Rakshali-p09/Autonomous-Portfolio-Management-System  
**Target Code Commit Hash:** `2170eba33efb8f490673d3bd5338a90eba469760`

## 1. Problem Definition
Manage 50 distinct client accounts for 24 simulated months while preserving mandate suitability, asset authorization, cash reserves, position validity and auditable execution.

## 2. Solution Approach with Use Case
Each month the market marks update, each account is valued, and a mandate-aware planner proposes sells before buys. The planner uses a NAV-relative no-trade band for ordinary rebalancing, but hard cash-reserve and per-asset concentration limits trigger explicit risk-reducing sells when passive market movements cause drift. Independent risk and compliance gates inspect each order. Approved orders pass an idempotent ledger and a transition auditor that permits intermediate risk-reducing fills but rejects fills that worsen existing policy violations. The client receives NAV, fills, rejections and audit events.

## 3. User Interface Design
The deliverable is a command-line evaluation interface. It emits machine-readable JSON with AUM, order outcomes, turnover, drawdown, volatility, Sharpe and runtime. A dashboard is intentionally omitted to prioritize control correctness and reproducibility.

## 4. System Architecture & Technical Approach
The system separates market generation, mandate definition, allocation, risk, compliance, execution, state auditing and orchestration. Decimal arithmetic is used for account balances and units. A seeded geometric-return process generates asset prices. Target-value gaps are translated into fractional-unit orders; the ledger applies cash and position changes atomically. Sell orders are sequenced before buys so cash and concentration remediation occurs before new risk is added.

## 5. Invariants, Concurrency & Edge Conditions
Account identity and instrument authorization are checked independently. Quantities and marks must be finite and positive; cash and positions cannot be negative; cash reserve, concentration and turnover ceilings are enforced at order approval. The transition auditor allows a sell to improve a pre-existing passive policy drift without requiring each intermediate fill to repair the entire account, while rejecting any transition that worsens cash-floor or concentration violations. The final state is audited against both structural and policy invariants. Order IDs are idempotent. Incomplete marks, stale prices, duplicate orders, insufficient units, malformed quantities and invalid ledger state fail closed. Adversarial tests apply a discontinuous equity rally that creates simultaneous cash-floor and concentration breaches, then verify deterministic sell-before-buy remediation and a compliant final state; a separate severe selloff case checks positive marks and structural validity. Accounts are processed sequentially, avoiding shared-ledger races in this workload.

## 6. Empirical Benchmarks & Performance Metrics
CI benchmarked Python 3.12.16 on Linux x86_64 (glibc 2.43). Across five seeds (11, 23, 37, 41, 59), 50 clients × 24 months averaged 0.0403 s (0.0234–0.0538 s) and 490.6 fills. All five runs had zero rejected orders, compliance blocks, post-fill rollbacks, structural failures and final policy-limit drift accounts. The 500-client × 24-month runs (seeds 11 and 23) averaged 0.3661 s and 4,497 fills, also with zero rejections, rollbacks, structural failures and final policy drift. The default 50-client run (seed 2026) completed with 282 fills, zero rejections, zero rollbacks and zero final policy drift. The suite reports AUM, turnover, drawdown, volatility and Sharpe per seed in the workflow log. GitHub Actions runs tests on Python 3.11 and 3.12, the benchmark suite on Python 3.12, and a Docker build/run check. Synthetic-market results are seed-dependent and are not forecasts.

## 7. Trade-Off Analysis & Scalability Limits
Sequential account processing and in-memory audit events favor determinism and simple recovery over parallel throughput. At 10× scale, valuation and per-order validation remain linear in accounts × assets × months; event retention and Python object overhead are expected pressure points. A production extension would partition accounts by stable client key, use append-only durable events, and parallelize independent account batches while preserving per-account ordering.

## 8. AI Assistance Audit Log
OpenAI ChatGPT was used to help design, implement and review code and tests. During development, an AI-assisted initial approach treated passive market-driven policy drift primarily as an audit finding and did not fully plan corrective orders. Human review of multi-seed simulation results identified the flaw: portfolios could finish with cash-floor or concentration violations even though no unsuitable order had been executed. The planner was changed to generate deterministic risk-reducing sells for hard-limit breaches, and the transition auditor was changed to allow intermediate corrective fills while rejecting transitions that worsen violations. A five-seed out-of-sample panel and explicit market-shock tests were added to verify the correction. This is a research simulator; passing these tests is evidence for the tested scenarios, not proof for every possible market path. The final test and benchmark results must be generated from the submitted code commit.
