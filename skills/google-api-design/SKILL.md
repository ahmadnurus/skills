---
name: google-api-design
description: Design, review, and evolve APIs using Google's AIP guidance (google.aip.dev), with gRPC/proto surfaces and HTTP/JSON transcoding by default. Use this skill whenever the user asks to design an API, model resources and methods, write or review .proto service definitions, apply Google API style or AIP rules, prepare an API design review, or make architecture decisions about API surface, versioning, pagination, errors, long-running operations, or service boundaries — even if they never say "AIP" explicitly.
---

# Google API Design (AIP)

Turn a product problem into a coherent, resource-oriented API surface that feels like the rest of Google's APIs, and explain the reasoning behind every significant choice.

The core insight of AIP is that the API surface is a user interface. Structure it around individually named resources (nouns) and a small set of consistent methods (verbs), then use established patterns for the recurring hard parts. This makes the API learnable, automatable for clients, and cheap to evolve. Referencing the AIP number alongside decisions lets reviewers verify intent instead of guessing.

## Scope and defaults

- **Authoritative source:** the AIPs at `https://google.aip.dev/`. Bundled notes in `references/` are condensed summaries, not the canonical text. When a task calls for strict compliance, a precise rule, or the latest state of an AIP, fetch the canonical page (or its raw Markdown at `https://raw.githubusercontent.com/aip-dev/google.aip.dev/master/aip/general/NNNN.md`).
- **Default target:** protobuf/gRPC service definitions with `google.api.http` annotations for HTTP/JSON transcoding (AIP-127). If the user needs REST/OpenAPI only, translate the same resource model, but say explicitly which proto-specific rules do not apply.
- **Adjacent architecture:** service boundaries, data ownership, and system evolution are real design concerns, but they are *not* AIP rules. Give this advice in a clearly labeled section so it is not mistaken for canonical guidance.
- **Compliance level:** ask whether the API must be strictly AIP-compliant or merely AIP-inspired. If the user does not care, assume AIP-first with documented deviations.

## Workflow

Follow this order. Resist jumping to RPC names or proto code before the resource model is settled — method shape is a consequence of the resource model.

### 1. Establish the design context

Collect only what changes the design:

- What capability are we exposing, to whom, and with what stability expectations (alpha/beta/GA, internal/public)?
- Is this greenfield, an extension of an existing API, or a redesign of an existing surface?
- Are there existing conventions, schemas, or naming precedents to honor?
- What are the constraints: latency, consistency, authorization model, scale, migration path?

If information is missing but not blocking, proceed with explicit assumptions listed at the top of the design doc. Ask only about decisions that would be expensive to reverse.

### 2. Model the resources

Read `references/resource-model.md` before shaping resources.

- Extract the nouns users actually think about. Do **not** mirror the database schema; that couples the public surface to storage details.
- For each resource write down: type name, singular/plural, resource name pattern, canonical parent, fields, and child collections.
- Check the hierarchy forms a directed acyclic graph, with one canonical parent per resource (AIP-121, AIP-124). Break cycles by referencing by name instead of nesting.
- Every non-singleton resource needs `Get` and `List` so clients can observe the result of a mutation (AIP-121, AIP-131, AIP-132). A singleton has no `List`.
- Decide which resources are genuinely top-level versus nested. Prefer the shorter nested collection name when the parent prefix is redundant, but keep the resource *type* name unchanged (AIP-122).
- Decide whether each resource is declarative-friendly (user-settable IDs, `Update` with field masks, steady-state after mutations) or operational (imperative custom methods). Read AIP-128/129 if this matters.

### 3. Name resources and references

- Resource names alternate plural collection identifiers and resource IDs: `publishers/123/books/les-miserables`. Use lowercase `camelCase` plural collection IDs and DNS-safe characters for IDs (AIP-122).
- The resource message's first field is `string name = 1` with an `google.api.resource` annotation declaring `type` and `pattern`, plus `IDENTIFIER` field behavior (AIP-122, AIP-123, AIP-203).
- `name` is reserved for the resource name. Use `display_name`, `title`, etc. for human-readable labels. Use a specific term instead of overloading generic words.
- Requests that act on one resource take `string name` first; requests on a collection take `string parent` first. Annotate both with `google.api.resource_reference` (child_type when multiple parent types are possible).
- Reference other resources by their resource name string, not by embedding the resource message. Use an `_id` suffix only when the bare ID is strictly necessary.

### 4. Choose methods in AIP order

Read `references/methods.md` before defining RPCs. Choose in this order (AIP-130):

1. Standard collection/resource methods: `Get`, `List`, `Create`, `Update`, `Delete`.
2. Standard batch or aggregate methods when callers need many resources by name or across collections.
3. Custom methods only when a standard method cannot express the operation cleanly (state transitions, transactions, stateless computations).
4. Streaming methods last.

For each RPC, specify:

