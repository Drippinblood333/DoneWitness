# Market thesis notes: "Cyber is the new Compute"

Source: Jaya Gupta (Foundation Capital), X article, 2026-12-24.
https://x.com/jayagup10/status/2135850590294970526

Notes below are our own summary of the argument and what it means for
DoneWitness positioning. They are not a reproduction of the article.

## The argument in one paragraph

For four years compute set the boundary of what AI could do. Intelligence
supply is now outrunning how much of it we are willing to let act. The
bottleneck moves from producing intelligence to enforcing boundaries when
intelligence executes: verification, authorization, and underwriting of
machine actions. Whoever controls whether an action may execute sits at the
intersection of compute, data, permissions, and money. The bet: the market
for verifying/authorizing/underwriting agent activity ends up larger than
the model market itself.

## Points that map directly onto DoneWitness

1. **Independence is the product.** Model vendors cannot sell intelligence
   and also vouch for it; cloud vendors cannot sell compute and independently
   audit what runs on it. Enterprises need an independent third party to
   verify and authorize agent actions across vendors. DoneWitness is built
   on exactly this: independent execution, evidence-first, not the agent
   grading its own homework.

2. **Deterministic gates, not model judgment.** Open-ended model judgment is
   not underwritable; actions constrained by deterministic controls are.
   Finance already does this: pre-trade risk checks before an order reaches
   the market (SEC Rule 15c3-5, after Knight Capital lost $440M in 45
   minutes to an authorized-but-buggy algorithm). DoneWitness's
   PASS / FAIL / UNKNOWN receipt is the same shape: a deterministic check
   that runs before the result is trusted, with evidence attached.

3. **Verification cost decides what gets automated.** When inference is
   near-free, the cost of proving a decision was permissible, attributable,
   and safe becomes the marginal cost of autonomy. Lowering verification
   cost unlocks whole classes of activity that do not exist yet. A local,
   deterministic, receipt-producing checker is a verification-cost reducer.

4. **Autonomy scales first where failure is bounded and reversible**
   (sandboxed coding, internal data analysis), later where it is
   irreversible (money movement, medical decisions). Local CLI acceptance
   checking sits in the first zone — the zone that scales first.

5. **Runtime control over static permission.** Today's agents run with
   permissions granted once, up front: all-or-nothing. The direction is
   runtime decisions based on the context of each step. A checker that
   re-executes and re-verifies at acceptance time is a runtime control,
   not a build-time promise.

## How to use this

- README / pitch framing: not "a testing tool", but "the independent
  verification layer for agent work" — deterministic checks, evidence
  receipts, three-state outcomes.
- Roadmap filter: features that lower verification cost or strengthen the
  deterministic gate (integrity checks, receipt verification, tamper
  evidence) outrank features that add model judgment.
- Threat-model input: if DoneWitness ever integrates over MCP, treat the
  integration surface as part of the gate. (Example from the same week:
  mcp-server-git leaked credentials from remote URLs in error messages,
  GHSA-wmqp-mjqx-wrvr — the control layer must not become the leak.)
