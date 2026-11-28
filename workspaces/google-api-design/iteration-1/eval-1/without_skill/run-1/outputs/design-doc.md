# Design review: `ReportService`

**Reviewed surface:** `ReportService` with `FetchReport`, `GetAllReports`, `MakeReport`, `ChangeReportTitle`, `WipeReport`, and `Report`.

**Verdict:** The surface must be reshaped before submission. It uses five non-standard method names, an RPC-specific "list" with non-standard pagination fields, an ad-hoc update method, and a resource model that exposes raw IDs instead of resource names. The corrected version in `service.proto` applies the standard methods from AIP-131, resource naming from AIP-122, pagination from AIP-132/AIP-158, and HTTP transcoding from AIP-127.

Severity legend: **Critical** = breaks the standard method contract / client libraries will not generate correctly; **Major** = violates resource modeling or annotation requirements; **Minor** = recommended completeness/ergonomics improvement.

---

## Critical findings

### C1. All five method names are non-standard (AIP-131)
`FetchReport`, `GetAllReports`, `MakeReport`, `ChangeReportTitle`, and `WipeReport` are custom verbs. AIP-131 requires the standard methods `Get`, `List`, `Create`, `Update`, and `Delete` for exactly these CRUD operations. Custom names break generated clients, mixin/generic tooling, and the expected HTTP mappings.

- `FetchReport` → `GetReport`
- `GetAllReports` → `ListReports`
- `MakeReport` → `CreateReport`
- `ChangeReportTitle` → `UpdateReport` (with a field mask targeting `title`)
- `WipeReport` → `DeleteReport`

### C2. `FetchReport` must be `GetReport` with a resource `name` (AIP-131, AIP-122)
The Get request was not defined in the provided surface, but the method name and return imply an ID-based lookup. AIP-131 mandates `GetReportRequest { string name = 1; }`; the field is a full resource name, not a bare `id`, and is annotated as `REQUIRED` with a `resource_reference` to the `Report` resource type. Response is the `Report` resource (already correct).

### C3. `GetAllReports` must be `ListReports` with standard pagination (AIP-132, AIP-158)
`limit` and `cursor` are non-standard names. AIP-132 requires:

- request: `int32 page_size = ...;` and `string page_token = ...;`
- response: `repeated Report reports = 1;` and `string next_page_token = 2;`

The response field name `reports` was already correct. A `parent` field is added because reports are modeled as a child collection of a project (see M1). The client sends the returned `next_page_token` back as `page_token`; there is no client-invented cursor.

### C4. `MakeReport` must be `CreateReport` (AIP-133)
Create must take `string parent`, `string report_id` (client-chosen ID, optional), and `Report report` as the resource field named after the resource. The response is the created `Report`. HTTP mapping is `POST /v1/{parent=projects/*}/reports` with `body: "report"`.

### C5. `ChangeReportTitle` must become `UpdateReport` with a field mask (AIP-134)
A single-field custom update method does not scale and cannot express partial updates consistently. AIP-134 requires `UpdateReportRequest { Report report = 1; google.protobuf.FieldMask update_mask = 2; }`, with `report.name` identifying the resource and `update_mask` containing `title` for this use case. HTTP mapping is `PATCH` with `body: "report"`; the server honors the mask (and rejects an empty mask).

### C6. `WipeReport` must become `DeleteReport` and return `google.protobuf.Empty` (AIP-135)
The delete method must be `DeleteReport(DeleteReportRequest) returns (google.protobuf.Empty)`, taking `string name`. The unqualified `Empty` in the original snippet is not a resolvable type without `import "google/protobuf/empty.proto"`. Also, AIP-135 expects deletes to be soft deletes by default; a permanent "wipe" should be modeled explicitly (e.g. `force`) rather than as the standard delete verb, and recovery can be offered via an Undelete method.

---

## Major findings

### M1. `Report.id` must be `Report.name` with a resource definition (AIP-122)
Identifier fields on resources are named `name`, not `id`, and carry the full resource path. The corrected message declares:

