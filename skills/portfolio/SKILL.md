---
name: portfolio
description: Choose work across projects or prepare one morning or evening decision brief. Use for “what should I work on next?”, “what should we research tonight?”, “what can agents do tomorrow?”, “what needs me?” or “what is ready for my review?” across a portfolio. For a single product's release scope use product-development-system; for an investigation use research.
---

# Portfolio

Help the maintainer spend limited time on the decisions that matter. Recommend a
small set of outcomes, including finishing or stopping work. Do not turn a request
for priorities into an investigation, assignment, issue or change.

## Find the Decision

1. Establish the decision window and available capacity. Consider the maintainer's
   review time as well as worker capacity. Use stated priorities and standing
   permissions. If missing, give a conditional recommendation, not a new mandate.
2. Read the requested portfolios separately. For each, start with its goals,
   constraints, projects and current investment intent. Use the supplied context or
   the configured private location, not an inventory of every checkout. Respect
   access boundaries even in summaries. Give each specialist only its own context.
3. Check what changed since the last decision. Follow links to current project
   direction, commitments, work in progress, research and delivery evidence as
   needed. A prior summary is a starting point, not current status. Distinguish
   “nothing to report” from “not checked.” Flag material gaps without blocking
   unrelated choices.

Keep portfolio context short. If asked to establish it, record what outcomes matter,
what to avoid, which projects to consider, constraints on attention and cost, and
where to find the sources. Never infer permission from a priority. Do not duplicate
project backlogs, create empty project files or keep a daily status ledger.

## Choose What to Advance

Compare opportunities against their own portfolio's goals first. Then allocate
shared capacity. Explain the tradeoff in plain terms. Do not give every portfolio
an equal share by default or invent work for a quiet one.

- Consider urgency, evidence of benefit, cost to finish, dependencies, risk and
  reversibility. Surface incidents immediately through the applicable incident
  procedure. Do not hold them for a scheduled report.
- Prefer finishing valuable work to starting more. Identify conflicts over the same
  project, files, credentials, budget or review time. Propose an order and explain
  what must wait. Keep genuinely independent work moving within its authorization.
- If uncertainty could change the choice, propose a specific question for `research`.
  Name the decision, scope, allowed sources, resource limits and stop condition.
  Reuse an applicable investigation instead of commissioning another.
- For a clear next step, propose an outcome, the observable check for success,
  material exclusions, dependencies and the precise action to authorize. Use
  `product-development-system` for release scope and `github-workflow` for issues
  and delivery after the corresponding decisions. Do not implement here.

## Present One Private View

Generate the view on demand in the coordinating session. Keep portfolio and project
names on each item. Lead with a single numbered decision list in priority order.
Give a recommendation, why now, the strongest alternative and what a yes permits.

Phrase each request as the exact action to approve. Never interpret approval of
the outcome as authority to start coding. Ask only for the missing permission.
For example, if an issue is committed but unassigned, propose “Authorize an agent
to implement and verify issue 42 locally, without publishing?” Do not ask the
maintainer to approve the issue again or run checks the owner can perform.
Link to evidence rather than reproducing reports. Group compatible decisions, but
make it possible to approve only a subset. Do not combine confidential audiences.

- **Morning:** What did we learn? Which work should we commit to, authorize for
  implementation or defer? Distinguish local work from permission to publish.
  Include any prerequisites that need the maintainer present before departure.
- **Evening:** What changed versus the commitment? For each decision, give the
  result, how to try it, the verification limits and significant autonomous choices.
  Separate acceptance, integration and release. Identify the exact reviewed changes
  and destinations, including the scope of any proposed stack merge. Do not carry
  acceptance or green checks over to a changed result without reassessing it.
- **Between reviews:** Surface only material changes, decisions that cannot wait
  and required incident notices. Keep ordinary questions for the next decision
  window. A rejected or missed notification is not approval.

End with what is already running, what is waiting and the next useful action.
Omit empty sections. Skip an unsolicited report when no decision is due. If asked
explicitly, answer briefly and identify any material coverage gaps.

After a decision, retain the scope, owner, permission, conditions and source with
its handoff. Send product decisions to their project records when authorized. Keep
unanswered proposals pending; a missed review neither starts them nor cancels work
already approved. Recheck current state before resuming or reassigning it.
