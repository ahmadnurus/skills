# API Design: Multi-tenant Issue Tracker (`issuetracker.googleapis.com`, `v1`)

**Status:** Proposed for design review
**Style:** Resource-oriented design (Google AIPs), gRPC with HTTP/JSON transcoding
**Key AIPs applied:** 121, 122, 123, 124, 126, 127, 130–136, 140, 142, 148, 154, 155, 158, 160, 161, 180, 185, 193, 203, 211, 216

---

## 1. Summary

This API exposes an issue tracker where **users** belong to **organizations**, organizations own **projects**, projects own **issues**, and issues own **comments** and an append-only **audit history**.

Four capabilities required by the product are handled as follows:

| Requirement | AIP mechanism |
| --- | --- |
| Caller-chosen issue ID | `CreateIssueRequest.issue_id` on the standard Create method (AIP-133) |
| Update only selected fields | `UpdateIssueRequest.update_mask` (`google.protobuf.FieldMask`) on PATCH (AIP-134, AIP-161) |
| Paginated, filtered listing | `page_size`, `page_token`, `filter`, `order_by` on `ListIssues` (AIP-132, 158, 160) |
| Archive as a state transition | `ArchiveIssue` custom method with `POST ...:archive` (AIP-136, AIP-216) |

Non-goals for v1: cross-project aggregated search (AIP-159), bulk/batch methods, unarchive, attachments, and declarative (Terraform-style) management. Declarative-friendliness is explicitly not claimed because `Issue` uses a state-transition custom method (AIP-128, AIP-216).

---

## 2. Resource model and names

All resources are modeled as first-class nouns with `google.api.resource` annotations (AIP-121, AIP-123). Names are relative resource names (AIP-122); collection identifiers are plural camelCase, resource ID segments are lowercase DNS-safe strings. References between resources are **strings containing the referenced resource name**, never embedded resource messages (AIP-122, AIP-124).

| Resource | Full name pattern | Parent | Notes |
| --- | --- | --- | --- |
| `Organization` | `organizations/{organization}` | — | Tenant root. |
| `User` | `users/{user}` | — | Global identity; membership is a separate resource. |
| `OrganizationMember` | `organizations/{organization}/members/{member}` | Organization | Associates a `User` with an org-level `role`. |
| `Project` | `organizations/{organization}/projects/{project}` | Organization | |
| `Issue` | `organizations/{organization}/projects/{project}/issues/{issue}` | Project | Last segment is `issue_id`. |
| `Comment` | `organizations/{organization}/projects/{project}/issues/{issue}/comments/{comment}` | Issue | |
| `AuditEvent` | `organizations/{organization}/projects/{project}/issues/{issue}/auditEvents/{audit_event}` | Issue | Server-generated, append-only, immutable. |

Example: `organizations/acme/projects/web/issues/LOGIN-42` — but note that caller-chosen IDs are restricted to lowercase RFC-1034-like IDs, so a realistic example is `organizations/acme/projects/web/issues/login-42`.

`AuditEvent` is named `auditEvents` in the path (camelCase, plural) while its message and resource type remain `AuditEvent` (AIP-122 nested-collection rule). Resource names are **versionless**: they do not contain `v1` (AIP-122, AIP-185). Full resource names (`//issuetracker.googleapis.com/...`) are reserved for cross-API references where the owning API is ambiguous; inside this API we use relative names.

### 2.1 Issue fields

| Field | Type | Behavior | Meaning |
| --- | --- | --- | --- |
| `name` | string | `IDENTIFIER` | Full resource name; ignored on Create. |
| `issue_id` | string | `OUTPUT_ONLY` | Terminal name segment, from the request's `issue_id`. |
| `title` | string | `REQUIRED` | Short summary; mutable via update mask. |
| `description` | string | `OPTIONAL` | Markdown body; mutable. |
| `priority` | `Issue.Priority` | `OPTIONAL` | `PRIORITY_UNSPECIFIED`, `LOW`, `MEDIUM`, `HIGH`, `URGENT`. |
| `assignee` | string (`users/{user}`) | `OPTIONAL` | Reference to a `User` in the same organization. Absent = unassigned. |
| `labels` | repeated string | `OPTIONAL` | Unordered set-like labels; whole-field replacement on update. |
| `state` | `Issue.State` | `OUTPUT_ONLY` | `STATE_UNSPECIFIED` (never served), `ACTIVE`, `ARCHIVED`. |
| `creator` | string (`users/{user}`) | `OUTPUT_ONLY` | Set from credentials at create time. |
| `create_time`, `update_time`, `archive_time` | Timestamp | `OUTPUT_ONLY` | RFC-3339 in JSON (AIP-142). `archive_time` set only when archived. |
| `etag` | string | no behavior annotation | Server checksum for optimistic concurrency (AIP-154). Optional on write; mismatch returns `ABORTED`. |

