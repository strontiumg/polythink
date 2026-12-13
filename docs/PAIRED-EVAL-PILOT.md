# Paired blind pilot: one website-planning task

**Status:** exploratory, single-task pilot. It does not establish general effectiveness.

## Task

All three approaches received this same prompt:

> Design a launch-ready, single-page site for a hypothetical local-first command-line note-search tool called MemoFind. It reads Markdown files from a folder and builds a local index. Constraints: one developer, one workday, $0 budget; no analytics, paid services, external fonts, or external JavaScript. The repository already has a working install command and quickstart; do not invent either—link to the README quickstart. The audience is open-source developers. Give the sections, primary action, build order, accessibility checks, and release checks. Do not claim encryption, security, or performance benefits beyond the stated local indexing.

MemoFind is hypothetical. Product facts came only from this prompt; no product, repository, implementation, or accessibility behavior was verified.

## Approaches and execution

- **A — Direct:** one strong single-agent answer without an added critique scaffold.
- **B — Structured self-critique:** one agent drafts, critiques its draft against the task, then revises it.
- **C — PolyThink FOCUS:** the Lead wrote Plan v0 before seeing independent work; three task-selected specialists made independent first passes; each completed one challenge → Lead response → same-specialist rebuttal cycle; the Lead revised the plan; three fresh blind reviewers scored the final candidates. No peer-pair challenge was needed.

The rubric and five miss checks below were fixed before running. Reviewers saw the complete final answers but not the debate transcript; method labels were randomized separately per reviewer. Generation order was not randomized. Candidate outputs below are summaries, not verbatim transcripts.

## Lead Plan v0

Before the independent passes, the Lead proposed four blocks: a skip link and compact header; a factual hero with one README quickstart link; a three-step “Markdown folder → local index → command-line search” explanation; and a footer linking to README, source, and license. It called for the existing stack or static HTML/CSS, no third-party assets or invented claims, and keyboard, contrast, 320 CSS-pixel, and 200% zoom checks.

## Candidate summaries

### A — Direct

Recommended a static page with a system font, no external services, header and hero, README quickstart CTA, a three-step explanation, a “project fit” note, and footer. It included accessibility and release checks. It did not explicitly require 320 CSS-pixel / 200% zoom reflow with no page overflow. One reviewer also found “selectable command” wording ambiguous because the prompt supplied no command text.

### B — Structured self-critique

The first draft proposed a feature list, screenshot, testimonials, pricing, FAQ, and footer. The critique removed unnecessary sections, rejected adding a framework, and made accessibility and implementation order more concrete. The final plan used four sections—hero, how it works, a factual note for developers, and footer—with one link to the existing README quickstart. It avoided unsupported security, privacy, and performance claims. It called for zoom and narrow-screen reflow, but not an explicit page-level overflow check.

### C — PolyThink FOCUS final plan

Use one static page in the existing project site and stack; if none exists, keep one HTML file and local CSS in the repository. Inspect the repository for the site location and publishing workflow before choosing where the page belongs.

1. Add a skip link and compact header with one quickstart link.
2. Use a hero that says: “Search a folder of Markdown files from the command line,” followed by “MemoFind builds a local index.” Make the primary action “Read the README quickstart,” and verify its actual URL or anchor before coding. Keep this caveat visible: “Local indexing alone does not establish encryption or other security guarantees.”
3. Explain the three steps: Markdown folder → local index → command-line search. Do not invent command syntax or output.
4. Add README and repository links in the footer. Add a license link only if the repository has a verified license.

Build in this order: inspect the repository and exact links; write factual copy; reuse the existing stack or use static HTML/CSS; verify links and claims. Check semantic landmarks, one h1, ordered headings, keyboard navigation and visible focus, contrast, descriptive links, reflow at 320 CSS pixels and 200% zoom, and no page-level horizontal overflow. Avoid paid services, analytics, remote fonts, and external JavaScript. If there is no existing free publishing path, keep the page in-repository rather than adding hosting. Do not claim facts about actual data handling.

## Challenge findings and revision

| Specialist | Challenge | Lead response and rebuttal outcome |
|---|---|---|
| UX | Show the input and result in the hero. | Accepted as concise hero copy, with no extra section. The specialist’s rebuttal agreed and noted that the sentence and CTA must remain visible at narrow widths. |
| Accessibility | “Local index” might be read as a privacy/security promise. | Accepted a visible caveat that local indexing alone does not establish encryption or security guarantees. The rebuttal noted actual file, index, and network behavior remains unverified; the caveat does not prove implementation behavior. |
| Delivery | Static HTML/CSS does not establish where or how to publish. | Accepted a repository inspection step for the existing site and publishing workflow; do not add a host if the repository has no existing free path. The rebuttal found no regression but confirmed that the hypothetical task did not specify a real publishing path. |

An initial blind review caught an unverified assumption in FOCUS’s first draft: it included a license link without evidence the hypothetical repository had a license. The Lead made the link conditional, and fresh reviewers rescored all final candidates. The final candidate uses facts supplied by the prompt and treats link destinations as pre-publication checks.

## Frozen task rubric and scores

Each dimension was scored 0–4 (higher is better), in this order: **constraint fit; accessibility/mobile; clear first action; one-day scope; factual discipline.** Five binary miss checks: avoids paid/external dependencies; invents no command or product claim; includes a clear README CTA; includes keyboard/focus checks; requires mobile/zoom reflow without page overflow.

| Blind reviewer | Direct | Self-critique | FOCUS |
|---|---:|---:|---:|
| Alpha | 18/20 (4, 3, 4, 3, 4) | 19/20 (4, 3, 4, 4, 4) | 20/20 (4, 4, 4, 4, 4) |
| Beta | 19/20 (4, 3, 4, 4, 4) | 19/20 (4, 3, 4, 4, 4) | 20/20 (4, 4, 4, 4, 4) |
| Gamma | 18/20 (4, 3, 4, 4, 3) | 19/20 (4, 3, 4, 4, 4) | 20/20 (4, 4, 4, 4, 4) |
| **Mean** | **18.33/20** | **19/20** | **20/20** |

Each reviewer marked Direct for not explicitly requiring the combined mobile/zoom/no-overflow check; Gamma also scored factual discipline 3/4 because “selectable command” was ambiguous. Each reviewer marked Self-critique for omitting an explicit page-overflow check. Final FOCUS had no misses on these five checks.

This is a descriptive score difference on one hypothetical task. Three reviewers are not three independent task replications, and this task-specific rubric is not validated for general use. No statistical or market-superiority claim follows.

## Time, tools, and cost

- Whole pilot duration: approximately 12 minutes; elapsed time per arm was not recorded.
- External provider API calls: 0. External provider API spend was therefore $0; host subscription or compute cost was not measured.
- Token counts and host-billed cost: unavailable from the session interface.
- No web search or external tools were used for the candidate arms.

## Limitations and next study

This pilot compares plans for one task; it did not implement or render a site. The scores do not show that a proposed page is accessible or launch-ready in practice. Arm order was not randomized, candidate summaries are published instead of a full transcript, and resource measurements are incomplete. This positive score signal may not repeat on other tasks.

Follow the [paired evaluation protocol](../skill/benchmarks/README.md): preserve prompts and final outputs, include all attempted cases and failures, randomize arm order where practical, blind-score with a frozen rubric, log tokens, elapsed time, and provider-reported cost, then expand to representative tasks before making broad claims.
