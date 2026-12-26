# Claude Code skill examples and prompts for SkillRefit

Personalize the final reply when working with Anthropic’s public skills. These examples use a local SkillRefit trial to remember your preferred headings, CSV columns or JSON keys.

[Setup and privacy](usage.md) · [Browser guide](https://haider1998.github.io/SkillRefit/skills.html) · [Offline replay](../bench/skill_guides.py)

Enable adaptive learning in a trusted project. For the ordinary learning path, use the teaching prompt in two separate sessions with different source material. Ask for the sample format directly in the final reply. Then ask the follow-up in a fresh session. Try the exception separately. For an ongoing preference, start the prompt with “From now on” to try learning from one matching reply.

The offline replay tests SkillRefit hooks using synthetic replies. It does not run Anthropic’s skills. SkillRefit checks the reply structure, not the contents of a binary file. A reminder cannot guarantee a result.

![Two matching sessions start a trial. Explicit exceptions skip the reminder.](../site/learning.svg)

## frontend-design · Review a checkout screen

[Anthropic’s frontend-design skill](https://github.com/anthropics/skills/tree/main/skills/frontend-design) · After building a checkout page, give the designer a consistent handoff. The reminder covers the written review. It cannot enforce the visual design.

**Teach in two sessions**

> For checkout reviews use Markdown headings Layout, Contrast, Open Questions.

**Sample final reply**

```text
## Layout
Single column
## Contrast
Check the disabled button
## Open Questions
Can guests pay?
```

**Follow-up** — Draft a checkout review for mobile.

**Skip the reminder** — Draft a checkout review for mobile as plain text this time.

## internal-comms · Turn meeting notes into actions

[Anthropic’s internal-comms skill](https://github.com/anthropics/skills/tree/main/skills/internal-comms) · Give a study group or product team a recap that names who is responsible for each follow-up.

**Teach in two sessions**

> For meeting recaps use Markdown headings Decisions, Next Steps, Owners.

**Sample final reply**

```text
## Decisions
Launch on Friday
## Next Steps
Send invitations
## Owners
Maya
```

**Follow-up** — Draft our team meeting recap.

**Skip the reminder** — Draft our team meeting recap as plain text this time.

## xlsx · Prepare travel expenses for a spreadsheet

[Anthropic’s xlsx skill](https://github.com/anthropics/skills/tree/main/skills/xlsx) · Before importing expenses into a workbook, ask for the CSV text in the reply. SkillRefit reads the header there. It cannot inspect a saved workbook.

**Teach in two sessions**

> For travel expenses use CSV columns Date, Vendor, Amount.

**Sample final reply**

```text
Date,Vendor,Amount
2026-05-01,Metro,12
```

**Follow-up** — Prepare travel expenses for Berlin.

**Skip the reminder** — Prepare travel expenses for Berlin as plain text this time.

## pptx · Plan a leadership slide deck

[Anthropic’s pptx skill](https://github.com/anthropics/skills/tree/main/skills/pptx) · Agree on the outline before building the slides. Ask for the outline as Markdown in the chat. The slide master and visual theme remain under your control.

**Teach in two sessions**

> For investment proposals use Markdown headings Problem, Evidence, Ask.

**Sample final reply**

```text
## Problem
Slow onboarding
## Evidence
Three extra steps
## Ask
Fund a pilot
```

**Follow-up** — Outline the next investment proposal.

**Skip the reminder** — Outline the next investment proposal as plain text this time.

## pdf · Extract a supplier invoice from a PDF

[Anthropic’s pdf skill](https://github.com/anthropics/skills/tree/main/skills/pdf) · After reading a sample invoice, return the fields as JSON in the reply. Check the amounts against the source yourself. The hook checks the key order only.

**Teach in two sessions**

> For supplier invoices use JSON keys supplierName, currency, totalDue.

**Sample final reply**

```text
{
  "supplierName": "Sample Mill",
  "currency": "USD",
  "totalDue": "120"
}
```

**Follow-up** — Summarize the supplier invoice for May.

**Skip the reminder** — Summarize the supplier invoice for May as plain text this time.

## webapp-testing · Hand off a browser regression

[Anthropic’s webapp-testing skill](https://github.com/anthropics/skills/tree/main/skills/webapp-testing) · After a local browser check, capture enough detail for a teammate to reproduce a bug. The reminder structures the report and makes no judgment about test coverage.

**Teach in two sessions**

> For browser regressions use Markdown headings Reproduction, Expected, Observed.

**Sample final reply**

```text
## Reproduction
Open the basket
## Expected
Two items
## Observed
Empty state
```

**Follow-up** — Document the browser regression on mobile.

**Skip the reminder** — Document the browser regression on mobile as plain text this time.

## doc-coauthoring · Review a manufacturing procedure

[Anthropic’s doc-coauthoring skill](https://github.com/anthropics/skills/tree/main/skills/doc-coauthoring) · When editing a factory procedure with a colleague, end with a short review that separates the proposed change from remaining concerns.

**Teach in two sessions**

> For procedure reviews use Markdown headings Change, Reason, Risks.

**Sample final reply**

```text
## Change
Label each batch
## Reason
Improve traceability
## Risks
Printer downtime
```

**Follow-up** — Draft a procedure review for packaging.

**Skip the reminder** — Draft a procedure review for packaging as plain text this time.

## skill-creator · Compare two versions of a skill

[Anthropic’s skill-creator skill](https://github.com/anthropics/skills/tree/main/skills/skill-creator) · Use Skill Creator for the evaluation. Ask for a consistent summary of its results. SkillRefit learns the headings and leaves the tested skill untouched.

**Teach in two sessions**

> For skill evaluations use Markdown headings Baseline, Result, Regressions.

**Sample final reply**

```text
## Baseline
Six passes
## Result
Seven passes
## Regressions
One shorter answer
```

**Follow-up** — Summarize our newest skill evaluation.

**Skip the reminder** — Summarize our newest skill evaluation as plain text this time.