`Issue.State` is a nested enum (AIP-126, AIP-216): zero value `STATE_UNSPECIFIED`, then resting states `ACTIVE` and `ARCHIVED`. Values are not prefixed except the zero value. Clients must treat unknown future enum values as valid and not assume `ARCHIVED` is the only non-`ACTIVE` state.

`Priority` is a nested enum with zero value `PRIORITY_UNSPECIFIED`; the service maps an omitted priority to `MEDIUM` but documents that the default may change (AIP-129).

### 2.2 Comments and audit events

`Comment` has `name`, `body` (required), `author` (output-only user reference), `create_time`, `update_time`. Comments are ordinary resources with Get/Create/List/Update/Delete; deleting a comment is a hard delete only for a draft (or is implemented as a soft delete with `delete_time` if retention requires it — decision recorded in §10).

`AuditEvent` has `name`, `event_time`, `actor`, `type`, a human-readable `description`, and a typed `oneof payload` (`IssueCreatedDetails`, `IssueUpdatedDetails`, `IssueArchivedDetails`, `CommentCreatedDetails`). Only Get and List are exposed. `AuditEvent` rows are written transactionally with the mutation that caused them; clients cannot create, update, or delete them. `IssueUpdatedDetails` records per-field old/new values.

---

## 3. Methods and HTTP surface

Every collection method is paginated from day one (AIP-158). Standard methods carry `google.api.method_signature` annotations (AIP-130–135).

| RPC | HTTP | Body | Returns |
| --- | --- | --- | --- |
| `GetOrganization` | `GET /v1/organizations/{organization}` | — | `Organization` |
| `ListOrganizations` | `GET /v1/organizations` | — | `ListOrganizationsResponse` |
| `GetProject` | `GET /v1/organizations/{organization}/projects/{project}` | — | `Project` |
| `ListProjects` | `GET /v1/organizations/{organization}/projects` | — | `ListProjectsResponse` |
| `CreateProject` | `POST /v1/organizations/{organization}/projects` | `project` | `Project` |
| `GetUser` | `GET /v1/users/{user}` | — | `User` |
| `ListOrganizationMembers` | `GET /v1/organizations/{organization}/members` | — | `ListOrganizationMembersResponse` |
| `CreateOrganizationMember` | `POST /v1/organizations/{organization}/members` | `member` | `OrganizationMember` |
| `DeleteOrganizationMember` | `DELETE /v1/organizations/{organization}/members/{member}` | — | `Empty` |
| `GetIssue` | `GET /v1/organizations/{organization}/projects/{project}/issues/{issue}` | — | `Issue` |
| `ListIssues` | `GET /v1/organizations/{organization}/projects/{project}/issues` | — | `ListIssuesResponse` |
| `CreateIssue` | `POST /v1/organizations/{organization}/projects/{project}/issues?issue_id=...` | `issue` | `Issue` |
| `UpdateIssue` | `PATCH /v1/organizations/{organization}/projects/{project}/issues/{issue}?updateMask=...` | `issue` | `Issue` |
| `ArchiveIssue` | `POST /v1/organizations/{organization}/projects/{project}/issues/{issue}:archive` | `*` | `Issue` |
| `GetComment` | `GET .../issues/{issue}/comments/{comment}` | — | `Comment` |
| `ListComments` | `GET .../issues/{issue}/comments` | — | `ListCommentsResponse` |
| `CreateComment` | `POST .../issues/{issue}/comments?comment_id=...` | `comment` | `Comment` |
| `UpdateComment` | `PATCH .../issues/{issue}/comments/{comment}?updateMask=...` | `comment` | `Comment` |
| `DeleteComment` | `DELETE .../issues/{issue}/comments/{comment}` | — | `Empty` |
| `GetAuditEvent` | `GET .../issues/{issue}/auditEvents/{audit_event}` | — | `AuditEvent` |
| `ListAuditEvents` | `GET .../issues/{issue}/auditEvents` | — | `ListAuditEventsResponse` |

Notes on transcoding (AIP-127): fields not bound to the path or body automatically become query parameters. Hence `issue_id` and `request_id` are query parameters on Create, and `update_mask`, `page_size`, `page_token`, `filter`, and `order_by` are query parameters on List/Update. The custom method uses `body: "*"` as required by AIP-136, so its optional `request_id` and `etag` travel in the JSON body.

