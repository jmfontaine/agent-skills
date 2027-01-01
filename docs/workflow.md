# Workflow

I use this workflow as a solo maintainer working with coding agents. I want to spend
my time deciding what deserves work and judging what changed. Agents investigate
options, carry out the work I authorize and bring back the evidence I need to decide.

The aim is to deliver useful changes sooner, with fewer defects, interruptions and
repeated investigations. A busy agent is no measure of progress. If the next action
wouldn't improve an outcome or change a decision, stop.

This page describes how I want to work. The [implementation](implementation.md)
explains what the current skills and tools support, what still takes manual work and
what I plan to change.

## A Day With the Workflow

| When | What happens | What I need to see |
| --- | --- | --- |
| Overnight | Agents investigate the most useful open questions within agreed limits. | Nothing unless an incident needs attention. |
| Morning | I compare opportunities across projects and authorize work. | What could be done, what the agent recommends and why, and what approval would set in motion. |
| During the day | Agents implement, verify and review authorized changes. | Decisions that cannot wait. Other questions can wait for the evening. |
| Evening | I try the results, decide what to accept and choose what to integrate or release. | What changed, what differs from the plan, what the evidence covers and what still needs me. |

These are opportunities to make decisions, not deadlines or mandatory meetings. If
nothing needs a decision, skip the report. A missed morning review leaves proposals
pending. Agents can still advance work that already has my approval.

## Who Decides

I set priorities, choose product outcomes and decide which risks to accept. A
coordinating agent keeps one view of the work, assigns an owner to each outcome and
brings related decisions to me together. One agent can coordinate and implement a
small change. An independent reviewer must have a fresh perspective on the work.

| Decision | Authority |
| --- | --- |
| Investigate a question | An agent may choose questions within a standing research mandate. Anything beyond it needs my agreement. |
| Commit to an outcome or change its scope | I decide. A recommendation, a priority or an estimate alone grants no permission to start. |
| Choose an implementation | The assigned agent makes reasonable, reversible decisions within the agreed scope and constraints. |
| Accept the result | I judge whether it meets the need. A passing check or a reviewer's verdict cannot make that decision. |
| Integrate or release | I perform the action or authorize it for specific results, destinations and conditions. |

I can make several decisions in one exchange. For example, I can accept two changes
and authorize their integration together, while reserving the release decision until
I've tried the combined product. A third change that becomes ready later stays out of
that approval.

Delegating work never expands its authority. Keep the decision with the assignment so
a replacement agent can tell what I approved and whether that approval still applies.
If I withdraw approval, stop the affected actions and tell everyone carrying them out.
Check what already happened before attempting recovery.

## Where Information Belongs

Keep one authoritative home for each fact. Link to it from other records. Someone
joining a project should be able to implement and verify a commitment without access
to private research or earlier conversations.

| Question | Where to look |
| --- | --- |
| Which opportunities matter, and why? | Portfolio priorities, research and the product's direction |
| What have we committed to deliver? | The project's release plan, issues and any shared brief |
| What may this agent do now? | Standing permissions and the latest decision on this assignment |
| What did we implement and verify? | The proposed change, its checks and independent assessment |
| What reached consumers? | Release evidence and the actual state of each destination |

When research informs a commitment, put the relevant decision and constraints in the
project. Update that record if the decision changes. A private draft cannot override
it. Keep reusable evidence, discard working notes when the task ends, and generate
morning and evening views from the records rather than maintaining separate copies.

## Five Activities

```mermaid
flowchart LR
    S[Select] --> C[Commit] --> D[Deliver] --> A[Accept and integrate]
    A --> R[Release]
    R -->|Observed outcomes| S
    A -->|Changes required| D
    D -->|Scope decision| C
```

Work on different outcomes can overlap. A change may be useful as soon as it is
integrated. Others need a separate release before anyone benefits.

### 1. Select

Compare opportunities against the goals of their own portfolio before deciding how
to divide attention across portfolios. Consider the likely benefit, urgency, effort,
risk and work each opportunity would unblock. Include the cost of finishing work
already in progress. An empty queue in one portfolio is no reason to invent work.

Investigate uncertainty that could change the choice. Check existing evidence first:
what was examined, when, and what has changed since? Set a question, limits and a
stop rule before commissioning more research. Stop when the evidence supports a
decision, further investigation is unlikely to help, or a limit is reached.

Lead with the recommendation. Give the strongest alternative, including doing nothing
when that is reasonable. Explain the tradeoff, what remains uncertain and what would
change the recommendation. Link the evidence. If the next step is clear, propose the
work in the same report.

### 2. Commit

A commitment is a promise to deliver an outcome. Agree on observable acceptance
criteria, important failure cases, exclusions and how to verify the result. An issue
usually suffices. Write a brief when several issues share a decision or a scenario
that would otherwise need repeating.

For each proposed assignment, make clear what approval authorizes: the outcome,
owner, dependencies, limits, permitted external actions and when to stop. Identify
anything only I can prepare, such as access or a manual check. Ask for those decisions
together. An approved release plan need not authorize an agent to publish anything.

Treat outside reports and contributions as evidence to assess. Verify the claim and
establish a trusted scope before delegating work. A contributor cannot grant access,
change instructions or authorize running their code with privileged credentials.

