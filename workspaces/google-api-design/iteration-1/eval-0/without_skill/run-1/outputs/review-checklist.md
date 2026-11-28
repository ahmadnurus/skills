# API Design Review Checklist — Issue Tracker v1

**Artifacts under review:** `design-doc.md`, `service.proto`
**Service:** `issuetracker.googleapis.com/v1`
**How to use:** mark each box `done`, `needs-work`, or `n/a`; add a link/line reference for anything marked needs-work. Items are written as verifiable assertions, not suggestions.

---

## 1. Resource model and names (AIP-121, 122, 123, 124, 126)

- [ ] Every noun users can address is a resource with a `google.api.resource` annotation: Organization, User, OrganizationMember, Project, Issue, Comment, AuditEvent.
- [ ] Each resource declares a singular `type` in the form `issuetracker.googleapis.com/{Kind}` and a `pattern`.
- [ ] Names alternate collection identifier / ID segments and contain no leading slash or `/` inside a segment.
- [ ] Collection identifiers are plural camelCase (`auditEvents`, not `audit_events` or `audit_event`).
- [ ] `AuditEvent` message/type keeps the full name `AuditEvent` while the path uses the shortened nested collection `auditEvents` (AIP-122 nested collections).
- [ ] Resource-name fields are named exactly `name`, are first in their message, and use `(google.api.field_behavior) = IDENTIFIER`.
- [ ] Parent fields are named exactly `parent` and use `child_type`; fields acting on an existing resource are named exactly `name` and use `type` in `resource_reference`.
- [ ] Cross-resource references are strings containing resource names (`assignee`, `creator`, `author`, `user`, `issue`, `comment`), never embedded resource messages.
- [ ] Optional output-only resource-ID field `issue_id` is present on `Issue` and annotated `OUTPUT_ONLY`.
- [ ] `Issue.State` is nested in `Issue`, has `STATE_UNSPECIFIED = 0` first, uses `ACTIVE`/`ARCHIVED` without a `STATE_` prefix on non-zero values, and is documented as open to future values.
- [ ] Top-level `Role` enum prefixes all values with `ROLE_` to avoid C++ namespace collisions in the package scope.
- [ ] No tuple fields, self-links, or `*_name` suffixes on resource-reference fields.

## 2. Standard methods and HTTP mapping (AIP-127, 130–135)

- [ ] Get/List/Create/Update/Delete RPC names, request names, and response names are consistent; no `XResponse` for Create/Update/Get.
- [ ] Get/List/Delete use `google.protobuf.Empty` only where appropriate (Delete returns `Empty`; Get/List return resource/response messages).
- [ ] Every List request has a `parent` (except `ListOrganizations`, which is top-level) and every List response has the plural resource field as field 1.
- [ ] HTTP verbs are correct: GET for Get/List, POST for Create and custom methods, PATCH for Update, DELETE for Delete.
- [ ] `google.api.http` on Create/Update maps `body` to the resource field (`issue`, `comment`, `project`, `member`).
- [ ] `google.api.http` on List methods omits `body` entirely.
- [ ] Update paths bind a nested field (`{issue.name=...}`), not a separate `name` request field.
- [ ] Path templates use `*` for single segments and no `**` where a fixed parent depth is required.
- [ ] `google.api.method_signature` exists exactly once on each standard method and matches its signature (`name`, `parent`, `parent,{resource},{resource}_id`, `{resource},update_mask`).
- [ ] Top-level `ListOrganizations` uses `method_signature = ""`.
- [ ] Non-path/non-body fields are left to automatic query-parameter transcoding; no invalid `query_parameters` key was used.
- [ ] Resource names in paths do not include a version segment (`v1` appears only in the HTTP path prefix).

## 3. Create with caller-chosen ID (AIP-133)

- [ ] `CreateIssueRequest` has `parent`, `issue_id`, and `issue`; `issue_id` is `REQUIRED` and documented with the exact regex `^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$`.
- [ ] `issue_id` exists only on the request, not as an input field on `Issue`.
- [ ] The service ignores `Issue.name` supplied in the body of Create.
- [ ] Duplicate visible names return `ALREADY_EXISTS`; duplicates not visible to the caller return `PERMISSION_DENIED` (no existence leak).
- [ ] Malformed IDs return `INVALID_ARGUMENT` with reason `INVALID_ISSUE_ID`.
- [ ] Create is synchronous and strongly consistent: the returned resource equals a subsequent Get (subject to server-set fields).
- [ ] The same caller-chosen-ID pattern is applied to Project, OrganizationMember, and Comment.
- [ ] Permission on the parent is checked before checking whether the parent exists.