---

## 4. Create with a caller-chosen ID

`CreateIssue` follows AIP-133:

```
POST /v1/organizations/acme/projects/web/issues?issue_id=login-42&request_id=8a1e...
{ "title": "Login fails on Safari", "priority": "HIGH" }
```

* `issue_id` is **required** and lives on the request message, not on `Issue`. The `Issue.name` supplied in the body is ignored.
* Format: `^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$` (1–63 characters, lowercase letters/digits/hyphens, must start with a letter and end with a letter or digit). Invalid IDs → `INVALID_ARGUMENT` with `ErrorInfo.reason = INVALID_ISSUE_ID`.
* The resulting resource name is deterministic: `parent + "/issues/" + issue_id`. Clients may precompute it and reference it from other resources before creation.
* Duplicate name → `ALREADY_EXISTS`. If the caller lacks permission to see the existing duplicate, return `PERMISSION_DENIED` instead (do not leak existence) — AIP-133, AIP-193.
* `request_id` (UUID4, AIP-155) makes retries safe: a duplicate request returns the original successful response. Idempotency records are retained for 24 hours.
* If the parent project does not exist and the caller has permission on it → `NOT_FOUND`. If the caller lacks permission → `PERMISSION_DENIED` (checked before existence, AIP-193).
* Create is synchronous with strong consistency: once it returns, `GetIssue` returns the same values.

The same pattern is used for `Project` (`project_id`), `OrganizationMember` (`member_id`), and `Comment` (`comment_id`).

---

## 5. Update only selected fields

`UpdateIssue` follows AIP-134 and AIP-161:

```
PATCH /v1/organizations/acme/projects/web/issues/login-42?updateMask=priority,assignee
{ "name": "organizations/acme/projects/web/issues/login-42",
  "priority": "URGENT", "assignee": "users/dana", "title": "ignored" }
```

* `update_mask` paths are **relative to the Issue**: `title`, `description`, `priority`, `assignee`, `labels`. They are not `issue.title`. Nested traversal (`author.x`) is not needed by v1 fields; repeated fields are terminal.
* Only paths in the mask are written. `title` above is deliberately left untouched.
* **Omitted mask:** treated as a mask containing all populated (non-empty) fields in the body. **Empty mask:** a documented no-op that returns the unchanged resource (AIP-134).
* **Invalid paths** (unknown field, indexing into `labels`, a path into a scalar) → `INVALID_ARGUMENT` with reason `INVALID_UPDATE_MASK`.
* **Output-only fields** (`state`, `name`, `issue_id`, `creator`, timestamps, `etag`) named in the mask are ignored, never written (AIP-161). This is the enforcement point that prevents `state` from being set through PATCH; AIP-134 and AIP-216 forbid directly writable state fields.
* Full replacement via the top-level wildcard `*` is supported as an API convention, with the documented caveat that newly added mutable fields can be cleared by older clients; clients should prefer explicit paths (AIP-134).
* `labels` is a repeated field: any mask that includes `labels` replaces the entire list. Per-element indices (`labels.0`) are rejected.
* Setting `assignee` validates that the referenced user exists and belongs to the same organization; otherwise `INVALID_ARGUMENT` (malformed/cross-tenant reference) or `NOT_FOUND`/`PERMISSION_DENIED` per AIP-193.
* Optional `etag` piggybacks on `issue.etag` for UpdateIssue; a mismatch returns `ABORTED`. Omitting it is allowed.
* Update methods do **not** trigger side effects. In particular, changing `priority` or `assignee` does not archive, notify, or otherwise transition state; such behavior belongs in custom methods. Audit events are a system-level consequence of any mutation and are written by the server, not requested by the client.

`UpdateComment` follows the identical mask rules for `body`.

---

## 6. List: pagination, filtering, and ordering

`ListIssues` follows AIP-132, AIP-158, and AIP-160:

```
GET /v1/organizations/acme/projects/web/issues?pageSize=50&pageToken=...&filter=state%3D%22ACTIVE%22%20AND%20labels%3A%22regression%22&orderBy=create_time%20desc
```

### 6.1 Pagination

* `page_size` (int32) is optional: default **50**, maximum **1000**. Values above 1000 are coerced to 1000; negative values return `INVALID_ARGUMENT`. The service may return fewer results than requested, including zero.
* `page_token` is optional and **opaque, URL-safe**. Clients must not parse it; its contents are an implementation detail. Tokens are bound to the `parent`, `filter`, and `order_by` of the original call; changing those with a token returns `INVALID_ARGUMENT`. Changing `page_size` between pages is allowed and must be honored.
* `next_page_token` is present if and only if more results may exist; an empty response with no token means end of collection. Responses are never streaming.
* `total_size` is included as an **estimate** of the number of matching issues after filtering.
* Authorization is re-evaluated on every page; a page token never grants access.

