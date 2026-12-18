# Market Requirements: PolicyDesk

PolicyDesk exists so staff can get fast, verifiable policy answers from documents they are permitted to read, without flooding HR, IT, or Finance with repeat questions.

> **Evidence status:** Live user interviews have not yet been recorded in this repository. All market, behavioral, and pilot target numbers below are marked **[ASSUMED]** unless directly observed in the codebase (**[MEASURED]**).

## The Problem and Current Workarounds
Employees regularly need quick answers to operational rules (leave, travel, passwords, on-call, vendor payment limits). Today they either skim long policy documents themselves or ping HR, IT, or Finance colleagues directly in chat or email. That wastes employee time, creates inconsistent answers depending on who replies, and forces support staff to answer identical questions repeatedly.

## Who the Users Are
| User | What they need | Current workaround & pain |
| --- | --- | --- |
| **Employee** | A short, accurate answer backed by an exact policy citation (`[ASSUMED]`) | Searches shared folders or messages support and waits (`[ASSUMED]`) |
| **Support agent** | Fewer repetitive policy questions and cleanly routed tickets (`[ASSUMED]`) | Answers the same policy questions daily and manually re-routes unclear requests (`[ASSUMED]`) |
| **Administrator** | Strict department/tenant access control, predictable AI spend, and an audit trail (`[ASSUMED]`) | Has no unified view of who asked what, what documents changed, or what AI usage costs (`[ASSUMED]`) |

## Alternatives (Including Doing Nothing)
| Option | Strengths | Weaknesses |
| --- | --- | --- |
| **Do nothing** | `$0` `[ASSUMED]` added software cost | Lost employee and support hours continue (`[ASSUMED]`) |
| **Static FAQ or better folder search** | Low cost, deterministic results | Employees still read whole files; access rules across departments are awkward to maintain (`[ASSUMED]`) |
| **Buy an off-the-shelf SaaS assistant** | Fast initial rollout | Ongoing seat fees, external data residency, and harder to match custom department/audit rules (`[ASSUMED]`) |
| **Build PolicyDesk** | Enforces per-tenant and per-department permissions before retrieval, keeps an audit log, and runs offline or with pluggable models | Engineering maintenance and token/hosting cost (`[ASSUMED]`) |

## Product Intent
Give signed-in staff concise answers cited strictly from documents they are authorized to read; when no authorized document answers the question (or the AI model is unavailable), refuse safely or offer to draft a support ticket that is created only after user confirmation.

## What Success Looks Like (Pilot Targets)
Success will be judged after a `1`-month `[ASSUMED]` pilot with up to `50` `[ASSUMED]` users:
1. **Answer accuracy with proof:** At least `60%` `[ASSUMED]` of real pilot questions return a correct answer with a valid document/section citation. *(Current internal test baseline: `8` `[MEASURED]` seeded documents, `5` `[MEASURED]` demo user accounts, and `0.771` `[MEASURED]` macro F1 on the ticket triage holdout set.)*
2. **Reduced repeat workload:** Repeat policy questions sent to HR/IT/Finance drop by at least `30%` `[ASSUMED]` after `1` `[ASSUMED]` month.
3. **Zero permission leaks:** `0` `[ASSUMED]` answers reveal facts from documents outside the asking user's tenant or department access.

## When We Would Stop (Kill Conditions)
Stop or pause rollout if any of these occur during the pilot:
1. **Insufficient usefulness:** Fewer than `40%` `[ASSUMED]` of pilot questions get a correctly cited answer even after `2` `[ASSUMED]` rounds of document and retrieval fixes.
2. **Unresolved access leak:** Even `1` `[ASSUMED]` confirmed cross-tenant or cross-department data leak that cannot be reproduced, fixed, and covered by an automated test.
3. **Negative ROI:** Monthly hosting and model token costs exceed the estimated value of staff and support time saved (`[ASSUMED]`).

## Three Reasons This Idea Could Fail (and Cheap Tests)
1. **Policies are outdated or contradictory** -> *Cheap test:* Review the top `10` `[ASSUMED]` most-asked HR/IT/Finance questions against current docs with `1` `[ASSUMED]` support lead in `30` `[ASSUMED]` minutes before onboarding users.
2. **Users do not trust AI answers enough to stop messaging staff** -> *Cheap test:* Run a `1`-week `[ASSUMED]` shadow trial with `5` `[ASSUMED]` employees and ask if the citation alone was enough to act without double-checking in chat.
3. **Ticket routing or search misses real phrasing** -> *Cheap test:* Collect `20` `[ASSUMED]` real past helpdesk questions (scrubbed of personal data) and run retrieval + triage scoring before pilot launch.

## Interview Findings & Validation Plan
* **Status:** `0` `[MEASURED]` live user interviews recorded so far; replace `[ASSUMED]` tags above as interviews complete.
* **Questions for `5` `[ASSUMED]` staff interviews (users, workarounds, value, risk, cost):**
  1. Tell me about the last time you needed a company rule—where did you look first, and how long (`[ASSUMED]` target: under `10` minutes) did it take?
  2. When you got an answer, how did you verify it was current and trustworthy?
  3. What kind of mistake or missing detail would make you stop trusting an automated answer immediately?
  4. For support staff: roughly what share of weekly tickets are repeat policy questions you already documented?
  5. For admins: what data-residency, privacy, or monthly budget limit would block adoption?