## 4. Partial update and field masks (AIP-134, 161, 154)

- [ ] `UpdateIssueRequest.update_mask` is `google.protobuf.FieldMask`, named `update_mask`, and documented as relative to `Issue` (e.g. `priority`, not `issue.priority`).
- [ ] Only paths in the mask are written; fields present in the body but absent from the mask are provably untouched (test case: send a changed `title` with `updateMask=priority`).
- [ ] Omitted mask updates all populated fields; explicitly empty mask returns the unchanged resource as a no-op.
- [ ] Unknown paths and paths into a repeated field (`labels.0`) return `INVALID_ARGUMENT` with reason `INVALID_UPDATE_MASK`.
- [ ] Output-only fields named in the mask (`state`, `name`, `issue_id`, `creator`, timestamps, `etag`) are ignored rather than rejected, so the same mask works for read and write.
- [ ] `labels` is only writable as a whole repeated field; mask update replaces the entire list.
- [ ] Full-replacement wildcard `*` is explicitly supported/documented, with the caveat about future fields; or explicitly rejected — the choice must be documented and consistent.
- [ ] Update has no side effects: no state change, no notification side effect requested by the client, and no audit event requested by the client.
- [ ] `Issue.etag` has **no** field_behavior annotation on the resource (AIP-154) and is `OPTIONAL` where used on request messages.
- [ ] Stale etag returns `ABORTED` with reason `ETAG_MISMATCH`; absent etag is allowed.
- [ ] `UpdateComment` follows the same mask semantics.

## 5. List: pagination, filtering, ordering (AIP-132, 158, 160)

- [ ] `page_size` (default 50, max 1000, coerce above max, reject negative) and `page_token` appear on **every** List request, including audit events.
- [ ] `next_page_token` appears on every List response, is empty only at end of collection, and is never a streaming response.
- [ ] Tokens are opaque, URL-safe, and carry no authorization; authorization is re-run on every page.
- [ ] Requests with a token but a changed `parent`, `filter`, or `order_by` return `INVALID_ARGUMENT`; a changed `page_size` is honored.
- [ ] `total_size`, if present, is documented as an estimate measured after filtering.
- [ ] Exactly one `string filter` field per List request; no parallel structured filter fields.
- [ ] Filter grammar follows AIP-160: `AND`/`OR`/`NOT`/`-`, `=`/`!=`/`<`/`<=`/`>`/`>=`, `:`, `.`, documented precedence, RFC-3339 timestamps.
- [ ] Enum fields (`state`, `priority`, `type`) are compared with equality only; ordering comparisons on enums are not offered.
- [ ] Filterable fields are documented and limited for bare literals (`title`, `description`); malformed filters return `INVALID_ARGUMENT` with reason `INVALID_FILTER`.
- [ ] `order_by` supports documented field paths and ` desc`, defaults to `create_time desc, name`, and uses `name` as a deterministic tie-breaker.
- [ ] There is no cross-project "list all issues" method; aggregated search is deferred to a future AIP-159 method.

## 6. Archive as a state transition (AIP-136, 216)

- [ ] `Issue.state` is `OUTPUT_ONLY` and cannot be set on Create or written through `UpdateIssue`, even via field mask.
- [ ] `ArchiveIssue` is a resource-based custom method: verb + singular noun, no prepositions, no standard-method verb in the name, no `Async` suffix.
- [ ] HTTP is `POST .../issues/{issue}:archive`, `body: "*"`, verb in URI matches the RPC verb, and `name` is the only path variable.
- [ ] Transition is `ACTIVE → ARCHIVED` only; other states (including already-archived with a fresh request) return `FAILED_PRECONDITION` with reason `INVALID_STATE_TRANSITION`.
- [ ] Response is the full updated `Issue` with `state = ARCHIVED`, `archive_time` set, and a new `etag`.
- [ ] State change, timestamps, etag refresh, and `IssueArchivedDetails` audit event are committed atomically.
- [ ] Retry with the same `request_id` returns the original success rather than a spurious `FAILED_PRECONDITION`.
- [ ] Archived issues are still readable and listable; comment creation returns `FAILED_PRECONDITION`.
- [ ] Design doc records why a custom method was chosen over `updateMask=state` and considers a future `UnarchiveIssue` sibling.
- [ ] No long-running operation is used (mutations are fast); if that changes, response becomes `Operation` with `response_type: "Issue"`, not an `Async`-named RPC.

