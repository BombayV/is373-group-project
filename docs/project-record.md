# Team content system — final record

## Reader and useful output

An IS373 student wants a brief checklist for deciding whether an AI-prepared study guide is ready to publish. Source Desk imports three short, attributed paraphrases of the public group-project brief, ranks them against the reader’s request, and generates a draft with claim-level citations. An editor opens the current original passages, records a reason, and approves or returns the draft. Public readers see approved guides with their sources and decision notes.

[Hosted system](https://portfolio.bombayv.com/team/) · [BombayV’s contribution article](https://portfolio.bombayv.com/articles/group.html) · [Source manifest](../sources/manifest.json) · [Setup](setup.md) · [Final review issue](https://github.com/BombayV/is373-group-project/issues/2).

## Vector choice and source trace

The implementation follows the agreed PostgreSQL/pgvector choice. Jina turns source passages and questions into 768-dimensional vectors. The cosine-distance operator selects two of the three source summaries; Groq receives that context and drafts structured claims that must name a retrieved source ID. PostgreSQL also stores draft versions, source snapshots, sessions, review events, and publication state.

A graph could represent source-version and claim relationships explicitly, but the current small passage collection and natural-language briefing task fit vector retrieval plus relational review records. No benchmark establishes vector superiority. The shared workflow adds editorial decisions, corrections, and a reusable approved output to the model response.

The source “Educational-content publishing” points to the original brief’s “Choose a bounded problem” section. Its imported paraphrase retains the requirement for human approval. The output links each claim to the original source, with the exact imported text and hash available for inspection. Hashes detect changed imported snapshots. Detecting arbitrary edits to an upstream page still requires reopening and checking that page.

## Checks and improvement

The isolated workflow suite covers anonymous draft privacy, write permissions, self-approval prevention, source confirmation, stale versions, return reasons, unknown citations, edit withdrawal, changed source snapshots, and concurrent review decisions. Tests use synthetic fixtures in a separate PostgreSQL database. They are distinct from live model and public HTTPS evidence.

A source-change concern from the planning discussion led to a stronger publication boundary. A changed imported source withdraws affected output; the previous version cannot remain public, and a fresh current-source draft and review are required. Revision numbers and database row locks also prevent one reviewer from silently overwriting another decision.

Ten isolated tests passed. [Executed checks](checks.json) and [hosted API evidence](hosted-evidence.json) distinguish synthetic workflow tests from real Jina import, Groq draft generation, and public HTTPS checks. The hosted editor sign-in and queue returned 200; anonymous draft detail returned 404 and anonymous queue/write returned 401. The initial API evidence records the then-private draft. BombayV subsequently reported publishing it; a public API check confirmed version 2 is published under reviewer account BombayV. [Publication evidence](publication-evidence.json) preserves the actual note, claims, source snapshots, and stored timestamp. [Issue #2](https://github.com/BombayV/is373-group-project/issues/2) records his completed publication step. Teammate live review, resulting feedback/change and retest remain pending.

## Contributions and help

- Jiyeon Choi prepared the original source trace, retrieval comparison, and citation story with AI assistance. No new runtime tests or code are attributed to her without her report.
- BombayV scoped and coordinated the plan with AI help and requested this hosted implementation. The portfolio article identifies the planning contribution and subsequent review actions when actually performed.
- AI implemented the application, database, interface, authentication, test suite, and deployment under the user’s direction. AI technical checks are labeled separately from human source review.

Each teammate needs to state their own actual contribution in their own article and in Group Improve. The issue requests real observations, a decision, a change when warranted, and a retest. No grade or independent understanding is inferred from passing checks or account activity.

## Improve

Jiyeon’s classmate found reviewer access frustrating because there was
no account-creation option, only operator-provisioned editor sign-in.

In Jiyeon’s separately hosted copy of the team system, self-registration
was added. New users choose their own login, and the site owner grants
reviewer access separately.

On the retry, reviewer account m checked the revised guide’s sources
and approved it. Version 6 was then confirmed publicly accessible
without signing in.

- [Review issue and feedback](https://github.com/BombayV/is373-group-project/issues/2)
- [Published guide and review history](https://jiyeonchoi.xyz/team/?guide=940c0719-0497-4cbf-a284-964f631ccbd9)
- [Deployment code](https://github.com/jec87/is373_fall2026/tree/main/source-desk)
- [Setup and account documentation](https://github.com/jec87/is373_fall2026/blob/main/docs/source-desk-accounts.md)
- [Successful checks and deployment](https://github.com/jec87/is373_fall2026/actions/runs/49659511596)

AI assisted with implementation, debugging, tests and documentation.
These results apply to Jiyeon’s deployment of the team code.