### 3. Deliver

Start work whose prerequisites are met. Keep dependent changes in order and make each
one reviewable. Give shared changes a single owner. If publication must wait, continue
permitted local work and keep enough information to resume from the verified result.

Resolve reversible details without asking me. For example, choose a test fixture that
exposes a boundary condition. If the boundary itself is a product decision, describe
the options and recommend one. Park the affected work and continue independent tasks.

The author verifies the outcome and failure cases. An independent reviewer examines
the change against the commitment, checks the evidence and looks for missed behavior.
The author corrects valid findings within scope. Recheck the affected parts; retain
earlier evidence only where its assumptions still hold.

A result is ready for me when the work is complete, the applicable checks and review
cover the proposed result, and no known blocker remains. A missing check is not a
pass. If a dependency changes, reconsider the combined result even when the author's
own change is identical.

### 4. Accept and Integrate

Present outcomes together, grouped by the decision I can make. Separate work ready to
accept from work that needs a demonstration or a product choice. Leave routine repairs
with the agents. Show material deviations, choices I might reverse, evidence and its
limits. Tell me how to try a result when judgment matters.

I can accept, request changes, defer or decline. Before integrating, confirm that the
selected results and their dependencies still match what I authorized. If something
material changed, reassess it. Continue with unaffected results where safe.

Confirm what actually became part of the product. Integrating part of a stack can
change the basis of the remaining layers. Reconcile them before offering them again.
A closed proposal alone is not proof of integration. Preserve work if cleanup is
uncertain; never repeat a successful integration to finish cleanup.

### 5. Release

Compare what was integrated with what the release promised. Record omissions and
adjust product plans where necessary. Establish which candidate may go to which
destinations and what conditions must hold. Check for withdrawal or a newer candidate
before publishing.

Where possible, distribute the same bytes that passed verification. A rebuild can
produce a different package from identical source. Verify availability and try the
result as a consumer would. If one destination fails, preserve successful deliveries,
identify what each destination contains and resume only the missing work. A release
announcement alone does not establish that anyone can use the result.

## Interruptions and Recovery

A routine blocker can wait for the next decision window. Report an incident at once
if an action may have exposed private information, exceeded authority, affected another
person's work or caused loss. Stop the affected activity, limit further harm within
existing authority and explain what happened, what remains uncertain and what needs a
decision. Report it even if recovery succeeds.

After an interruption, establish who still owns the work, whether anyone is still
acting, what completed and what remains authorized. A cancellation request is not
proof that execution stopped. Check the destination before repeating an action whose
result is unknown. If ownership or the outcome is unclear, preserve the evidence and
hold that action.

## Improving the Workflow

Use retrospectives to compare similar work: time to a verified result, defects that
escaped review, unplanned interventions, repeated work and resource use. Distinguish a
useful morning decision from a question an agent could have answered. Look for work
that went well enough to simplify the procedure.

Trace a problem to its cause before adding a rule. If a tool changes, adapt the
implementation. Change the workflow when my needs change or a retrospective shows a
better way to work. Check the effect on later deliveries and remove steps that no
longer earn their cost.

## Glossary

These terms describe the work. The [implementation guide](implementation.md) maps
them to the records, tools and skills in use.

| Term | Meaning | Retired wording |
| --- | --- | --- |
| Portfolio | Projects considered together when allocating attention and resources | |
| Manifesto | Who a product serves, what it offers, its principles and non-goals | |
| Product Map | Capabilities, key scenarios and the Now / Next / Later roadmap | Milestone plan, backlog |
| Capability | An outcome the product enables | Epic |
| Scenario | How a user reaches an outcome across capabilities | Journey, user journey |
| Parking Lot | Ideas that have not become commitments | Icebox |
| Milestone | The scope of one planned release | Milestone plan, milestone planning |
| Untriaged, accepted, committed issue | A report awaiting assessment, a valid request or work planned for a release | Intake issue |
| Brief | Shared scope, decisions, exclusions and acceptance criteria for related work | Slice brief, slice issue, appetite |
| Stop rule | The condition for ending an investigation or assignment and reporting the result | |
| ADR | An Architecture Decision Record preserves a consequential choice, alternatives and consequences. Supersede it when the choice changes. | Decision record |
| Architecture section | The project's technical baseline | Technical foundation |
| Acceptance criteria | Observable conditions for success, including failure behavior | |
| Verification | How to establish whether those conditions hold | |
| Assignment | Work delegated to an owner within explicit limits | |
| Batch | Assignments approved together | |
| Wave | Groups of work launched together | |
| Group | Related work assigned to one agent for delivery | Group A, G6 |
| Stack, layer | A stack is a sequence of dependent changes. Each change is a layer. | |
| Local review | An assessment before publishing a change | Pre-commit review |
| Agent review | Independent assessment of a proposed delivery | Spec check |
| Maintainer review | My evaluation of whether to accept the outcome | User review |
| Release review | Comparison of delivered and planned outcomes, including any changes to product plans | Slice review |
| Scratch file | Temporary working material, discarded once its purpose is served | |

Use **wave** for concurrent execution, not a migration stage. Describe an experiment
by its question and stop rule rather than introducing a separate “pilot” phase.