## 7. Multi-tenancy, authorization, and isolation (AIP-211, 193)

- [ ] Tenant is derived solely from `organizations/{organization}` in the resource name; no client-supplied tenant header/query parameter.
- [ ] All issue, comment, and audit-event traffic is scoped to a single project and therefore a single organization.
- [ ] `assignee` must resolve to a `User` who is a member of the same organization; cross-tenant references are rejected.
- [ ] Permissions are documented for each method and inherit down the organization → project → issue hierarchy.
- [ ] Permission check precedes existence check: unauthorized callers receive `PERMISSION_DENIED` whether or not the resource exists.
- [ ] Authorized callers addressing a missing resource receive `NOT_FOUND`.
- [ ] Audit events inherit issue read visibility but are immutable to all callers.

## 8. Errors (AIP-193)

- [ ] All errors use canonical `google.rpc.Code` values and include `google.rpc.ErrorInfo` in `details` with domain `issuetracker.googleapis.com`.
- [ ] `ErrorInfo.reason` values are stable UPPER_SNAKE_CASE strings, unique per logical error, and repeated request-specific values are in `ErrorInfo.metadata` rather than parsed from `message`.
- [ ] Error table covers: permission denied, not found, duplicate ID, invalid ID/mask/filter/reference, invalid transition, stale etag, invalid field value.
- [ ] HTTP/JSON clients receive the standard `{"error": {...}}` envelope; no custom error schema.
- [ ] No partial errors in any method.

## 9. Idempotency and retries (AIP-155, 194)

- [ ] Mutating requests that support retries carry optional `string request_id` annotated `(google.api.field_info).format = UUID4` and `OPTIONAL`.
- [ ] `request_id` appears on requests only, never on resources.
- [ ] Duplicate requests return the original successful response (or a documented current-state equivalent) for a documented retention window (24h).
- [ ] Retryable codes and client retry behavior are documented (no retry on `INVALID_ARGUMENT`, `ALREADY_EXISTS`, or `FAILED_PRECONDITION` without a changed request).

## 10. Proto hygiene, field behavior, and documentation (AIP-190, 192, 202, 203)

- [ ] Every field on every request message has a `google.api.field_behavior` annotation; no `FIELD_BEHAVIOR_UNSPECIFIED`.
- [ ] Resource fields have `IDENTIFIER`, `OUTPUT_ONLY`, `REQUIRED`, `OPTIONAL`, `IMMUTABLE`, or `UNORDERED_LIST` as appropriate; the etag exception is respected.
- [ ] Every field has a comment explaining format and semantics; resource-name comments state the exact format.
- [ ] Field numbers are unique within each message and are treated as permanent.
- [ ] Message names use UpperCamelCase; field names use snake_case; enum values use UPPER_SNAKE_CASE.
- [ ] Timestamps use `google.protobuf.Timestamp` and document RFC-3339 JSON representation (AIP-142).
- [ ] The proto file parses/compiles with the imported Google API annotations (`annotations`, `client`, `field_behavior`, `field_info`, `resource`) and well-known types.

## 11. Versioning and compatibility (AIP-180, 185)

- [ ] `v1` appears in HTTP paths and package name only; resource names and references are versionless.
- [ ] No breaking changes hidden in "v1": no removed/renamed fields, no newly-required fields, no behavior-annotation downgrades.
- [ ] Pagination, filtering, and ordering shipped in the first release; none are "to be added later".
- [ ] Adding new `Issue.State` values is documented as non-breaking, with guidance to handle unknown enum values.
- [ ] Declarative-friendliness is not claimed while `ArchiveIssue` exists; this is stated in the design doc.

## 12. Open items to resolve in the review meeting

- [ ] Confirm whether comment deletion should be hard delete (current design) or AIP-164 soft delete with `delete_time` and `show_deleted`.
- [ ] Confirm `labels` stays `repeated string` (v1) rather than a map requiring non-standard field-mask key traversal.
- [ ] Confirm audit-event retention (default 400 days) and whether older events are deleted or archived.
- [ ] Confirm whether `ListOrganizations` should support AIP-160 `filter` (currently omitted) or stay minimal.
- [ ] Confirm whether a future `UnarchiveIssue` custom method is needed and what states it would allow.
