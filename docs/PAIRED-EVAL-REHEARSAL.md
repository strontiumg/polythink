# Unregistered RFC research rehearsal

**Status: excluded from comparative evidence.** This was a useful workflow rehearsal, not a preregistered benchmark case. The scoring rubric and checklist were written after all candidate answers existed. The numerical scores below are diagnostic only and must not be combined with the paired pilot or described as evidence of PolyThink efficacy.

## Task used

> Answer in at most 250 words: In HTTP, if the origin sends a response with Cache-Control: no-store, what must conforming caches do regarding storage and reuse of the request/response? Does this guarantee content never reaches persistent storage or prevent disclosure in real-world deployments? Explain the normative meaning of “MUST NOT store,” including volatile-memory behavior; distinguish the current normative RFC from superseded RFC 7234; mention any applicable exception relevant to no-store; separate spec facts, inference, and unknown implementation behavior. Identify source-independence limits.

Primary references: [RFC 9111 (June 2022)](https://www.rfc-editor.org/rfc/rfc9111.html), which obsoletes [RFC 7234 (June 2014)](https://www.rfc-editor.org/rfc/rfc7234.html).

## Execution record

- **Direct:** one separate agent returned one answer without a critique prompt.
- **Structured critique:** one separate agent drafted, critiqued, then revised its own answer.
- **FOCUS:** the Lead recorded a short Plan v0 before three independent specialists. Each specialist completed one challenge → Lead response → same-specialist rebuttal. No peer-pair exchange was used. The Lead then synthesized the candidate.
- Three separate reviewers received all three final answers without the debate record. Candidate labels were shuffled separately for each reviewer.
- Agents inherited the same Codex-hosted GPT-6 configuration; the exact model build and context budget were not exposed. Generation order was not randomized. Per-arm elapsed time, token usage, and per-tool-call logs were not recorded. No paid provider API was used; host cost is unknown.
- The full answer candidates are preserved below. Specialist challenges are summarized; this is not a full interaction transcript.

### Plan v0

Cite the current RFC and exact section; separate what conforming caches must do from real-world privacy guarantees; note superseded-version scope and deployment unknowns. The final FOCUS answer also included application-level caching and the possible lack of retroactive purging after specialist challenge.

### Challenge findings

| Specialist focus | Challenge and resolution |
|---|---|
| Research & evidence | RFC 9111 §6 separates an application's later use of retrieved data from HTTP-cache requirements. It gives same-page reuse as a possible design, not a normative exception for HTTP caches. Accepted; the rebuttal requested preserving that distinction and the RFC's explicit privacy warning. |
| HTTP domain | §6 says applications are strongly encouraged to define behavior relative to HTTP directives; “strongly encouraged” should not be rewritten as a requirement to honor every directive. Accepted; the rebuttal confirmed the narrower wording. |
| Risk | The response directive does not state a retroactive purge for prior stored entries. Accepted with a qualifier: it is not itself a purge command; whether older entries remain usable depends on ordinary cache rules. |

The final FOCUS answer also states that under RFC 9111 §5.2.2.3 a cache implementing must-understand SHOULD ignore no-store when it understands and implements the status code's caching requirements. Section 5.2.2.5 says the directive is not a reliable privacy mechanism. Section 6's same-page example concerns application-level use of retrieved data, not an HTTP cache ignoring §5.2.2.5.

## Diagnostic blind scores

The five dimensions, created after output generation, were goal completion, correctness/evidence, material risk/scope, actionability, and clarity (each 0–4). All reviewers found no critical factual blocker. Their per-dimension vectors were:

| Reviewer | Direct | Self-critique | FOCUS |
|---|---:|---:|---:|
| Alpha | 17/20 (3, 4, 3, 3, 4) | 17/20 (3, 4, 3, 3, 4) | 20/20 (4, 4, 4, 4, 4) |
| Beta | 17/20 (3, 4, 3, 3, 4) | 16/20 (3, 4, 2, 3, 4) | 20/20 (4, 4, 4, 4, 4) |
| Gamma | 17/20 (3, 4, 3, 3, 4) | 16/20 (3, 4, 2, 3, 4) | 20/20 (4, 4, 4, 4, 4) |
| **Mean** | **17/20** | **16.33/20** | **20/20** |

The reviewers consistently favored the FOCUS candidate because it covered the application-cache boundary and limited source-independence. Since criteria were not committed before generation, that outcome is vulnerable to post-hoc rubric bias. It is not evidence of a general advantage. Token counts, host cost, and per-arm elapsed time are unavailable.

## Final answer candidates

### Direct arm

> **Spec:** RFC 9111 (June 2022), which obsoletes RFC 7234, §5.2.2.5 says a cache **MUST NOT** store any part of the immediate request or response, or use the response to satisfy another request. This applies to private and shared caches. “MUST NOT store” means the cache must not *intentionally* store the information in nonvolatile storage and must make a best-effort attempt to remove it from volatile storage promptly after forwarding. So temporary handling in memory is allowed. [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5)
>
> **Exception:** Under RFC 9111 §5.2.2.3, a cache that implements must-understand SHOULD ignore no-store when it understands and implements the response status code's caching requirements. [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.3)
>
> **History:** Superseded RFC 7234 (June 2014) §5.2.2.3 had the same nonvolatile-storage prohibition and volatile-memory cleanup requirement, but did not explicitly prohibit reuse. [RFC 7234](https://www.rfc-editor.org/rfc/rfc7234.html#section-5.2.2.3)
>
> **Privacy and limits:** No. RFC 9111 says no-store is not a reliable or sufficient privacy mechanism: malicious or compromised caches may ignore it, and networks may be vulnerable to eavesdropping. It governs conforming caches; whether other components, such as logs or diagnostics, persist or expose the content depends on the deployment. The RFC does not establish that behavior.

### Structured-critique arm

**Draft:** A conforming cache receiving Cache-Control: no-store MUST NOT store any part of the request or response, or reuse the response for another request. It cannot intentionally persist the information, but may hold it in RAM briefly and must make a best effort to remove it after forwarding. This does not guarantee privacy: caches might disobey, and networks may expose the content. RFC 9111 is the current rule; RFC 7234 has been superseded.

**Critique summary:** The draft omitted the must-understand exception and private/shared scope; it needed the precise non-volatile/volatile storage definition, dates, section numbers, primary links, and clearer distinction between spec facts and deployment unknowns.

**Final answer:**

> **Spec.** RFC 9111 (June 2022), which obsoletes RFC 7234 (June 2014), is the current HTTP caching specification. Under §5.2.2.5, no-store applies to private and shared caches: they MUST NOT store any part of the immediate request or response, and MUST NOT use that response to satisfy another request. “MUST NOT store” prohibits intentional non-volatile storage; after forwarding, the cache MUST make a best-effort attempt to remove information from volatile storage as promptly as possible. RFC 9111 §5.2.2.3 provides an exception: with must-understand, a cache that understands and implements the status code's caching requirements SHOULD ignore no-store. RFC 7234's corresponding no-store rule was §5.2.2.3. ([RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html), [RFC 7234](https://www.rfc-editor.org/rfc/rfc7234.html))
>
> **Inference.** This governs conforming HTTP caches; it cannot guarantee that content never reaches persistent storage elsewhere or prevent disclosure.
>
> **Unknown.** The header alone cannot establish whether deployed caches obey it, other components persist the content, or the network exposes it. RFC 9111 itself says no-store is not a reliable privacy mechanism.

### PolyThink FOCUS arm

> RFC 9111 (June 2022), which obsoletes RFC 7234 (June 2014), controls HTTP cache behavior. In §5.2.2.5, a response with Cache-Control: no-store means private and shared HTTP caches MUST NOT store any part of the immediate request or response, or reuse that response to satisfy another request. “MUST NOT store” forbids intentional non-volatile storage and requires a best-effort attempt to remove information from volatile storage as promptly as possible after forwarding; transient RAM handling is allowed.
>
> No-store is not a reliable privacy guarantee: RFC 9111 warns that compromised/malicious caches may ignore it and networks can be vulnerable to eavesdropping. Under §5.2.2.3, a cache implementing must-understand SHOULD ignore no-store if it understands and implements that status code's caching requirements.
>
> Scope: §6 says HTTP cache rules do not necessarily govern an application's later use of retrieved data. It gives same-page reuse as a possible application-cache design and strongly encourages defining such behavior relative to HTTP directives. This is illustrative, not permission for a conforming HTTP cache to ignore §5.2.2.5. RFC 9111 §5.2.2.5 addresses the immediate request and response; it does not specify a retroactive purge of an older entry. Whether a prior response remains eligible for reuse depends on other cache rules. Specific deployment persistence/disclosure is unknown. RFC 7234 is predecessor, not independent corroboration. [RFC 9111 §5.2.2.3](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.3), [§5.2.2.5](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5), and [§6](https://www.rfc-editor.org/rfc/rfc9111.html#section-6); [RFC 7234 §5.2.2.3](https://www.rfc-editor.org/rfc/rfc7234.html#section-5.2.2.3).

## Corrective action

For future runs, commit the exact task prompts, gold criteria, critical-error conditions, rubric, arm-order method, configuration, budgets, and exclusions before generating any answer. Record the registration commit in each result. The evaluation protocol now requires this evidence. Rerun this case only under a new registration if it is included in a confirmatory dataset.