- RPC name, request/response message names (`<Verb><Resource>Request/Response`), method signature, and `google.api.http` annotation.
- HTTP verb and path derived from the resource pattern: `GET` on a resource or collection, `POST` on a collection for create, `PATCH` with `update_mask` for update, `DELETE` for delete, `POST` with a `:verb` suffix for custom methods. Use `body: "*"` where the AIP requires it (AIP-127).
- Request and response fields with exact standard names: `parent`, `name`, `resource`, `resource_id`, `update_mask`, `page_size`, `page_token`, `next_page_token`, etc.
- Expected errors and idempotency. Return `NOT_FOUND` for a missing resource, `PERMISSION_DENIED` when access is denied, `INVALID_ARGUMENT` for malformed input, `ALREADY_EXISTS` for duplicate IDs (AIP-193).

Use a long-running operation when work outlives a single request (AIP-151); use the jobs pattern when the resource itself represents ongoing work (AIP-152). Do not invent a custom polling field when an established pattern exists.

### 5. Design fields and common patterns

Read `references/fields-and-types.md` and `references/patterns.md` as relevant.

- Reuse standard fields (`create_time`, `update_time`, `uid`, `etag`, `display_name`) rather than inventing synonyms (AIP-148).
- Add field behavior annotations (`REQUIRED`, `OUTPUT_ONLY`, `IMMUTABLE`, `IDENTIFIER`, etc.) so clients and documentation generators can reason about the surface (AIP-203).
- Use well-known types for time, duration, quantities, and money; follow enum conventions including a meaningful zero value (AIP-126, AIP-141–145).
- Add optional patterns only when there is a real need: pagination is required for `List`; filtering, ordering, field masks, partial responses, soft delete, revisions, import/export, and batch methods are additions with long-term commitments. Adding them later is usually safe; removing them is breaking. State why each one is present.
- Mark sensitive fields explicitly and avoid putting secrets in resource names or logs (AIP-147).

### 6. Architect the surrounding system (labeled separately)

This is general software architecture advice informed by the API design, not AIP doctrine. Keep it in its own section of the design doc.

- Align service boundaries with resource ownership: the service that owns a resource is the one that answers `Get` and enforces its invariants.
- Separate management/configuration plane from data/operations plane where they have different lifecycles or authorization (AIP-111 is the AIP concept; the rest is architectural judgment).
- Decide where cross-resource invariants live. Prefer references and explicit workflows over distributed transactions hidden inside a standard method.
- Consider consistency, idempotency, retries, rate limiting, observability, and the migration path from any existing surface.
- Note what is deliberately deferred and why.

### 7. Plan for evolution

Read `references/versioning-and-polish.md`.

- Never reuse field numbers or repurpose fields; add new fields/names instead. Changing resource name patterns or method signatures has client-visible consequences (AIP-180).
- Pick and document a versioning strategy and stability level (AIP-181, AIP-184, AIP-185).
- Write useful American English comments for every message, RPC, and field. Comments are the API documentation (AIP-192).
- For every intentional deviation from an AIP, add a proto comment prefixed `aip.dev/not-precedent` explaining the reason, and list it in the design doc (AIP-100, AIP-200). Reviewers need to distinguish a mistake from a deliberate tradeoff.

## Output

By default, produce three artifacts in the user's chosen output directory:

1. `design-doc.md` — fill `assets/design-doc.md`. Include the resource hierarchy, method matrix, field decisions, HTTP mappings, error strategy, architecture notes, open questions, and a citation for each non-obvious decision.
2. `service.proto` (or a domain-specific name) — fill `assets/service.proto` with real messages, RPCs, annotations, and comments. Keep it consistent with the design doc.
3. `review-checklist.md` — fill `assets/review-checklist.md` with the self-review results, including deviations and unresolved items.

If the user asked for a **review** instead of a new design, produce findings grouped by severity with the relevant AIP link for each, plus a corrected proto/design section. If they asked only for a decision or a small change, answer directly and skip the artifacts.

Include canonical AIP links in outputs, e.g. `[AIP-122](https://google.aip.dev/122)`, rather than bare rule names.

## Self-review before finishing

Read `assets/review-checklist.md` and verify the actual artifacts against it. In particular:

- [ ] Every resource has `name`, a resource annotation, and a valid pattern; `Get` and `List` exist where required.
- [ ] Method choice follows AIP-130's order; custom methods are justified.
- [ ] Standard method request/response shapes and HTTP annotations match the AIPs.
- [ ] Field numbers are unique and never reused; field behaviors are annotated.
- [ ] `List` has `page_size`/`page_token` and returns `next_page_token`.
- [ ] Errors, long-running work, and authorization follow established patterns.
- [ ] Deviations are documented with `aip.dev/not-precedent` and rationale.
- [ ] Design doc, proto, and checklist agree with each other.

## Reference routing

Load only the references relevant to the current decision, then return to this workflow.

| Need | Read |
| --- | --- |
| Resources, names, hierarchy, associations, singleton, planes, declarative-friendly | `references/resource-model.md` |
| Method selection, standard/custom/LRO/batch methods | `references/methods.md` |
| Field naming, standard fields, field behaviors, types, units, states | `references/fields-and-types.md` |
| Pagination, filtering, field masks, partial responses, revisions, soft delete, auth, unreachable resources | `references/patterns.md` |
| Compatibility, versioning, transcoding, naming, docs, errors, retries, design review, precedent | `references/versioning-and-polish.md` |

For a precise or current rule, fetch the canonical AIP page instead of relying on the summary.
