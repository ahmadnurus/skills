# API Design Review: ReportService

> Status: draft review · Target: `example.reports.v1` · Stability: assumed beta  
> Audience: API reviewers and service implementers · Owner: unspecified

## Summary

This document reviews the proposed `ReportService` surface against Google AIP guidance and provides a corrected, resource-oriented design. The original API mirrors implementation-oriented RPC names and non-standard request shapes; the corrected version models `Report` as a named resource with standard methods, canonical field names, pagination, field behaviors, and HTTP/JSON transcoding annotations.

## Assumptions and constraints

- **Assumption:** `Report` is a management-plane resource scoped to a project: `projects/{project}/reports/{report}`. If reports are top-level, remove `parent` from collection requests and use a top-level pattern. [AIP-122](https://google.aip.dev/122), [AIP-132](https://google.aip.dev/132)
- **Assumption:** `owner` refers to a user/principal resource; the corrected proto uses `type: "iam.example.com/User"` as a placeholder reference. Replace with the actual owner resource type. [AIP-122](https://google.aip.dev/122)
- **Assumption:** The API should be AIP-first. No deliberate deviations were required; the issues are treated as correctable design defects.
- **Constraint:** Review is based on the supplied snippet only; no existing client compatibility requirements were provided. Migration from the old surface should be handled with a new major version or compatibility layer. [AIP-180](https://google.aip.dev/180), [AIP-185](https://google.aip.dev/185)

## Severity-grouped findings

### Blocker

| Severity | Location | Issue | AIP | Recommended fix |
| --- | --- | --- | --- | --- |
| Blocker | `Report` message | Resource has no canonical `name` field and no `google.api.resource` annotation. Using `id` as an ad hoc identifier prevents consistent resource naming, references, and tooling. | [AIP-122](https://google.aip.dev/122), [AIP-123](https://google.aip.dev/123), [AIP-203](https://google.aip.dev/203) | Add `string name = 1 [(google.api.field_behavior) = IDENTIFIER]` and a `google.api.resource` annotation with `type`, `pattern`, `singular`, and `plural`. |
| Blocker | `ReportService` RPCs | RPCs use non-standard verbs (`Fetch`, `GetAll`, `Make`, `ChangeReportTitle`, `Wipe`) instead of standard methods. This breaks AIP method expectations, client generation, and discoverability. | [AIP-130](https://google.aip.dev/130), [AIP-131](https://google.aip.dev/131), [AIP-132](https://google.aip.dev/132), [AIP-133](https://google.aip.dev/133), [AIP-134](https://google.aip.dev/134), [AIP-135](https://google.aip.dev/135) | Replace with `GetReport`, `ListReports`, `CreateReport`, `UpdateReport`, `DeleteReport`. Only keep a custom method if a standard method cannot express the operation. |
| Blocker | `GetAllReportsRequest/Response` | Pagination uses `limit`/`cursor` instead of `page_size`/`page_token`/`next_page_token`. This is incompatible with standard AIP pagination and makes client behavior inconsistent. | [AIP-132](https://google.aip.dev/132), [AIP-158](https://google.aip.dev/158) | Use `int32 page_size`, `string page_token`, and response `string next_page_token`; document max/default/coercion behavior. |

### Major

| Severity | Location | Issue | AIP | Recommended fix |
| --- | --- | --- | --- | --- |
| Major | All RPCs | No `google.api.http` annotations, no method signatures, and no resource reference annotations. The surface cannot be reliably transcoded or generated as a Google-style API. | [AIP-127](https://google.aip.dev/127), [AIP-131](https://google.aip.dev/131)–[AIP-135](https://google.aip.dev/135) | Add `google.api.http` and `google.api.method_signature` to each standard method; annotate `name`/`parent` with `google.api.resource_reference`. |
| Major | `FetchReport` / missing request shape | Get-like operation lacks a standard `GetReportRequest` with required `name`. | [AIP-131](https://google.aip.dev/131) | Define `GetReportRequest { string name = 1 [(google.api.field_behavior)=REQUIRED, (google.api.resource_reference).type = "...Report"]; }` and return `Report`. |
| Major | `GetAllReports` / missing request shape | List-like operation lacks required `parent`, has no child-type reference, and no ordering/filtering semantics documented. | [AIP-132](https://google.aip.dev/132), [AIP-122](https://google.aip.dev/122) | Add required `parent` with `child_type` reference; include pagination fields; add filter/order_by only if needed and documented. |
| Major | `MakeReport` | Create-like operation lacks `parent`, `report_id`, and a resource body field mapped in HTTP. | [AIP-133](https://google.aip.dev/133) | Define `CreateReportRequest` with `parent`, optional `report_id`, and `Report report` with `body: "report"`. |
| Major | `ChangeReportTitle` | Single-field mutation is modeled as a bespoke RPC. Standard partial update already covers title changes and keeps the surface uniform. | [AIP-134](https://google.aip.dev/134), [AIP-136](https://google.aip.dev/136) | Replace with `UpdateReport` using `PATCH`, `report.name` path, `body: "report"`, and `google.protobuf.FieldMask update_mask`. |
| Major | `WipeReport` | Delete-like operation uses a non-standard name and unspecified request shape; delete should use `name` and standard semantics. | [AIP-135](https://google.aip.dev/135), [AIP-164](https://google.aip.dev/164) | Use `DeleteReport(DeleteReportRequest) returns (google.protobuf.Empty)` with required `name`. If undelete is needed, use soft-delete pattern, not an ad hoc wipe RPC. |
| Major | `Report` fields | Field names/types diverge from standard conventions: `created` should be `create_time`; no `update_time`; `owner_id` uses an `_id` suffix and no resource reference. | [AIP-122](https://google.aip.dev/122), [AIP-142](https://google.aip.dev/142), [AIP-148](https://google.aip.dev/148) | Rename `created` to `create_time`, add `update_time`, rename `owner_id` to `owner` resource name string with `resource_reference`. |
| Major | All messages/fields | No field behavior annotations. Clients and generators cannot tell what is required, output-only, immutable, or identifier. | [AIP-203](https://google.aip.dev/203) | Annotate fields with `REQUIRED`, `OPTIONAL`, `OUTPUT_ONLY`, `IDENTIFIER`, `UNORDERED_LIST` as appropriate. |

### Minor

| Severity | Location | Issue | AIP | Recommended fix |
| --- | --- | --- | --- | --- |
| Minor | Proto/package | Missing package versioning, Java/file options, and API imports/structure expected for a publishable proto. | [AIP-185](https://google.aip.dev/185), [AIP-191](https://google.aip.dev/191), [AIP-215](https://google.aip.dev/215) | Place service in a versioned package (e.g., `example.reports.v1`), add standard imports/options, and keep file layout consistent. |
| Minor | `Report.title` | `title` is acceptable, but the design should be explicit about whether it is human-readable display text and whether it is required. | [AIP-140](https://google.aip.dev/140), [AIP-148](https://google.aip.dev/148) | Document `title` clearly; use `display_name` instead if it is a generic UI label. Mark required/optional explicitly. |
| Minor | `Report.tags` | Repeated field lacks order semantics. Clients may incorrectly assume stable ordering. | [AIP-144](https://google.aip.dev/144), [AIP-203](https://google.aip.dev/203) | Mark as `UNORDERED_LIST` unless order is meaningful; if order is meaningful, document it. |
| Minor | `DeleteReport` response | `google.protobuf.Empty` is acceptable, but the design should note soft-delete alternative if deletion is reversible. | [AIP-135](https://google.aip.dev/135), [AIP-164](https://google.aip.dev/164) | Keep `Empty` for hard delete; if recoverability is needed, return resource, add `Undelete`, `delete_time`, and `show_deleted`. |

## Corrected resource model

### Resource hierarchy

```text
ReportService (example.reports.v1)
└── projects/{project}
    └── reports/{report}
```

| Resource type | Pattern | Parent | Singular / plural | Owner | Declarative-friendly? |
| --- | --- | --- | --- | --- | --- |
| `reports.example.com/Report` | `projects/{project}/reports/{report}` | `projects/{project}` | `report` / `reports` | `ReportService` | Partially; standard CRUD, but no etag/reconciliation declared |

Notes:
- `Report` is a named resource; references use the resource name, not an embedded message. [AIP-122](https://google.aip.dev/122)
- The hierarchy is acyclic and has one canonical parent. [AIP-121](https://google.aip.dev/121), [AIP-124](https://google.aip.dev/124)
- `Get` and `List` are present, satisfying resource observability expectations. [AIP-121](https://google.aip.dev/121)

## Corrected method matrix

| RPC | Resource/collection | HTTP mapping | AIP category | Why this category | Errors |
| --- | --- | --- | --- | --- | --- |
| `GetReport` | `projects/*/reports/*` | `GET /v1/{name=projects/*/reports/*}` | Standard | Retrieve a single report resource. | `NOT_FOUND`, `PERMISSION_DENIED` |
| `ListReports` | `projects/*/reports` | `GET /v1/{parent=projects/*}/reports` | Standard | List reports in a parent collection with pagination. | `INVALID_ARGUMENT`, `PERMISSION_DENIED` |
| `CreateReport` | `projects/*/reports` | `POST /v1/{parent=projects/*}/reports` body=`report` | Standard | Create a new report in a collection. | `INVALID_ARGUMENT`, `ALREADY_EXISTS`, `PERMISSION_DENIED` |
| `UpdateReport` | `projects/*/reports/*` | `PATCH /v1/{report.name=projects/*/reports/*}` body=`report` | Standard | Partial update, including title changes; no custom method needed. | `NOT_FOUND`, `INVALID_ARGUMENT`, `PERMISSION_DENIED` |
| `DeleteReport` | `projects/*/reports/*` | `DELETE /v1/{name=projects/*/reports/*}` | Standard | Remove a report resource. | `NOT_FOUND`, `PERMISSION_DENIED`, `FAILED_PRECONDITION` |

## Field and type decisions

| Field | Type | Behavior | Reason / AIP |
| --- | --- | --- | --- |
| `name` | `string` | `IDENTIFIER` | Canonical resource name. [AIP-122](https://google.aip.dev/122), [AIP-203](https://google.aip.dev/203) |
| `title` | `string` | `OPTIONAL` | Human-readable report title; clear noun field. [AIP-140](https://google.aip.dev/140) |
| `owner` | `string` | `OPTIONAL`, resource reference | Resource name reference, not embedded resource or raw ID. [AIP-122](https://google.aip.dev/122) |
| `tags` | `repeated string` | `UNORDERED_LIST` | Simple labels; order not implied. [AIP-144](https://google.aip.dev/144), [AIP-203](https://google.aip.dev/203) |
| `create_time` | `Timestamp` | `OUTPUT_ONLY` | Standard creation timestamp. [AIP-142](https://google.aip.dev/142), [AIP-148](https://google.aip.dev/148) |
| `update_time` | `Timestamp` | `OUTPUT_ONLY` | Standard last-update timestamp. [AIP-142](https://google.aip.dev/142), [AIP-148](https://google.aip.dev/148) |

## Common patterns

- **Pagination (AIP-158):** Required for `ListReports`. Uses `page_size`, `page_token`, `next_page_token`; service should document default/max/coercion and treat invalid page sizes as `INVALID_ARGUMENT`. [AIP-132](https://google.aip.dev/132), [AIP-158](https://google.aip.dev/158)
- **Field masks (AIP-161):** `UpdateReport` includes `update_mask` for partial updates. Omitted mask implies all populated fields as per AIP-134. [AIP-134](https://google.aip.dev/134), [AIP-161](https://google.aip.dev/161)
- **Soft delete / revisions / LRO / jobs:** Deliberately omitted. Add soft delete only if recoverability is required; add LRO only if operations exceed typical request latency; add jobs if report generation becomes asynchronous workload management. [AIP-151](https://google.aip.dev/151), [AIP-152](https://google.aip.dev/152), [AIP-164](https://google.aip.dev/164)

## Errors and retries

- `NOT_FOUND`: resource name does not exist for an authorized caller. [AIP-193](https://google.aip.dev/193)
- `PERMISSION_DENIED`: caller lacks permission; do not leak existence. [AIP-193](https://google.aip.dev/193), [AIP-211](https://google.aip.dev/211)
- `INVALID_ARGUMENT`: malformed name, invalid page size/token, invalid field mask/path, or bad field values. [AIP-193](https://google.aip.dev/193)
- `ALREADY_EXISTS`: `report_id` collides on create. [AIP-133](https://google.aip.dev/133)
- `FAILED_PRECONDITION`: delete blocked by application state/children, if applicable. [AIP-135](https://google.aip.dev/135)
- Retry guidance: standard methods are retryable according to method semantics and transport errors; clients should not blindly retry non-idempotent creates without an idempotency strategy. [AIP-194](https://google.aip.dev/194)

## Architecture notes (general software architecture, not AIP rules)

- **Service boundaries / ownership:** `ReportService` should own report persistence, validation, and authorization for report resources.
- **Management vs. data plane:** This surface looks like management/configuration of report metadata. If report contents become large blobs or streaming data, separate content upload/download from metadata CRUD.
- **Consistency and invariants:** Create/Update/Delete should reach a steady state before returning success; if asynchronous processing is added, use AIP-151 LROs.
- **Migration:** If the old RPCs exist in production, provide a compatibility facade or versioned migration path; do not silently change method semantics in place.

## Versioning and evolution

- **Versioning strategy:** Versioned proto package and URL path (`v1`). [AIP-185](https://google.aip.dev/185)
- **Compatibility:** Do not reuse field numbers or rename existing fields in a breaking way; add new fields instead. [AIP-180](https://google.aip.dev/180)
- **Migration path:** Introduce `v1` AIP-compliant surface; deprecate old RPCs with a documented timeline if they are already exposed.

## Deviations from AIP

| AIP | Rule | Reason for deviation | Mitigation |
| --- | --- | --- | --- |
| None | — | No deliberate deviations required for the corrected design. | N/A |

## Open questions

- What is the canonical parent of `Report` (`project`, `organization`, top-level)? Owner: API owner.
- Is `owner` a user, service account, group, or polymorphic principal? Owner: IAM/domain owner.
- Should `report_id` be client-specified, server-generated, or both? AIP-133 allows optional client ID; confirm product need. [AIP-133](https://google.aip.dev/133)
- Does delete require soft delete/recovery? If yes, adopt AIP-164. [AIP-164](https://google.aip.dev/164)
- Are `tags` free-form strings or controlled vocabulary? If controlled, consider validation and documentation.

## AIP references

- [AIP-121](https://google.aip.dev/121) — Resource-oriented design
- [AIP-122](https://google.aip.dev/122) — Resource names
- [AIP-123](https://google.aip.dev/123) — Resource types
- [AIP-127](https://google.aip.dev/127) — HTTP and gRPC transcoding
- [AIP-130](https://google.aip.dev/130) — Methods
- [AIP-131](https://google.aip.dev/131) — Standard methods: Get
- [AIP-132](https://google.aip.dev/132) — Standard methods: List
- [AIP-133](https://google.aip.dev/133) — Standard methods: Create
- [AIP-134](https://google.aip.dev/134) — Standard methods: Update
- [AIP-135](https://google.aip.dev/135) — Standard methods: Delete
- [AIP-136](https://google.aip.dev/136) — Custom methods
- [AIP-140](https://google.aip.dev/140) — Field names
- [AIP-142](https://google.aip.dev/142) — Time and duration
- [AIP-144](https://google.aip.dev/144) — Repeated fields
- [AIP-148](https://google.aip.dev/148) — Standard fields
- [AIP-158](https://google.aip.dev/158) — Pagination
- [AIP-161](https://google.aip.dev/161) — Field masks
- [AIP-180](https://google.aip.dev/180) — Backwards compatibility
- [AIP-185](https://google.aip.dev/185) — API versioning
- [AIP-191](https://google.aip.dev/191) — File and directory structure
- [AIP-193](https://google.aip.dev/193) — Errors
- [AIP-203](https://google.aip.dev/203) — Field behavior documentation
- [AIP-211](https://google.aip.dev/211) — Authorization checks
