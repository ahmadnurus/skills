# Self-review checklist

Scope: `service.proto` as corrected from the original `ReportService` snippet. Every item below was checked against the corrected proto.

## Standard methods (AIP-131)

- [x] Only the five standard methods are used: `GetReport`, `ListReports`, `CreateReport`, `UpdateReport`, `DeleteReport`. No `Fetch`/`Make`/`Change`/`Wipe`/`GetAll` verbs remain.
- [x] Each method has a request message named `<Method>Request` and the standard response type (resource, `ListReportsResponse`, or `google.protobuf.Empty`).
- [x] Get/Create/Update return the `Report` resource; Delete returns `google.protobuf.Empty`.
- [x] Method signatures are declared for fluent client generation.

## List and pagination (AIP-132, AIP-158)

- [x] Request uses `page_size` (int32) and `page_token` (string) instead of `limit`/`cursor`.
- [x] Response uses `repeated Report reports = 1` and `string next_page_token = 2` instead of a client-supplied `cursor`.
- [x] Client passes `next_page_token` back as `page_token`; empty token means end of results.
- [x] A `parent` field scopes the collection and maps to the REST path.
- [x] `filter`, `order_by`, and optional `total_size` are present; documented server-side max page size and invalid-token behavior (`INVALID_ARGUMENT`) are called out in `design-doc.md`.

## Create, Update, Delete (AIP-133, AIP-134, AIP-135)

- [x] Create takes `parent`, optional `report_id`, and required `report` resource field; HTTP POST with `body: "report"`.
- [x] Update takes `report` (with `name`) and `google.protobuf.FieldMask update_mask`; HTTP PATCH with `body: "report"`; `title` is changed by setting the mask to `title`.
- [x] Delete takes `name` and returns `google.protobuf.Empty`; soft delete is the default and `force` opts into permanent removal.
- [x] No custom single-field update method remains.

## Resources and names (AIP-122, AIP-142)

- [x] `Report` has a `google.api.resource` annotation with `type`, `pattern`, `singular`, and `plural`.
- [x] The identifier field is `string name = 1`, annotated `IDENTIFIER`, and holds `projects/{project}/reports/{report}`.
- [x] `id` is gone; all request fields that reference reports use `resource_reference` to `example.com/Report` and `parent` uses `child_type`.
- [x] `owner_id` replaced with `owner`, a typed resource name with a `resource_reference` to the owner type.
- [x] `created` renamed to `create_time` (Timestamp `_time` convention).

## Field behavior and annotations (AIP-203, AIP-127, AIP-191)

- [x] `google.api.field_behavior` is set on resource fields and request fields (`REQUIRED`, `OPTIONAL`, `OUTPUT_ONLY`, `IDENTIFIER`, `UNORDERED_LIST`).
- [x] Every RPC has a `google.api.http` binding with the canonical verb and path.
- [x] Service declares `default_host` and `oauth_scopes`; file declares a `v1` package and language options.
- [x] All imported types resolve: `annotations.proto`, `client.proto`, `field_behavior.proto`, `resource.proto`, `empty.proto`, `field_mask.proto`, `timestamp.proto`.
- [x] No unqualified `Empty` remains.

## Final sanity checks

- [x] Field numbers in `Report` are stable relative to the original (1–5 retained; 6 added for `etag`).
- [x] Naming is consistent: singular resource `Report`, plural collection `reports`, snake_case fields.
- [x] Design doc lists severity-grouped findings with AIP references and an explicit old→new RPC mapping.
- [x] No custom methods, no raw-ID lookups, no undocumented pagination semantics.
