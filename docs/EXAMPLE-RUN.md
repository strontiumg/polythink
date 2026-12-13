# Observed one-task comparison

This is a small, qualitative example from one Codex session, not a benchmark result. It demonstrates that the three approaches can produce different work products; it does not establish that PolyThink is better.

## Task and controls

Prompt used for all arms:

> Choose a minimal, accessible one-page landing-page layout for a new developer tool. Constraints: mobile-first, no paid services, one developer, one day. Give the layout and implementation priorities.

All arms received the same prompt and no browsing or external tools. This was a low-stakes planning task, so it is an example run rather than a recommendation to use FOCUS for routine work.

## Arm A — direct single-agent answer

One agent proposed six sections: header, hero, use case, quick start, trust details, and footer. It prioritized semantic HTML, system fonts, keyboard focus, contrast, and mobile layout checks.

## Arm B — single-agent self-critique

The same task was answered once, critiqued, and revised by one agent. The first draft proposed a feature list, screenshot, testimonials, pricing, FAQ, and footer. Its self-critique removed unnecessary sections, rejected a framework as extra setup, and made accessibility and implementation order concrete. The revised plan used four sections (header, hero, three features, footer), semantic HTML/CSS, no framework, and a narrow-screen and keyboard check.

## Arm C — independent specialist passes

Three native specialist sessions answered independently:

1. **UX:** four sections (header, hero with quick-start command, three features, footer); avoid unsupported claims; include a real usage example.
2. **Accessibility:** add a skip link; semantic landmarks and headings; visible focus, contrast, descriptive links, touch targets; test keyboard flow and narrow layouts.
3. **Delivery:** use only existing assets; skip framework, animation, testimonials, pricing, FAQ, and unnecessary navigation; prioritize the hero/CTA and verify claims before publishing.

The Lead's synthesis was a four-section, one-column page using semantic HTML/CSS, a plain-language benefit, one primary CTA, up to three concrete features, and docs/source/license links. The highest-value review finding was to omit testimonials and performance claims without evidence. Accessibility review additionally called out a skip link and touch-target checks.

This sample did **not** run the full FOCUS rebuttal cycles or three blind judges. The Lead also did not save a Plan v0 before seeing the specialist outputs. Treat Arm C as a reduced independent-panel trial, not a completed PolyThink FOCUS execution.

## Measurements and limits

- External provider API calls: 0; no separate provider was configured or called.
- Provider spend: $0 for external API calls in this trial. This does not estimate any host subscription or compute cost.
- Token counts and host-billed cost: unavailable from the session interface.
- Wall-clock time: not recorded.
- Independent blinded scores: not collected.

Do not use this one qualitative comparison as evidence of general quality, savings, conversion, accessibility compliance, or superiority. The repeatable three-arm protocol is in [the benchmark guide](../skill/benchmarks/README.md).
