# Problem 5 – Autonomous Portfolio Management System

**Candidate Name:** Rakshali Patidar  
**Institution & Roll Identifier:** VIT-AP University | 23BCE8906  
**GitHub Repository Link:** https://github.com/Rakshali-p09/Autonomous-Portfolio-Management-System  
**Target Code Commit Hash:** `e8f571211668f4e7f277ca0233480a2a3a6e7a95`

## 1. Problem Definition
- Manage **50 distinct client accounts** over **24 simulated months**.
- Preserve mandate suitability, asset authorization, cash reserves, position validity and auditable execution.

## 2. Solution Approach with Use Case
- Update market marks monthly and calculate each account's value.
- Use a mandate-aware planner to generate sell orders before buy orders.
- Apply a NAV-relative no-trade band for ordinary rebalancing.
- Trigger explicit risk-reducing sells when passive market movements breach hard cash-reserve or per-asset concentration limits.
- Run each order through independent risk and compliance gates.
- Process approved orders through:
  - An idempotent ledger.
  - A transition auditor that permits intermediate risk-reducing fills but rejects fills that worsen existing policy violations.
- Provide clients with NAV, fills, rejections and audit events.

## 3. User Interface Design
- Provide a command-line evaluation interface.
- Emit machine-readable JSON containing:
  - AUM and order outcomes.
  - Turnover and drawdown.
  - Volatility and Sharpe ratio.
  - Runtime.
- Omit a dashboard to prioritize control correctness and reproducibility.

## 4. System Architecture & Technical Approach
- Separate the system into market generation, mandate definition, allocation, risk, compliance, execution, state auditing and orchestration.
- Use Decimal arithmetic for account balances and units.
- Generate asset prices using a seeded geometric-return process.
- Translate target-value gaps into fractional-unit orders.
- Apply cash and position changes atomically through the ledger.
- Sequence sells before buys so cash and concentration remediation occurs before new risk is added.

## 5. Invariants, Concurrency & Edge Conditions
- Validate account identity and instrument authorization independently.
- Require quantities and marks to be finite and positive.
- Prevent negative cash and positions.
- Enforce cash-reserve, concentration and turnover ceilings at order approval.
- Use the transition auditor to:
  - Allow a sell to improve pre-existing passive policy drift without requiring every intermediate fill to repair the entire account.
  - Reject transitions that worsen cash-floor or concentration violations.
- Audit the final state against structural and policy invariants.
- Make order IDs idempotent.
- Fail closed on incomplete marks, stale prices, duplicate orders, insufficient units, malformed quantities and invalid ledger state.
- Validate adversarial market conditions:
  - A discontinuous equity rally creates simultaneous cash-floor and concentration breaches; tests verify deterministic sell-before-buy remediation and a compliant final state.
  - A severe selloff test checks positive marks and structural validity.
- Process accounts sequentially, avoiding shared-ledger races in this workload.

## 6. Empirical Benchmarks & Performance Metrics
- **Benchmark environment:** Python 3.12.16, Linux x86_64 (glibc 2.43).
- **50 clients × 24 months; seeds 11, 23, 37, 41, 59:**
  - Mean runtime: **0.0403 s** (range: 0.0234–0.0538 s).
  - Mean fills: **490.6**.
  - All five runs had zero rejected orders, compliance blocks, post-fill rollbacks, structural failures and final policy-limit drift accounts.
- **500 clients × 24 months; seeds 11 and 23:**
  - Mean runtime: **0.3661 s**.
  - Mean fills: **4,497**.
  - Zero rejections, rollbacks, structural failures and final policy drift.
- **Default run; 50 clients × 24 months, seed 2026:**
  - 282 fills, zero rejections, zero rollbacks and zero final policy drift.
- The benchmark suite reports AUM, turnover, drawdown, volatility and Sharpe per seed in the workflow log.
- GitHub Actions runs tests on Python 3.11 and 3.12, benchmarks on Python 3.12, and a Docker build/run check.
- Synthetic-market results are seed-dependent and are not forecasts.

## 7. Trade-Off Analysis & Scalability Limits
- Sequential account processing and in-memory audit events favor determinism and simple recovery over parallel throughput.
- At 10× scale:
  - Valuation and per-order validation remain linear in accounts × assets × months.
  - Event retention and Python object overhead are expected pressure points.
- A production extension could partition accounts by stable client key, use append-only durable events, and parallelize independent account batches while preserving per-account ordering.

## 8. AI Assistance Audit Log
- OpenAI ChatGPT was used to help design, implement and review code and tests.
- The initial AI-assisted approach treated passive market-driven policy drift mainly as an audit finding and did not fully plan corrective orders.
- Human review of multi-seed simulations identified that portfolios could finish with cash-floor or concentration violations even when no unsuitable order had been executed.
- The planner was updated to generate deterministic risk-reducing sells for hard-limit breaches.
- The transition auditor was updated to allow intermediate corrective fills while rejecting transitions that worsen violations.
- A five-seed out-of-sample panel and explicit market-shock tests were added to verify the correction.
- This is a research simulator. Passing these tests is evidence for the tested scenarios, not proof for every possible market path.
- Final test and benchmark results must be generated from the submitted code commit.