```
option (google.api.resource) = {
  type: "example.com/Report"
  pattern: "projects/{project}/reports/{report}"
  singular: "report"
  plural: "reports"
};
string name = 1 [(google.api.field_behavior) = IDENTIFIER];
```

All request fields that refer to a report use `resource_reference` to `example.com/Report`; `parent` uses `child_type`.

### M2. `owner_id` should be a resource reference, not a raw ID (AIP-122)
`owner_id` is an untyped foreign key. Replace with `string owner` annotated as `OUTPUT_ONLY` plus `resource_reference` to the owner resource type (`example.com/User`). If ownership is genuinely immutable and server-assigned, this also satisfies AIP-203's `IMMUTABLE`/`OUTPUT_ONLY` guidance.

### M3. `created` must be `create_time` (AIP-142)
Timestamp fields use a `_time` suffix and a verb in present tense: `google.protobuf.Timestamp create_time`. Keep `google.protobuf.Timestamp` as the type.

### M4. Missing field behavior annotations (AIP-203)
No field in the original messages declared whether it is required, output-only, or immutable. Add `google.api.field_behavior` to resource and request fields: `IDENTIFIER` on `name`, `REQUIRED` on `title` and on request `name`/`parent`/`report`, `OPTIONAL` on `page_size`, `page_token`, `filter`, `order_by`, `report_id`, `tags`, `force`, `etag`, and `OUTPUT_ONLY` on `create_time` and computed fields.

### M5. Missing HTTP transcoding annotations (AIP-127)
A Google API surface needs `google.api.http` annotations on each RPC to define the REST mapping. Add the canonical GET/GET/POST/PATCH/DELETE bindings shown in `service.proto`, plus `google.api.method_signature` options from `google/api/client.proto` for fluent client methods.

### M6. No package, version, or service configuration (AIP-191, AIP-127)
Add an explicitly versioned package (`example.report.v1`) and standard language options (`go_package`, `java_package`, etc.). Add `google.api.default_host` and `google.api.oauth_scopes` to the service so generated clients can configure the endpoint.

### M7. Unqualified `Empty` return type
`Empty` is not a local message here. Use `google.protobuf.Empty` and import `google/protobuf/empty.proto`. The corrected file also imports `field_mask.proto`, `annotations.proto`, `client.proto`, `field_behavior.proto`, and `resource.proto`.

---

## Minor findings

### N1. Pagination ergonomics (AIP-132, AIP-158)
Document a default and maximum page size in the API documentation; the server should cap `page_size` and return `INVALID_ARGUMENT` on an invalid token (AIP-140). `total_size` is added to the List response as an optional convenience field.

### N2. Filtering, ordering, and concurrency (AIP-160, AIP-134)
Optional `filter` and `order_by` are added to `ListReportsRequest` so clients do not need custom list RPCs per use case. An optional `etag` on `Report` and on `DeleteReportRequest` supports optimistic concurrency; `force` on delete supports explicit permanent removal.

### N3. `tags` remain a repeated string (AIP-203)
`repeated string tags` is acceptable; it is marked `OPTIONAL`. If tag ordering is irrelevant, annotate the field as `UNORDERED_LIST`.

---

## Method mapping summary

| Original RPC | Corrected RPC | Key change |
| --- | --- | --- |
| `FetchReport` | `GetReport` | `name` resource reference, GET binding |
| `GetAllReports` | `ListReports` | `page_size`/`page_token` → `next_page_token`, `parent` |
| `MakeReport` | `CreateReport` | `parent`, `report_id`, `report` body |
| `ChangeReportTitle` | `UpdateReport` | `report` + `update_mask` ("title") |
| `WipeReport` | `DeleteReport` | `name`, `google.protobuf.Empty`, soft delete + `force` |

## Intentional design decisions

- Reports are children of `projects/{project}`, which gives List/Create a meaningful `parent`. If reports are actually top-level, drop `parent` from List/Create and use `reports/{report}` as the pattern; all other guidance still applies.
- `owner` is modeled as a resource reference. If the owner is not addressable as a resource, keep it as an opaque string field but rename it away from `_id` only if a resource cannot be defined; the AIP-preferred form is a resource name.
- No custom methods were added; everything fits the five standard methods.
