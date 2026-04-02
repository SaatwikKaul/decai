# LESSONS.md

## Purpose

This document records recurring lessons and guardrails for the current architecture phase of Decision Intelligence Copilot.

The current phase is defined by:
- workspace-centered state
- specialist-agent ownership
- DuckDB-backed analysis
- deterministic evidence generation
- explicit handoffs
- bounded critique

This file exists to prevent the repo from drifting back into stale assumptions.

---

## Current Standing Lessons

## 1. Deterministic Tools Remain Core Assets

The earlier phase proved that deterministic tools are the trust layer of the product.

Rule:
- preserve and extend deterministic loading, profiling, querying, transformation, comparison, chart-prep, and evidence-packaging tools.

## 2. Workspace State Matters More Than Stage State

The product needs durable analytical context, not a heavy stage machine.

Rule:
- prefer explicit workspace artifacts over workflow-stage bookkeeping.

## 3. The Source Dataset Should Remain Immutable

Mutating the original upload makes the system harder to trust and harder to reason about.

Rule:
- preserve the uploaded CSV as the immutable source dataset and apply changes only to working dataset versions.

## 4. Working Dataset Versions Need To Be Explicit

Transformations are part of the product, so they must be visible and traceable.

Rule:
- always track the current working dataset and maintain a transformation history.

## 5. Broad Specialist Agents Are Enough For The MVP

The product does not need many narrow agents to feel agentic.

Rule:
- keep the agent set small and broad until the product proves a real need for further specialization.

## 6. The Router Should Not Micromanage Every Step

Centralized routing for every transition makes the system less agentic and more artificial.

Rule:
- keep the router focused on the first assignment and only revisit it when re-coordination is truly needed.

## 7. Handoffs Must Be Meaningful And Explicit

Ownership changes are part of the product behavior, not hidden runtime detail.

Rule:
- every handoff should preserve who handed off, who received it, why, and what context was passed.

## 8. Active Ownership Should Persist Across Turns

The product feels less agentic when ownership is implicitly reset every turn.

Rule:
- the currently active specialist should remain the owner across user turns until explicit handoff or task completion.

## 9. Chat History Is Product State

This product is no longer a one-shot run wrapper around a dataset.

Rule:
- preserve conversation history, active owner, and workspace artifacts together across the full session.

## 10. Avoid Giant Workflow Tools

Large one-click tools hide the analytical path and reduce specialist ownership.

Rule:
- prefer small composable tools and let the active agent decide which tool to call next.

## 11. Overbuilt Runtime Machinery Is Not The Product

The repo gets harder to reason about when runtime structure becomes more important than analytical behavior.

Rule:
- keep orchestration lightweight and do not turn the repo into a graph-engineering exercise.

## 12. DuckDB Should Strengthen Analysis, Not Widen Scope

DuckDB helps make local structured analysis stronger.
It does not justify turning the repo into a full platform.

Rule:
- use DuckDB to improve local queryability and traceability, not to widen the MVP into connector sprawl.

## 13. Pandas Still Matters, But As Support

The earlier phase proved that Pandas is useful, but the new phase should not remain Pandas-only by default.

Rule:
- use DuckDB as the primary query substrate and Pandas as supporting infrastructure for shaping, chart prep, and evidence packaging.

## 14. Critique Should Remain Bounded

An always-on critic makes the system noisy and expensive.

Rule:
- keep critique near the end of the task, allow at most one bounded reconsideration request, and then finalize or fail clearly.

## 15. Do Not Auto-Finalize Every Turn

The product loses continuity when every turn is treated like a complete analytical run.

Rule:
- preserve the workspace conversation across turns and generate reports only when explicitly requested.

## 16. Summarized Workspace Context Beats Raw State Dumps

Agents need enough context to act well, not the entire raw workspace on every turn.

Rule:
- preserve the full structured workspace in system state, but pass agents a bounded summarized view of relevant context.

## 17. Fail Clearly Instead Of Faking Capability

Forcing unsupported requests into plausible-looking answers damages trust.

Rule:
- stop clearly when the request exceeds current tool or workspace support.

## 18. Preserve The Foundation Phase Instead Of Restarting Casually

The earlier phase created useful groundwork.

Rule:
- preserve the useful foundation phase and refactor forward from it rather than restarting for aesthetic reasons.

## 19. Keep The UI Thin And Artifact-Focused

The value of the UI is in showing workspace state, evidence, handoffs, critique, and the final artifact.

Rule:
- do not let the UI turn into the main engineering project.

## 20. Pending Confirmation Is Part Of The Trust Model

Material data changes should not be treated as a minor UX detail.

Rule:
- preserve explicit pending confirmation state for guarded transformations until the user approves or denies the action.

## 21. Destructive Transformations Need Guardrails

Trust drops quickly when agents silently make material data changes.

Rule:
- require explicit guardrails for destructive working-dataset operations and preserve confirmation state when they occur.

## 22. Docs Must Reset Cleanly When Architecture Resets

Small doc edits on top of stale assumptions create long-term confusion.

Rule:
- when the architectural center changes, rewrite the docs coherently rather than patching the old worldview lightly.

---

## Anti-Patterns To Watch For

These are signs the repo is drifting:

- stage bookkeeping grows faster than workspace value
- agents are wrappers around giant predetermined workflow tools
- the router becomes the controller for every action
- handoffs exist for theater rather than ownership clarity
- the original dataset is mutated directly
- DuckDB is added but the tool layer remains opaque
- Pandas-only habits keep the app from becoming a true local analytical workspace
- runtime structure becomes more complex than the analytical behavior it supports
- the project drifts into DB-GPT-style platform breadth

---

## Update Rule

When adding or revising a lesson:
- keep it short
- make it implementation-oriented
- write it as a future rule
- remove stale lessons when the architecture changes