### 6.2 Filtering

A single `string filter` uses the AIP-160 grammar. Supported fields:

| Field | Type | Example |
| --- | --- | --- |
| `title`, `description` | string | `title = "login"` (with `*` wildcards) |
| `issue_id` | string | `issue_id = "login-42"` |
| `state` | enum | `state = "ACTIVE"` (equality only; no ordering comparisons) |
| `priority` | enum | `priority = "HIGH"` |
| `assignee` | resource ref | `assignee = "users/dana"` |
| `creator` | resource ref | `creator = "users/dana"` |
| `labels` | repeated string | `labels:"regression"` (has operator) |
| `create_time`, `update_time`, `archive_time` | Timestamp | `create_time >= "2026-01-01T00:00:00Z"` |

* Operators: `AND`, `OR`, `NOT`/`-`, `=`, `!=`, `<`, `<=`, `>`, `>=`, `:`, and `.` traversal where applicable. `OR` binds tighter than `AND`; parentheses are recommended in documentation.
* Bare literals search `title` and `description` only; this is documented because AIP-160 lets services limit literal matching.
* Unknown fields, wrong types, invalid enum names, or malformed timestamps → `INVALID_ARGUMENT` with reason `INVALID_FILTER`.
* `ListComments` supports `author` and time filters; `ListAuditEvents` supports `type`, `actor`, and `event_time` ranges.

### 6.3 Ordering

`order_by` is a comma-separated list of field paths with optional ` desc` suffix; default is ascending. Supported: `create_time`, `update_time`, `priority`, `title`, `name`. `create_time desc, name` is the default and `name` is the deterministic tie-breaker. Unsupported paths → `INVALID_ARGUMENT`. Ordering is by each field's natural comparator; enums are ordered by their declared numeric values, which is documented because it may not match user expectations (AIP-132).

Scope note: listing is always within a single project. Cross-project reads would be a separate `SearchIssues` method under AIP-159, not an overload of `ListIssues`.

---

## 7. Archive as a state transition

### Decision

Archiving is exposed as the custom method `ArchiveIssue`, **not** as a writable `state` field on `UpdateIssue`.

Rationale:

* AIP-134 states that update methods should not cause side effects and that state fields must not be directly writable there.
* AIP-216 states that state fields are output-only and that transitions should be custom methods. Setting `state = ARCHIVED` in a field mask would let clients jump to arbitrary states and would mix lifecycle semantics with ordinary field edits.
* AIP-136 recommends custom methods for actions that are difficult to express with standard methods. Archive has preconditions, a dedicated permission, and side effects (audit event, `archive_time`, etag change, comment freeze), so a named verb matches user intent.

Definition (mirrors AIP-136/AIP-216):

```
POST /v1/organizations/acme/projects/web/issues/login-42:archive
{ "request_id": "8a1e...", "etag": "\"v3\"" }
```

* Name: verb + singular resource noun, no prepositions, no standard verb ("Archive" is not one of Get/List/Create/Update/Delete).
* URI uses `:archive` with camelCase verb matching the RPC name; HTTP verb POST because it mutates; `body: "*"`; request field `name` is the only path variable and carries a `resource_reference` to `Issue`.
* Response is the updated `Issue` (allowed for resource-based custom methods), fully populated with `state = ARCHIVED`, `archive_time` set, and a new `etag`.
* Valid transition: `ACTIVE → ARCHIVED`. Calling on an issue in any other state (including an already-archived issue with a new `request_id`) returns `FAILED_PRECONDITION` with `ErrorInfo.reason = INVALID_STATE_TRANSITION` and metadata `currentState` / `targetState`.
* A retry with the same `request_id` returns the original success response (AIP-155), so clients do not receive a spurious `FAILED_PRECONDITION` after a network timeout.
* Optional `etag` mismatch returns `ABORTED` (AIP-154).
* The state change, `update_time`, `archive_time`, etag refresh, and the `IssueArchivedDetails` audit event are committed atomically. After archiving, `CreateComment` on the issue returns `FAILED_PRECONDITION`; reads and listing (including `state = "ARCHIVED"` filters) continue to work.

### Alternative considered and rejected

Allowing `UpdateIssue` with `updateMask=state` would be fewer RPCs and simpler clients, but it violates AIP-134/AIP-216, cannot express transition preconditions cleanly, and leaks internal lifecycle choices into the general-purpose update surface. If a future "unarchive" flow is added, it should be a sibling custom method (`UnarchiveIssue`) rather than a state write.

