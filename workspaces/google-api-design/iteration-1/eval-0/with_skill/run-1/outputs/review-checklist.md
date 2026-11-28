# API Design Review Checklist: Issue Tracker API

Reviewer/Agent: google-api-design skill (self-review) · Date: 2026-11-28 · Version: v1

Mark each item pass, fail, or N/A. For every fail, link the canonical AIP and describe the fix. For every deliberate deviation, confirm there is an `aip.dev/not-precedent` comment in the proto and a rationale in the design doc.

## Resources and naming

- [x] **Pass** — Resources are user-facing nouns, not database tables or implementation types. ([AIP-121](https://google.aip.dev/121)) — `User`, `Organization`, `Project`, `Issue`, `Comment`, `AuditEvent`.
- [x] **Pass** — Resource hierarchy is acyclic and each resource has one canonical parent. ([AIP-121](https://google.aip.dev/121), [AIP-124](https://google.aip.dev/124)) — Parent chain is Organization → Project → Issue → Comment/AuditEvent; users are referenced by name.
- [x] **Pass** — Collection identifiers are lowercase `camelCase` plural nouns and unique within a name. ([AIP-122](https://google.aip.dev/122)) — `users`, `organizations`, `projects`, `issues`, `comments`, `auditEvents`.
- [x] **Pass** — Resource name patterns alternate collections and IDs; IDs are DNS-safe. ([AIP-122](https://google.aip.dev/122)) — Caller IDs documented as `^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$`.
- [x] **Pass** — Resource messages declare `google.api.resource` with `type`, `pattern`, `singular`, `plural`. ([AIP-123](https://google.aip.dev/123)) — All six resources annotated; `AuditEvent` uses `singular: "auditEvent"`, `plural: "auditEvents"`.
- [x] **Pass** — Every resource has `string name = 1` as `IDENTIFIER`; `name` is not used for display labels. ([AIP-122](https://google.aip.dev/122), [AIP-203](https://google.aip.dev/203)) — Human-readable labels are `display_name` and `title`.
- [x] **Pass** — Requests for single resources use `name`; collection requests use `parent`; both are annotated with `resource_reference`. ([AIP-122](https://google.aip.dev/122), [AIP-123](https://google.aip.dev/123)) — Collection requests use `child_type`; single-resource requests use `type`.
- [x] **Pass** — Cross-resource references use name strings rather than embedded resource messages. ([AIP-122](https://google.aip.dev/122)) — `Organization.members`, `Issue.assignee`, `Comment.author`, `AuditEvent.actor`.
- [x] **Pass** — Non-singleton resources support `Get` and `List`. ([AIP-121](https://google.aip.dev/121)) — Verified for all six resources; no singletons in this design.

## Methods

- [x] **Pass** — Method category order is respected: standard → batch/aggregate → custom → streaming. ([AIP-130](https://google.aip.dev/130)) — Standard methods first; `ArchiveIssue` is the only custom method; no streaming.
- [x] **Pass** — Every custom method has a concrete reason a standard method cannot express it. ([AIP-136](https://google.aip.dev/136)) — `state` is output-only, so archive is a state transition, not an edit.
- [x] **Pass** — RPC names and request/response message names match the standard suffixes. ([AIP-131](https://google.aip.dev/131)–[135](https://google.aip.dev/135)) — `Get`/`List`/`Create`/`Update`/`Delete` use the resource and `Request`/`Response` suffixes; standard methods return resources directly.
- [x] **Pass** — `Get`: `GET` on resource path, `name` field, `method_signature = "name"`. ([AIP-131](https://google.aip.dev/131)) — All six `Get` RPCs.
- [x] **Pass** — `List`: `GET` on collection path, `parent` for nested resources, `page_size`, `page_token`, `next_page_token`. ([AIP-132](https://google.aip.dev/132), [AIP-158](https://google.aip.dev/158)) — Top-level `ListUsers`/`ListOrganizations` have no `parent`, as allowed.
- [x] **Pass** — `Create`: `POST` on collection, `body: "<resource>"`, optional `<resource>_id`. ([AIP-133](https://google.aip.dev/133)) — `CreateIssue` uses `issue_id` and signature `"parent,issue,issue_id"`; duplicates are `ALREADY_EXISTS`.
- [x] **Pass** — `Update`: `PATCH` with `update_mask`, resource's `name` in path. ([AIP-134](https://google.aip.dev/134), [AIP-161](https://google.aip.dev/161)) — `PATCH /v1/{issue.name=...}`, `body: "issue"`, signature `"issue,update_mask"`.
- [x] **Pass** — `Delete`: `DELETE` on resource path; soft delete rules honored if present. ([AIP-135](https://google.aip.dev/135), [AIP-164](https://google.aip.dev/164)) — Hard delete only, `force` opts into cascade, children otherwise `FAILED_PRECONDITION`; no soft delete claimed.
- [x] **Pass** — Long-running work uses `Operation` ([AIP-151](https://google.aip.dev/151)) or the jobs pattern ([AIP-152](https://google.aip.dev/152)), not custom polling fields. — No long-running work in scope; no polling fields.
- [x] **N/A** — Batch methods follow the standard batch request/response shapes. ([AIP-231](https://google.aip.dev/231)–[235](https://google.aip.dev/235)) — No batch methods in v1; deferred in the design doc.

## Fields and types

- [x] **Pass** — Field names are `snake_case`, clear, and avoid arbitrary abbreviations. ([AIP-140](https://google.aip.dev/140), [AIP-202](https://google.aip.dev/202)) — No field-info formats needed.
- [x] **Pass** — Standard fields are reused with their canonical names and types. ([AIP-148](https://google.aip.dev/148)) — `name`, `display_name`, `title`, `create_time`, `update_time`, `etag`.
- [x] **Pass** — Field behaviors annotate required, output-only, immutable, and identifier fields. ([AIP-203](https://google.aip.dev/203)) — All request fields and resource fields are annotated; `etag` intentionally carries no behavior annotation, per the AIP-203 exception.
- [x] **Pass** — Field numbers are unique, never reused, and reserved when removed. ([AIP-180](https://google.aip.dev/180)) — Checked message by message; no removals in this first revision.
- [x] **Pass** — Time uses well-known types. ([AIP-142](https://google.aip.dev/142)) — `google.protobuf.Timestamp` for `create_time`/`update_time`; no quantities or money in scope.
- [x] **Pass** — Enums have a meaningful UNSPECIFIED zero value. ([AIP-126](https://google.aip.dev/126), [AIP-216](https://google.aip.dev/216)) — `STATE_UNSPECIFIED`, `PRIORITY_UNSPECIFIED`, `ACTION_UNSPECIFIED`.
- [x] **Pass** — Repeated fields are plural; maps/unordered lists are marked appropriately. ([AIP-144](https://google.aip.dev/144), [AIP-203](https://google.aip.dev/203)) — `members`, `labels`, `changed_fields`, and list results are plural; bounds documented in comments.
- [x] **Pass** — Sensitive fields are identified; secrets are not part of resource names. ([AIP-147](https://google.aip.dev/147)) — No secrets in the surface; credentials stay out of URLs.

## Patterns

- [x] **Pass** — Optional patterns (filtering, ordering, partial responses, revisions, import/export) are justified in the design doc. ([AIP-157](https://google.aip.dev/157)–[165](https://google.aip.dev/165)) — Pagination, filtering, ordering, and field masks are justified; others explicitly deferred.
- [x] **Pass** — Filtering syntax and ordering semantics are documented if exposed. ([AIP-160](https://google.aip.dev/160), [AIP-132](https://google.aip.dev/132)) — Design doc lists operators, filterable fields, types, and ordering rules; proto fields summarize them.
- [x] **Pass** — `Update` field masks have documented semantics; unset fields are handled consistently. ([AIP-161](https://google.aip.dev/161), [AIP-149](https://google.aip.dev/149)) — Omitted mask applies populated fields, empty mask is a no-op, output-only fields ignored.
- [x] **Pass** — Authorization failures use `PERMISSION_DENIED` vs `NOT_FOUND` consistently. ([AIP-193](https://google.aip.dev/193), [AIP-211](https://google.aip.dev/211)) — Permission checked before existence; ambiguous denial message specified.
- [x] **Pass** — Retry behavior is documented for idempotent and long-running methods. ([AIP-194](https://google.aip.dev/194)) — Only `UNAVAILABLE` on idempotent reads is auto-retried; `ABORTED`/`ALREADY_EXISTS` handled explicitly.

## Polish and evolution

- [x] **Pass** — Every message, RPC, and field has a useful American English comment. ([AIP-192](https://google.aip.dev/192)) — Response fields and enum values are commented as well.
- [x] **Pass** — HTTP annotations are consistent with transcoding rules. ([AIP-127](https://google.aip.dev/127)) — One path variable per standard request, no `body` on `GET`/`DELETE`, `body: "*"` on the custom method.
- [x] **Pass** — Package, file layout, and resource type names follow conventions. ([AIP-190](https://google.aip.dev/190), [AIP-191](https://google.aip.dev/191)) — `issuetracker.v1`, proto3, service before resources, parent resources before children, requests in method order.
- [x] **Pass** — Versioning strategy and stability level are documented. ([AIP-181](https://google.aip.dev/181), [AIP-184](https://google.aip.dev/184), [AIP-185](https://google.aip.dev/185)) — Channel-based `v1`, GA target, with a note to rename to `v1beta` if launching pre-GA.
- [x] **Pass** — All intentional deviations are marked `aip.dev/not-precedent` with rationale. ([AIP-100](https://google.aip.dev/100), [AIP-200](https://google.aip.dev/200)) — Two comments present: read-only `User`, append-only `AuditEvent`.

## Consistency of deliverables

- [x] **Pass** — Design doc resource model matches the proto messages and annotations. — Same six types, patterns, and references.
- [x] **Pass** — Method matrix matches the actual RPCs and HTTP paths. — All 25 RPCs in the matrix appear in `service.proto` with the same verbs and paths.
- [x] **Pass** — Open questions are listed with owners, not silently resolved. — Five questions with owners and timing in the design doc.

## Findings

| Severity | Location | Issue | AIP | Recommended fix |
| --- | --- | --- | --- | --- |
| minor | `design-doc.md` → Common patterns | Full filter grammar (escaping, `OR` precedence examples, maximum expression length) needs a public doc page before beta. | [AIP-160](https://google.aip.dev/160) | Publish a filter reference linked from `ListIssues.filter` comments; keep the field contract stable. |
| minor | `design-doc.md` → Open questions | Archive is currently terminal; no `UnarchiveIssue` defined. | [AIP-216](https://google.aip.dev/216) | Product owner decides before GA; if needed, add a custom `:unarchive` method rather than making `state` writable. |
| nit | `service.proto` → `ListAuditEvents` | Default ordering (oldest first) is stated in the RPC comment, not in a field comment. | [AIP-192](https://google.aip.dev/192) | Add the same sentence to `ListAuditEventsRequest.page_token` docs when the doc generator is wired up. |

## Deviations

| AIP | Rule | Rationale | Mitigation | Comment present? |
| --- | --- | --- | --- | --- |
| [AIP-133](https://google.aip.dev/133), [AIP-135](https://google.aip.dev/135) — generally provide `Create`/`Update`/`Delete` | Writes for every resource | `User` is owned by the identity provider; split ownership would be unsafe | Read-only mirror with `Get`/`List` | yes |
| [AIP-135](https://google.aip.dev/135) — generally provide `Delete` | Client deletion of resources | `AuditEvent` is an append-only compliance record | Server-generated only; separate expunge workflow | yes |

## Verdict

Ready for review — the surface is consistent, AIP-aligned, and the two justified deviations and open questions are explicit; resolve the minor filter-documentation item before beta.
