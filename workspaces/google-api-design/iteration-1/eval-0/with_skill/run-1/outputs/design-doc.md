# API Design: Issue Tracker API

> Status: draft · Version: v1 · Stability: GA (design target) · Audience: first-party web/CLI clients and trusted partner integrations · Owner: Issue Tracker team

## Summary

This API exposes a multi-tenant issue tracker as named resources: users, organizations, projects, issues, comments, and an append-only audit history for each issue. It supports the capabilities the product needs most: caller-chosen issue IDs, partial updates through field masks, paginated and filtered issue lists, and archiving an issue as an explicit state transition. The surface follows [AIP-121](https://google.aip.dev/121) resource-oriented design and uses standard methods wherever possible, reserving a custom method only for archive. Out of scope for v1: workflow automation, notifications, full-text search, SLA tracking, billing, identity provisioning, and cross-project/cross-organization listing.

## Assumptions and constraints

- Greenfield design; no existing public surface to migrate. Because this is a new API, no legacy naming is preserved by convention.
- AIP-first with strict intent: the target is a reviewable beta/GA surface. Documented deviations carry `aip.dev/not-precedent` comments ([AIP-100](https://google.aip.dev/100), [AIP-200](https://google.aip.dev/200)).
- An organization is the tenant boundary. Every tenant-scoped resource name begins with `organizations/{organization}`; references to resources in another organization are rejected with `INVALID_ARGUMENT`.
- Users are owned by a separate identity provider. This API exposes a read-only mirror so resource references resolve; it does not manage user lifecycle.
- All mutations complete in under ten seconds and are strongly consistent, so no long-running operations are needed ([AIP-151](https://google.aip.dev/151)).
- Caller-chosen issue IDs are DNS-safe, lowercase, at most 63 characters, and match `^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$` ([AIP-122](https://google.aip.dev/122)).
- `List` defaults to 50 results and caps at 1000; higher requests are coerced down ([AIP-132](https://google.aip.dev/132), [AIP-158](https://google.aip.dev/158)).
- Issue state is output-only. Clients change it with `ArchiveIssue`, not with `UpdateIssue` ([AIP-216](https://google.aip.dev/216)).

## Goals / non-goals

- **Goal:** Provide a consistent resource model in which clients can create, read, update, list, and archive issues without learning product-specific verbs.
- **Goal:** Let clients choose stable issue IDs (for example, `login-123`) and update only the fields they intend to change.
- **Goal:** Make tenant scope visible in every name and safe to authorize.
- **Non-goal:** Modeling the database schema; storage may use numeric keys internally.
- **Non-goal:** Embedding users, projects, or comments inside issues; references are resource name strings.
- **Non-goal:** Providing writes to the audit trail or to the mirrored user resources.
- **Non-goal:** Defining a generic workflow engine or rule evaluator.

## Resource model

### Resource hierarchy

```text
IssueTracker service
├── users/{user}
└── organizations/{organization}
    └── projects/{project}
        └── issues/{issue}
            ├── comments/{comment}
            └── auditEvents/{audit_event}
```

| Resource type | Pattern | Parent | Singular / plural | Owner | Declarative-friendly? |
| --- | --- | --- | --- | --- | --- |
| `issuetracker.googleapis.com/User` | `users/{user}` | — | `user` / `users` | Identity service (read-only mirror here) | no |
| `issuetracker.googleapis.com/Organization` | `organizations/{organization}` | — | `organization` / `organizations` | IssueTracker | no (v1) |
| `issuetracker.googleapis.com/Project` | `organizations/{organization}/projects/{project}` | Organization | `project` / `projects` | IssueTracker | no (v1) |
| `issuetracker.googleapis.com/Issue` | `organizations/{organization}/projects/{project}/issues/{issue}` | Project | `issue` / `issues` | IssueTracker | no; see note below |
| `issuetracker.googleapis.com/Comment` | `organizations/{organization}/projects/{project}/issues/{issue}/comments/{comment}` | Issue | `comment` / `comments` | IssueTracker | no |
| `issuetracker.googleapis.com/AuditEvent` | `organizations/{organization}/projects/{project}/issues/{issue}/auditEvents/{audit_event}` | Issue | `auditEvent` / `auditEvents` | IssueTracker (server-generated) | no |

Notes on associations, cycles, and references ([AIP-121](https://google.aip.dev/121), [AIP-122](https://google.aip.dev/122), [AIP-124](https://google.aip.dev/124)):

- The parent-child graph is a directed acyclic tree with one canonical parent per resource. Organization membership is many-to-many, so `Organization.members` and `Issue.assignee` hold `users/{user}` name strings rather than nesting users under organizations or issues. No cycles are created.
- `AuditEvent.actor` and `Comment.author` are name-string references to `User`. Resource messages are never embedded; this keeps ownership and permissions separate and avoids lifecycle coupling.
- The nested collection `auditEvents` omits a redundant `issue` prefix in the collection segment while the resource type and message name remain `AuditEvent`/`auditEvent`/`auditEvents` ([AIP-122](https://google.aip.dev/122)).
- `Issue` deliberately does **not** declare `style: DECLARATIVE_FRIENDLY`: caller-chosen IDs and field masks are supported, but `ArchiveIssue` is an imperative state transition, which declarative-friendly resources should avoid ([AIP-128](https://google.aip.dev/128)). Standard `Create`, `Get`, `List`, and `Update` still give declarative clients a predictable lifecycle.

## Method matrix

| RPC | Resource/collection | HTTP mapping | AIP category | Why this category | Errors |
| --- | --- | --- | --- | --- | --- |
| `GetUser` | `users/{user}` | `GET /v1/{name=users/*}` | Standard | Observe a referenced user | `NOT_FOUND`, `PERMISSION_DENIED` |
| `ListUsers` | `users` | `GET /v1/users` | Standard | Discover visible users | `INVALID_ARGUMENT`, `PERMISSION_DENIED` |
| `GetOrganization` | `organizations/{organization}` | `GET /v1/{name=organizations/*}` | Standard | Observe tenant | `NOT_FOUND`, `PERMISSION_DENIED` |
| `ListOrganizations` | `organizations` | `GET /v1/organizations` | Standard | Enumerate visible tenants | `INVALID_ARGUMENT` |
| `CreateOrganization` | `organizations` | `POST /v1/organizations` (`body: "organization"`) | Standard | Caller-chosen tenant ID | `ALREADY_EXISTS`, `INVALID_ARGUMENT` |
| `UpdateOrganization` | `organizations/{organization}` | `PATCH /v1/{organization.name=organizations/*}` (`body: "organization"`) | Standard | Partial metadata/member edits | `NOT_FOUND`, `ABORTED` |
| `DeleteOrganization` | `organizations/{organization}` | `DELETE /v1/{name=organizations/*}` | Standard | Lifecycle removal | `FAILED_PRECONDITION` with children, `NOT_FOUND` |
| `GetProject` | `organizations/{organization}/projects/{project}` | `GET /v1/{name=organizations/*/projects/*}` | Standard | Observe project | `NOT_FOUND`, `PERMISSION_DENIED` |
| `ListProjects` | `.../projects` | `GET /v1/{parent=organizations/*}/projects` | Standard | Enumerate projects in one tenant | `INVALID_ARGUMENT` |
| `CreateProject` | `.../projects` | `POST /v1/{parent=organizations/*}/projects` (`body: "project"`) | Standard | Caller-chosen project ID | `ALREADY_EXISTS`, `INVALID_ARGUMENT` |
| `UpdateProject` | `.../projects/{project}` | `PATCH /v1/{project.name=organizations/*/projects/*}` (`body: "project"`) | Standard | Partial edits | `NOT_FOUND`, `ABORTED` |
| `DeleteProject` | `.../projects/{project}` | `DELETE /v1/{name=organizations/*/projects/*}` | Standard | Lifecycle removal | `FAILED_PRECONDITION` with issues, `NOT_FOUND` |
| `GetIssue` | `.../issues/{issue}` | `GET /v1/{name=organizations/*/projects/*/issues/*}` | Standard | Observe issue after any mutation | `NOT_FOUND`, `PERMISSION_DENIED` |
| `ListIssues` | `.../issues` | `GET /v1/{parent=organizations/*/projects/*}/issues` | Standard | Pagination and filtering | `INVALID_ARGUMENT` |
| `CreateIssue` | `.../issues` | `POST /v1/{parent=organizations/*/projects/*}/issues` (`body: "issue"`) | Standard | Caller-chosen `issue_id` | `ALREADY_EXISTS`, `INVALID_ARGUMENT` |
| `UpdateIssue` | `.../issues/{issue}` | `PATCH /v1/{issue.name=organizations/*/projects/*/issues/*}` (`body: "issue"`) | Standard | Field-mask partial update | `NOT_FOUND`, `ABORTED`, `INVALID_ARGUMENT` |
| `DeleteIssue` | `.../issues/{issue}` | `DELETE /v1/{name=organizations/*/projects/*/issues/*}` | Standard | Hard delete with opt-in cascade | `FAILED_PRECONDITION`, `NOT_FOUND` |
| `ArchiveIssue` | `.../issues/{issue}` | `POST /v1/{name=organizations/*/projects/*/issues/*}:archive` (`body: "*"`) | Custom | `state` is output-only; archive is a state transition, not a field edit | `FAILED_PRECONDITION`, `NOT_FOUND` |
| `GetComment` | `.../comments/{comment}` | `GET /v1/{name=organizations/*/projects/*/issues/*/comments/*}` | Standard | Observe comment | `NOT_FOUND`, `PERMISSION_DENIED` |
| `ListComments` | `.../comments` | `GET /v1/{parent=organizations/*/projects/*/issues/*}/comments` | Standard | Enumerate discussion | `INVALID_ARGUMENT` |
| `CreateComment` | `.../comments` | `POST /v1/{parent=organizations/*/projects/*/issues/*}/comments` (`body: "comment"`) | Standard | Append discussion entry | `ALREADY_EXISTS`, `INVALID_ARGUMENT` |
| `UpdateComment` | `.../comments/{comment}` | `PATCH /v1/{comment.name=organizations/*/projects/*/issues/*/comments/*}` (`body: "comment"`) | Standard | Edit comment text | `NOT_FOUND`, `ABORTED` |
| `DeleteComment` | `.../comments/{comment}` | `DELETE /v1/{name=organizations/*/projects/*/issues/*/comments/*}` | Standard | Remove comment | `NOT_FOUND` |
| `GetAuditEvent` | `.../auditEvents/{audit_event}` | `GET /v1/{name=organizations/*/projects/*/issues/*/auditEvents/*}` | Standard | Inspect one history entry | `NOT_FOUND`, `PERMISSION_DENIED` |
| `ListAuditEvents` | `.../auditEvents` | `GET /v1/{parent=organizations/*/projects/*/issues/*}/auditEvents` | Standard | Read issue history | `INVALID_ARGUMENT` |

Every non-singleton resource has `Get` and `List`. `User` and `AuditEvent` intentionally have no write methods: the first is owned by identity, the second is server-generated and append-only ([AIP-135](https://google.aip.dev/135), [AIP-121](https://google.aip.dev/121)). Method choice follows the AIP-130 order: standard methods first, no batch or aggregate methods in v1, one custom state-transition method last ([AIP-130](https://google.aip.dev/130), [AIP-136](https://google.aip.dev/136)).

## Field and type decisions

| Field | Type | Behavior | Reason / AIP |
| --- | --- | --- | --- |
| `name` | `string` | `IDENTIFIER` | Canonical resource name, first field on every resource ([AIP-122](https://google.aip.dev/122), [AIP-203](https://google.aip.dev/203)) |
| `issue_id` | `string` | `OPTIONAL` | Caller-chosen ID on `CreateIssueRequest`, not on the resource ([AIP-133](https://google.aip.dev/133)) |
| `title` | `string` | `REQUIRED` | Formal issue title; `name` is never used as a label ([AIP-148](https://google.aip.dev/148)) |
| `description` | `string` | `OPTIONAL` | Long-form issue body |
| `state` | `Issue.State` | `OUTPUT_ONLY` | Enum `STATE_UNSPECIFIED=0`, `ACTIVE=1`, `ARCHIVED=2`; changed only by `ArchiveIssue` ([AIP-216](https://google.aip.dev/216)) |
| `priority` | `Issue.Priority` | `OPTIONAL` | `PRIORITY_UNSPECIFIED=0`, `LOW`, `MEDIUM`, `HIGH`, `URGENT`; grows over time ([AIP-126](https://google.aip.dev/126)) |
| `assignee` | `string` | `OPTIONAL` | `users/{user}` name with `resource_reference`, not an embedded `User` ([AIP-122](https://google.aip.dev/122)) |
| `labels` | `repeated string` | `OPTIONAL` | Whole-list updates only; at most 100 values, order not significant ([AIP-144](https://google.aip.dev/144)) |
| `creator`, `author`, `actor` | `string` | `OUTPUT_ONLY` | Server records the authenticated caller ([AIP-129](https://google.aip.dev/129)) |
| `create_time`, `update_time` | `google.protobuf.Timestamp` | `OUTPUT_ONLY` | Standard activity times in imperative form ([AIP-142](https://google.aip.dev/142), [AIP-148](https://google.aip.dev/148)) |
| `etag` | `string` | no behavior annotation | Optimistic concurrency; mismatch returns `ABORTED` ([AIP-134](https://google.aip.dev/134), [AIP-154](https://google.aip.dev/154), [AIP-203](https://google.aip.dev/203)) |
| `update_mask` | `google.protobuf.FieldMask` | `OPTIONAL` | Paths relative to the resource, for example `title`, `assignee`, `labels` ([AIP-161](https://google.aip.dev/161)) |
| `filter`, `order_by` | `string` | `OPTIONAL` | Present only on `ListIssues`; see common patterns ([AIP-160](https://google.aip.dev/160), [AIP-132](https://google.aip.dev/132)) |
| `force` | `bool` | `OPTIONAL` | Opt-in cascade for `DeleteOrganization`, `DeleteProject`, `DeleteIssue` ([AIP-135](https://google.aip.dev/135)) |
| `content` | `string` | `REQUIRED` | Comment body supplied by the caller |

- Standard fields reused: `name`, `display_name`, `title`, `create_time`, `update_time`, `etag`.
- Well-known types: `google.protobuf.Timestamp` for all absolute times, `google.protobuf.FieldMask` for updates, `google.protobuf.Empty` for no-response deletes where applicable.
- Enums: nested `Issue.State` and `Issue.Priority`, nested `Comment`/`AuditEvent` enums where needed, each with a meaningful `*_UNSPECIFIED = 0` value ([AIP-126](https://google.aip.dev/126), [AIP-216](https://google.aip.dev/216)). Clients must tolerate new enum values.
- Field behavior is present on every request field and on all resource fields except `etag`, which is intentionally unannotated per AIP-203.
- Sensitive fields: none. Authentication tokens stay out of URLs and resource names; user email addresses are not exposed by this API ([AIP-147](https://google.aip.dev/147)).

## Common patterns

- **Pagination ([AIP-158](https://google.aip.dev/158)):** Required on all `List` RPCs from the outset. `page_size` is optional (default 50, maximum 1000, coerced down); negative values return `INVALID_ARGUMENT`. Tokens are opaque and URL-safe, encode only a resume point, and are re-authorized on every call. Changing `page_size` is honored; changing `parent`, `filter`, or `order_by` with the same token returns `INVALID_ARGUMENT`. An empty `next_page_token` is the only end-of-collection signal.
- **Filtering ([AIP-160](https://google.aip.dev/160)):** `ListIssues.filter` supports `AND`, `OR`, `NOT`/`-`, parentheses, comparisons on strings/numbers/timestamps, `:` has semantics for `labels`, and `*` string wildcards. Filterable fields are `state`, `priority`, `assignee`, `creator`, `labels`, `title`, and `create_time`. Enum values are case-sensitive strings, timestamps RFC-3339; unknown fields or wrong value types return `INVALID_ARGUMENT`. Filtering is always constrained by `parent`, so it cannot escape the project or tenant.
- **Ordering ([AIP-132](https://google.aip.dev/132)):** `ListIssues.order_by` accepts comma-separated `create_time`, `update_time`, and `title`, ascending by default with a `" desc"` suffix. Results are stable within one project.
- **Field masks ([AIP-161](https://google.aip.dev/161)):** `UpdateIssue` and other update RPCs use `update_mask` relative to the resource. Omitting the mask applies all populated fields; an explicit empty mask is a no-op returning the resource; `*` is supported as a service-level full-replacement convention and should be used cautiously. Indexed repeated paths such as `labels.0` return `INVALID_ARGUMENT`; output-only fields are ignored even if included.
- **Partial responses ([AIP-157](https://google.aip.dev/157)):** Not exposed in v1. A `view` enum with `BASIC`/`FULL` can be added later without removing fields.
- **Long-running operations and jobs ([AIP-151](https://google.aip.dev/151), [AIP-152](https://google.aip.dev/152)):** Not needed; all mutations are short and strongly consistent. No custom polling fields are introduced.
- **Soft delete, revisions, import/export, batch methods ([AIP-164](https://google.aip.dev/164), [AIP-162](https://google.aip.dev/162), [AIP-153](https://google.aip.dev/153), [AIP-231](https://google.aip.dev/231)):** Deferred. Archive is a state transition and is not a soft delete; audit events are an event log, not AIP-162 snapshots.
- **Cross-collection reads ([AIP-159](https://google.aip.dev/159)):** Deferred. No `-` wildcard parent support in v1, which keeps authorization and ordering simple.

## Errors and retries

- Canonical codes ([AIP-193](https://google.aip.dev/193)): `PERMISSION_DENIED` before existence checks with an ambiguous message; `NOT_FOUND` for an authorized caller addressing a missing resource; `INVALID_ARGUMENT` for malformed IDs, filters, masks, negative `page_size`, or cross-tenant references; `ALREADY_EXISTS` for duplicate caller IDs; `ABORTED` for `etag` mismatch; `FAILED_PRECONDITION` for archive from an invalid state or delete with children and no `force`; `UNAVAILABLE` for transient failures. Every error carries `ErrorInfo` with a stable reason and domain.
- Authorization is checked before validation ([AIP-211](https://google.aip.dev/211)). Cross-organization references are handled as `INVALID_ARGUMENT` when the caller is allowed to see the parent, otherwise `PERMISSION_DENIED`, so existence is not leaked.
- Retries ([AIP-194](https://google.aip.dev/194)): clients should auto-retry only idempotent reads that fail with `UNAVAILABLE`. `Create` with the same `issue_id` returns `ALREADY_EXISTS`; `ArchiveIssue` is idempotent once archived; `Update` with a stale `etag` requires the caller to re-read and retry, not a blind replay.

## Architecture notes (general software architecture, not AIP rules)

- **Service boundaries / ownership:** The issue service owns `Issue`, `Comment`, and `AuditEvent` state and is the only component that answers their `Get`/`List`. Identity owns `User`; organization administration owns membership. The API surface references these resources by name rather than duplicating their data.
- **Management vs. data plane ([AIP-111](https://google.aip.dev/111)):** This is a management-plane API: strong consistency and steady state after every mutation matter more than extreme write throughput. High-volume telemetry or webhook delivery belongs in a separate data-plane service and is out of scope.
- **Consistency and invariants:** Issue state transitions are owned by the issue service; `ArchiveIssue` and the audit event insert happen in one transaction. Deleting a parent without `force` fails with `FAILED_PRECONDITION`; cascading deletion must still respect the audit retention policy. Cross-resource invariants (for example, "assignee must be an organization member") are validated at the issue service using a membership check, not a distributed transaction.
- **Observability, quotas, migration:** Emit metrics per RPC and per tenant; rate-limit `ListIssues` by returned result count as well as request count. There is no legacy surface to migrate; any future v2 must keep these resource names mutually addressable ([AIP-180](https://google.aip.dev/180)).
- **Deliberately deferred:** Unarchive, bulk operations, `validate_only` on mutating methods ([AIP-163](https://google.aip.dev/163)), and cross-project listing.

## Versioning and evolution

- Versioning strategy: channel-based major version `v1` in both the proto package and the first URI component, targeting stable/GA ([AIP-181](https://google.aip.dev/181), [AIP-185](https://google.aip.dev/185)). If launch must be beta, rename to `issuetracker.v1beta` and `/v1beta` before code generation rather than shipping beta behavior under `v1`.
- Compatibility rules: never reuse field numbers or change field types; never rename or remove fields, methods, or resources within `v1`; add new fields/methods/enum values only in backward-compatible ways; keep resource name patterns stable across major versions ([AIP-180](https://google.aip.dev/180)). Pagination and filtering semantics are part of the contract and cannot be removed.
- Migration path: none; greenfield.

## Deviations from AIP

| AIP | Rule | Reason for deviation | Mitigation |
| --- | --- | --- | --- |
| [AIP-133](https://google.aip.dev/133), [AIP-135](https://google.aip.dev/135) | APIs should generally provide `Create`/`Update`/`Delete` for resources | `User` is owned by the identity provider; writes through this API would split ownership | Expose `Get`/`List` only; mark the deviation with `aip.dev/not-precedent` in the proto |
| [AIP-135](https://google.aip.dev/135) | APIs should generally provide `Delete` | `AuditEvent` is an append-only compliance record; client deletion would compromise the audit trail | Expose `Get`/`List` only; retention and expunge are a separate compliance workflow; mark with `aip.dev/not-precedent` |

Each deviation is also documented in the proto with an `aip.dev/not-precedent` comment. No deviation is claimed for omitting declarative-friendly style: the API does not declare that style.

## Open questions

- Who may expunge old audit events, and after what retention period? Owner: Security/Legal, due before beta.
- What organization/project roles map to `issues.create`, `issues.update`, and `issues.archive`? Owner: IAM/API team, due before beta.
- Should `UnarchiveIssue` exist, or is archive terminal? Owner: Product, due before GA.
- Should `ListIssues` support `-` as a project wildcard for tenant-wide views? Owner: API team, due after v1.
- Should declarative clients get `validate_only` on mutating methods? Owner: API team, due before GA.

## AIP references

- [AIP-100](https://google.aip.dev/100) — API Design Review FAQ
- [AIP-111](https://google.aip.dev/111) — Planes
- [AIP-121](https://google.aip.dev/121) — Resource-oriented design
- [AIP-122](https://google.aip.dev/122) — Resource names
- [AIP-123](https://google.aip.dev/123) — Resource types
- [AIP-124](https://google.aip.dev/124) — Resource association
- [AIP-126](https://google.aip.dev/126) — Enums
- [AIP-127](https://google.aip.dev/127) — HTTP and gRPC transcoding
- [AIP-128](https://google.aip.dev/128) — Declarative-friendly interfaces
- [AIP-129](https://google.aip.dev/129) — Server-modified values and defaults
- [AIP-130](https://google.aip.dev/130) — Choosing a method category
- [AIP-131](https://google.aip.dev/131) — Get
- [AIP-132](https://google.aip.dev/132) — List
- [AIP-133](https://google.aip.dev/133) — Create
- [AIP-134](https://google.aip.dev/134) — Update
- [AIP-135](https://google.aip.dev/135) — Delete
- [AIP-136](https://google.aip.dev/136) — Custom methods
- [AIP-140](https://google.aip.dev/140) — Field names
- [AIP-142](https://google.aip.dev/142) — Time and duration
- [AIP-144](https://google.aip.dev/144) — Repeated fields
- [AIP-147](https://google.aip.dev/147) — Sensitive fields
- [AIP-148](https://google.aip.dev/148) — Standard fields
- [AIP-151](https://google.aip.dev/151) — Long-running operations
- [AIP-154](https://google.aip.dev/154) — Etags
- [AIP-157](https://google.aip.dev/157) — Partial responses
- [AIP-158](https://google.aip.dev/158) — Pagination
- [AIP-160](https://google.aip.dev/160) — Filtering
- [AIP-161](https://google.aip.dev/161) — Field masks
- [AIP-180](https://google.aip.dev/180) — Backwards compatibility
- [AIP-181](https://google.aip.dev/181) — Stability levels
- [AIP-185](https://google.aip.dev/185) — API versioning
- [AIP-190](https://google.aip.dev/190) — Naming conventions
- [AIP-192](https://google.aip.dev/192) — Documentation
- [AIP-193](https://google.aip.dev/193) — Errors
- [AIP-194](https://google.aip.dev/194) — Automatic retry configuration
- [AIP-200](https://google.aip.dev/200) — Precedent
- [AIP-203](https://google.aip.dev/203) — Field behavior documentation
- [AIP-211](https://google.aip.dev/211) — Authorization checks
- [AIP-216](https://google.aip.dev/216) — States