---

## 8. Multi-tenancy, authorization, and isolation

* **Tenant is derived from the resource name**, never from a client-supplied tenant query parameter or header. Every request addresses `organizations/{organization}/...`; the server extracts the organization ID and scopes all reads/writes to it. `users/{user}` references are validated to resolve to members of that same organization.
* No top-level "list all issues" exists. `ListIssues` requires a project parent. This prevents accidental cross-tenant scans (AIP-121, AIP-132).
* Authorization uses IAM-style permissions checked at the organization level and inherited down the hierarchy:
  `issuetracker.organizations.get`, `issuetracker.projects.get`, `issuetracker.issues.get/list/create/update/archive`, `issuetracker.comments.*`, `issuetracker.auditEvents.get/list`.
  Roles: `issuetracker.viewer`, `issuetracker.editor`, `issuetracker.admin` (plus `OrganizationMember.role`).
* Per AIP-193 and AIP-211, check permission **before** checking existence. Insufficient permission → `PERMISSION_DENIED` regardless of whether the resource exists; authorized but missing → `NOT_FOUND`.
* Page tokens, filters, and custom methods are all re-authorized on each call. An archived issue is still readable by viewers; only mutations are restricted.
* Audit events inherit the issue's read permission. They are immutable to everyone, including admins, and retention is a server policy (default: 400 days).

---

## 9. Errors

All errors are `google.rpc.Status` with canonical `google.rpc.Code` values and at least one `google.rpc.ErrorInfo` in `details` (AIP-193). Domain: `issuetracker.googleapis.com`.

| Condition | Code | ErrorInfo reason |
| --- | --- | --- |
| Caller lacks permission (checked before existence) | `PERMISSION_DENIED` | `PERMISSION_DENIED` |
| Authorized but organization/project/issue/comment/user missing | `NOT_FOUND` | `RESOURCE_NOT_FOUND` |
| Duplicate `issue_id` (visible) | `ALREADY_EXISTS` | `ISSUE_ALREADY_EXISTS` |
| Duplicate `issue_id` (not visible to caller) | `PERMISSION_DENIED` | `PERMISSION_DENIED` |
| Malformed ID, mask path, filter, order_by, or cross-tenant reference | `INVALID_ARGUMENT` | `INVALID_ISSUE_ID`, `INVALID_UPDATE_MASK`, `INVALID_FILTER`, `INVALID_REFERENCE` |
| Archive attempted from a non-`ACTIVE` state | `FAILED_PRECONDITION` | `INVALID_STATE_TRANSITION` |
| `etag` mismatch | `ABORTED` | `ETAG_MISMATCH` |
| Mutable field rejected by validation (e.g. empty title) | `INVALID_ARGUMENT` | `INVALID_FIELD_VALUE` |

HTTP/JSON clients receive the standard error envelope (`{"error": {"code": ..., "status": ..., "message": ..., "details": [...]}}`).

---

## 10. Deliberate choices and follow-ups

1. **Comments deletion:** chosen as hard delete for v1. AIP-164 soft delete (`delete_time` plus `show_deleted` on `ListComments`) can be added later without changing existing fields, and should be adopted if retention/undo requirements appear.
2. **`labels` representation:** repeated `string` for v1 (AIP-144). A `map<string, string>` (AIP-125) would require non-standard field-mask key traversal and is deferred.
3. **Long-running operations:** none of these mutations is long-running today; all are synchronous and strongly consistent (AIP-151 is intentionally unused). If archiving ever fans out to a slow external system, change `ArchiveIssue` to return an `Operation` with `response_type: "Issue"` rather than adding an `Async` suffix.
4. **Declarative clients:** not supported in v1 because of the custom state transition; if needed, `Issue` would have to become declarative-friendly (etag, LROs, no custom methods beyond approved ones) in a later major version.
5. **Client guidance:** document that `state` may gain new values, that `next_page_token` is opaque, that filter string syntax is stable, and that explicit update masks are safer than `*`.

---

## 11. Compatibility and versioning

* API version `v1` appears in HTTP paths only; resource names and stored references are versionless (AIP-184/185).
* Additive changes only within v1: new optional fields, new enum values, new list filter dimensions. Removing/renaming fields, making an optional field required, or changing a field's behavior annotation is a breaking change (AIP-180, AIP-203).
* Pagination and filtering are present from the first release because adding them later is behaviorally breaking (AIP-158/160).
* Field numbers in this skeleton are initial and must not be reused.
