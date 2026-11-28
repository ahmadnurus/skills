# API Design Review Checklist: ReportService

Reviewer/Agent: OpenCode subagent (google-api-design skill) · Date: 2026-11-28 · Version: v1 (review of proposed surface)

Mark each item pass, fail, or N/A. For every fail, link the canonical AIP and describe the fix. For every deliberate deviation, confirm there is an `aip.dev/not-precedent` comment in the proto and a rationale in the design doc.

## Resources and naming

- [x] **Fail (original) / Pass (corrected)** — Resources are user-facing nouns, not database tables or implementation types. Original `Report` was close, but lacked resource identity model. Corrected proto models `Report` as a named resource. [AIP-121](https://google.aip.dev/121)
- [x] **Pass (corrected)** — Resource hierarchy is acyclic and each resource has one canonical parent. Assumed `projects/{project}/reports/{report}`. [AIP-121](https://google.aip.dev/121), [AIP-124](https://google.aip.dev/124)
- [x] **Pass (corrected)** — Collection identifiers are lowercase `camelCase` plural nouns and unique within a name (`projects`, `reports`). [AIP-122](https://google.aip.dev/122)
- [x] **Pass (corrected)** — Resource name patterns alternate collections and IDs; IDs are DNS-safe by assumption/convention. [AIP-122](https://google.aip.dev/122)
- [x] **Fail (original) / Pass (corrected)** — Resource messages declare `google.api.resource` with `type`, `pattern`, `singular`, `plural`. Added in corrected proto. [AIP-123](https://google.aip.dev/123)
- [x] **Fail (original) / Pass (corrected)** — Every resource has `string name = 1` as `IDENTIFIER`; `name` is not used for display labels. Original used `id`. [AIP-122](https://google.aip.dev/122), [AIP-203](https://google.aip.dev/203)
- [x] **Fail (original) / Pass (corrected)** — Requests for single resources use `name`; collection requests use `parent`; both are annotated with `resource_reference`. [AIP-122](https://google.aip.dev/122), [AIP-123](https://google.aip.dev/123)
- [x] **Fail (original) / Pass (corrected)** — Cross-resource references use name strings rather than embedded resource messages. `owner_id` replaced by `owner` resource name reference. [AIP-122](https://google.aip.dev/122)
- [x] **Fail (original) / Pass (corrected)** — Non-singleton resources support `Get` and `List`. Original had `FetchReport`/`GetAllReports` equivalents; corrected to standard `GetReport`/`ListReports`. [AIP-121](https://google.aip.dev/121)

## Methods

- [x] **Fail (original) / Pass (corrected)** — Method category order is respected: standard → batch/aggregate → custom → streaming. All operations map to standard methods. [AIP-130](https://google.aip.dev/130)
- [x] **Pass (corrected)** — Every custom method has a concrete reason a standard method cannot express it. No custom methods retained; `ChangeReportTitle` replaced by `UpdateReport`. [AIP-136](https://google.aip.dev/136)
- [x] **Fail (original) / Pass (corrected)** — RPC names and request/response message names match the standard suffixes. [AIP-131](https://google.aip.dev/131)–[AIP-136](https://google.aip.dev/136)
- [x] **Fail (original) / Pass (corrected)** — `Get`: `GET` on resource path, `name` field, `method_signature = "name"`. [AIP-131](https://google.aip.dev/131)
- [x] **Fail (original) / Pass (corrected)** — `List`: `GET` on collection path, `parent`, `page_size`, `page_token`, `next_page_token`. Original used `limit`/`cursor`. [AIP-132](https://google.aip.dev/132), [AIP-158](https://google.aip.dev/158)
- [x] **Fail (original) / Pass (corrected)** — `Create`: `POST` on collection, `body: "report"`, optional `report_id`. [AIP-133](https://google.aip.dev/133)
- [x] **Fail (original) / Pass (corrected)** — `Update`: `PATCH` with `update_mask`, resource's `name` in path. Replaced `ChangeReportTitle`. [AIP-134](https://google.aip.dev/134), [AIP-161](https://google.aip.dev/161)
- [x] **Fail (original) / Pass (corrected)** — `Delete`: `DELETE` on resource path; soft delete rules honored if present. Hard delete uses `Empty`; soft delete noted as open question. [AIP-135](https://google.aip.dev/135), [AIP-164](https://google.aip.dev/164)
- [x] **N/A** — Long-running work uses `Operation` (AIP-151) or the jobs pattern (AIP-152), not custom polling fields. No LRO needed for simple CRUD.
- [x] **N/A** — Batch methods follow the standard batch request/response shapes and document partial failures. No batch methods in scope. [AIP-231](https://google.aip.dev/231)–[AIP-235](https://google.aip.dev/235)

## Fields and types

- [x] **Fail (original) / Pass (corrected)** — Field names are `snake_case`, clear, and avoid arbitrary abbreviations. `created` renamed to `create_time`; `owner_id` renamed to `owner`. [AIP-140](https://google.aip.dev/140)
- [x] **Fail (original) / Pass (corrected)** — Standard fields are reused with their canonical names and types. Added `create_time`, `update_time`. [AIP-148](https://google.aip.dev/148)
- [x] **Fail (original) / Pass (corrected)** — Field behaviors annotate required, output-only, immutable, and identifier fields. Added across resource and requests. [AIP-203](https://google.aip.dev/203)
- [x] **Pass (corrected)** — Field numbers are unique, never reused, and reserved when removed. New design uses clean numbering; migration must reserve old numbers if evolving existing proto. [AIP-180](https://google.aip.dev/180)
- [x] **Pass (corrected)** — Time, duration, quantity, and money use well-known types or standard patterns. Uses `google.protobuf.Timestamp`. [AIP-142](https://google.aip.dev/142)
- [x] **N/A** — Enums have a meaningful UNSPECIFIED zero value. No enums defined. [AIP-126](https://google.aip.dev/126)
- [x] **Fail (original) / Pass (corrected)** — Repeated fields are plural; maps/unordered lists are marked appropriately. `tags` marked `UNORDERED_LIST`. [AIP-144](https://google.aip.dev/144), [AIP-203](https://google.aip.dev/203)
- [x] **Pass (corrected)** — Sensitive fields are identified; secrets are not part of resource names. No secrets in surface. [AIP-147](https://google.aip.dev/147)

## Patterns

- [x] **Pass (corrected)** — Optional patterns (filtering, ordering, partial responses, revisions, import/export) are justified in the design doc. Omitted patterns documented with add-later conditions. [AIP-157](https://google.aip.dev/157)–[AIP-165](https://google.aip.dev/165)
- [x] **N/A** — Filtering syntax and ordering semantics are documented if exposed. Not exposed in corrected design. [AIP-160](https://google.aip.dev/160), [AIP-132](https://google.aip.dev/132)
- [x] **Pass (corrected)** — `Update` field masks have documented semantics; unset fields are handled consistently. `update_mask` included; omitted-mask behavior documented per AIP-134. [AIP-161](https://google.aip.dev/161), [AIP-134](https://google.aip.dev/134)
- [x] **Pass (corrected)** — Authorization failures use `PERMISSION_DENIED` vs `NOT_FOUND` consistently. Documented in errors section. [AIP-193](https://google.aip.dev/193), [AIP-211](https://google.aip.dev/211)
- [x] **Pass (corrected)** — Retry behavior is documented for idempotent and long-running methods. Documented at high level. [AIP-194](https://google.aip.dev/194)

## Polish and evolution

- [x] **Fail (original) / Pass (corrected)** — Every message, RPC, and field has a useful American English comment. Corrected proto includes comments. [AIP-192](https://google.aip.dev/192)
- [x] **Fail (original) / Pass (corrected)** — HTTP annotations are consistent with transcoding rules. Added standard `google.api.http` bindings. [AIP-127](https://google.aip.dev/127)
- [x] **Fail (original) / Pass (corrected)** — Package, file layout, and resource type names follow conventions. Added `example.reports.v1`, Java options, imports. [AIP-190](https://google.aip.dev/190), [AIP-191](https://google.aip.dev/191)
- [x] **Fail (original) / Pass (corrected)** — Versioning strategy and stability level are documented. [AIP-181](https://google.aip.dev/181), [AIP-184](https://google.aip.dev/184), [AIP-185](https://google.aip.dev/185)
- [x] **Pass** — All intentional deviations are marked `aip.dev/not-precedent` with rationale. No deliberate deviations in corrected design. [AIP-100](https://google.aip.dev/100), [AIP-200](https://google.aip.dev/200)

## Consistency of deliverables

- [x] **Pass** — Design doc resource model matches the proto messages and annotations.
- [x] **Pass** — Method matrix matches the actual RPCs and HTTP paths.
- [x] **Pass** — Open questions are listed with owners, not silently resolved.

## Findings

| Severity | Location | Issue | AIP | Recommended fix |
| --- | --- | --- | --- | --- |
| Blocker | `Report` | Missing `name` as `IDENTIFIER` and missing `google.api.resource` annotation; uses `id`. | [AIP-122](https://google.aip.dev/122), [AIP-123](https://google.aip.dev/123) | Add canonical resource name field and resource annotation. |
| Blocker | `ReportService` RPCs | Non-standard RPC names (`Fetch/GetAll/Make/ChangeReportTitle/Wipe`). | [AIP-130](https://google.aip.dev/130)–[AIP-135](https://google.aip.dev/135) | Replace with standard Get/List/Create/Update/Delete methods. |
| Blocker | `GetAllReportsRequest/Response` | Non-standard pagination (`limit`/`cursor`/`cursor`). | [AIP-132](https://google.aip.dev/132), [AIP-158](https://google.aip.dev/158) | Use `page_size`, `page_token`, `next_page_token`. |
| Major | All RPCs | Missing HTTP annotations, method signatures, resource references. | [AIP-127](https://google.aip.dev/127) | Add `google.api.http`, `method_signature`, and `resource_reference` annotations. |
| Major | `ChangeReportTitle` | Bespoke field-mutation RPC instead of standard Update. | [AIP-134](https://google.aip.dev/134), [AIP-136](https://google.aip.dev/136) | Use `UpdateReport` with `update_mask`. |
| Major | `Report` fields | `created`/`owner_id` not canonical; missing `update_time`; missing field behaviors. | [AIP-140](https://google.aip.dev/140), [AIP-142](https://google.aip.dev/142), [AIP-148](https://google.aip.dev/148), [AIP-203](https://google.aip.dev/203) | Use `create_time`, `update_time`, `owner` resource reference, and annotate behaviors. |
| Minor | Proto structure | Missing versioned package, imports, and file options. | [AIP-185](https://google.aip.dev/185), [AIP-191](https://google.aip.dev/191) | Add `example.reports.v1` package and standard proto options. |
| Minor | `tags` | Repeated field order semantics unspecified. | [AIP-144](https://google.aip.dev/144), [AIP-203](https://google.aip.dev/203) | Mark `UNORDERED_LIST` or document ordering. |

## Deviations

| AIP | Rule | Rationale | Mitigation | Comment present? |
| --- | --- | --- | --- | --- |
| None | — | No deliberate deviations in corrected design. | N/A | N/A |

## Verdict

**Needs revision (original) / Ready for review (corrected draft)** — The original surface has blocker-level AIP violations in resource identity, method selection, and pagination; the corrected proto in `service.proto` resolves them, with open questions documented for parentage, owner type, delete semantics, and ID policy.