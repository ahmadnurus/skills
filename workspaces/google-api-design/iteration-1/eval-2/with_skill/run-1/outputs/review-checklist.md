# API Design Review Checklist: Video Transcription API

Reviewer/Agent: Google API Design skill (self-review) · Date: 2026-11-28 · Version: v1

Mark each item pass, fail, or N/A. For every fail, link the canonical AIP and describe the fix. For every deliberate deviation, confirm there is an `aip.dev/not-precedent` comment in the proto and a rationale in the design doc.

## Resources and naming

- [x] **PASS** — Resources are user-facing nouns, not database tables or implementation types. ([AIP-121](https://google.aip.dev/121)) — `Transcript` is the single noun; workers, queues, and buckets are not exposed.
- [x] **PASS** — Resource hierarchy is acyclic and each resource has one canonical parent. ([AIP-121](https://google.aip.dev/121), [AIP-124](https://google.aip.dev/124)) — `projects/{project}` is the only parent.
- [x] **PASS** — Collection identifiers are lowercase `camelCase` plural nouns and unique within a name. ([AIP-122](https://google.aip.dev/122)) — `projects`, `transcripts`.
- [x] **PASS** — Resource name patterns alternate collections and IDs; IDs are DNS-safe. ([AIP-122](https://google.aip.dev/122)) — `projects/{project}/transcripts/{transcript}`; `transcript_id` documents RFC-1034 format.
- [x] **PASS** — Resource messages declare `google.api.resource` with `type`, `pattern`, `singular`, `plural`. ([AIP-123](https://google.aip.dev/123)) — On `Transcript`.
- [x] **PASS** — Every resource has `string name = 1` as `IDENTIFIER`; `name` is not used for display labels. ([AIP-122](https://google.aip.dev/122), [AIP-203](https://google.aip.dev/203)) — `display_name` is used for the label.
- [x] **PASS** — Requests for single resources use `name`; collection requests use `parent`; both are annotated with `resource_reference`. ([AIP-122](https://google.aip.dev/122), [AIP-123](https://google.aip.dev/123)) — `name` uses `type`, `parent` uses `child_type`.
- [x] **PASS** — Cross-resource references use name strings rather than embedded resource messages. ([AIP-122](https://google.aip.dev/122)) — Only the external project name reference exists; no embedded resources.
- [x] **PASS** — Non-singleton resources support `Get` and `List`. ([AIP-121](https://google.aip.dev/121)) — `GetTranscript` and `ListTranscripts` exist.

## Methods

- [x] **PASS** — Method category order is respected: standard → batch/aggregate → custom → streaming. ([AIP-130](https://google.aip.dev/130)) — Five standard methods, then one custom method; no streaming.
- [x] **PASS** — Every custom method has a concrete reason a standard method cannot express it. ([AIP-136](https://google.aip.dev/136)) — `FetchTranscript` mints short-lived download credentials (a side effect); `Get` cannot do this.
- [x] **PASS** — RPC names and request/response message names match the standard suffixes. ([AIP-131](https://google.aip.dev/131)–[AIP-136](https://google.aip.dev/136)) — Including `FetchTranscriptRequest`/`FetchTranscriptResponse`.
- [x] **PASS** — `Get`: `GET` on resource path, `name` field, `method_signature = "name"`. ([AIP-131](https://google.aip.dev/131))
- [x] **PASS** — `List`: `GET` on collection path, `parent`, `page_size`, `page_token`, `next_page_token`. ([AIP-132](https://google.aip.dev/132), [AIP-158](https://google.aip.dev/158))
- [x] **PASS** — `Create`: `POST` on collection, `body: "transcript"`, optional `transcript_id`. ([AIP-133](https://google.aip.dev/133))
- [x] **PASS** — `Update`: `PATCH` with `update_mask`, resource's `name` in path. ([AIP-134](https://google.aip.dev/134), [AIP-161](https://google.aip.dev/161))
- [x] **PASS** — `Delete`: `DELETE` on resource path; soft delete rules honored if present. ([AIP-135](https://google.aip.dev/135)) — Hard delete; no soft-delete fields claimed.
- [x] **PASS** — Long-running work uses `Operation` ([AIP-151](https://google.aip.dev/151)) or the jobs pattern ([AIP-152](https://google.aip.dev/152)), not custom polling fields. — `CreateTranscript` returns `Operation` with both `operation_info` types set; status is `Operations.GetOperation`, cancellation is `Operations.CancelOperation`; no `status`/`progress`/`cancel` field on `Transcript`.
- [x] **N/A** — Batch methods follow the standard batch request/response shapes and document partial failures. ([AIP-231](https://google.aip.dev/231)–[AIP-235](https://google.aip.dev/235)) — No batch methods in v1; listed as deferred in the design doc.

## Fields and types

- [x] **PASS** — Field names are `snake_case`, clear, and avoid arbitrary abbreviations. ([AIP-140](https://google.aip.dev/140), [AIP-202](https://google.aip.dev/202)) — `input_uri` and `download_url` use the URI/URL distinction.
- [x] **PASS** — Standard fields are reused with their canonical names and types. ([AIP-148](https://google.aip.dev/148)) — `name`, `display_name`, `create_time`, `update_time`, `expire_time`, `etag`.
- [x] **PASS** — Field behaviors annotate required, output-only, immutable, and identifier fields. ([AIP-203](https://google.aip.dev/203)) — All request fields annotated; resource `etag` intentionally unannotated per [AIP-154](https://google.aip.dev/154).
- [x] **PASS** — Field numbers are unique, never reused, and reserved when removed. ([AIP-180](https://google.aip.dev/180)) — Verified per message; no removals yet.
- [x] **PASS** — Time, duration, quantity, and money use well-known types or standard patterns. ([AIP-141](https://google.aip.dev/141), [AIP-142](https://google.aip.dev/142)) — `Timestamp`, `Duration`, `size_bytes`, `segment_count`, `progress_percent`.
- [x] **PASS** — Enums have a meaningful UNSPECIFIED zero value. ([AIP-126](https://google.aip.dev/126)) — `STATE_UNSPECIFIED`, `OUTPUT_FORMAT_UNSPECIFIED`.
- [x] **PASS** — Repeated fields are plural; maps/unordered lists are marked appropriately. ([AIP-144](https://google.aip.dev/144), [AIP-203](https://google.aip.dev/203)) — `transcripts`, `issues`.
- [x] **PASS** — Sensitive fields are identified; secrets are not part of resource names or logs. ([AIP-147](https://google.aip.dev/147)) — No secrets accepted; signed URL is returned only from `FetchTranscript` and not persisted.

## Patterns

- [x] **PASS** — Optional patterns (filtering, ordering, partial responses, revisions, import/export) are justified in the design doc. ([AIP-157](https://google.aip.dev/157)–[AIP-165](https://google.aip.dev/165)) — Each is explicitly deferred with rationale.
- [x] **N/A** — Filtering syntax and ordering semantics are documented if exposed. ([AIP-160](https://google.aip.dev/160), [AIP-132](https://google.aip.dev/132)) — Not exposed in v1.
- [x] **PASS** — `Update` field masks have documented semantics; unset fields are handled consistently. ([AIP-161](https://google.aip.dev/161), [AIP-149](https://google.aip.dev/149)) — Only `display_name` writable; empty mask is a no-op; output-only fields ignored.
- [x] **PASS** — Authorization failures use `PERMISSION_DENIED` vs `NOT_FOUND` consistently. ([AIP-193](https://google.aip.dev/193), [AIP-211](https://google.aip.dev/211)) — Permission checked before existence in the design doc's error strategy.
- [x] **PASS** — Retry behavior is documented for idempotent and long-running methods. ([AIP-194](https://google.aip.dev/194)) — Only `UNAVAILABLE` auto-retried; `transcript_id` protects create; cancel not blindly retried.

## Polish and evolution

- [x] **PASS** — Every message, RPC, and field has a useful American English comment. ([AIP-192](https://google.aip.dev/192)) — Including enums and enum values; internal notes are wrapped in `(-- ... --)`.
- [x] **PASS** — HTTP annotations are consistent with transcoding rules. ([AIP-127](https://google.aip.dev/127)) — No `body` on GET/DELETE; `body: "*"` on the custom method; full resource names in path variables.
- [x] **PASS** — Package, file layout, and resource type names follow conventions. ([AIP-190](https://google.aip.dev/190), [AIP-191](https://google.aip.dev/191)) — `videotranscription.v1`, `proto3`, production path noted in the proto header; single `service.proto` delivered per task instructions.
- [x] **PASS** — Versioning strategy and stability level are documented. ([AIP-181](https://google.aip.dev/181), [AIP-184](https://google.aip.dev/184), [AIP-185](https://google.aip.dev/185)) — Beta target, channel-based versioning; date identifiers explicitly not used.
- [x] **N/A** — All intentional deviations are marked `aip.dev/not-precedent` with rationale. ([AIP-100](https://google.aip.dev/100), [AIP-200](https://google.aip.dev/200)) — There are no intentional deviations; the design doc and proto both say so.

## AIP vs. general architecture separation

- [x] **PASS** — Event notification, Pub/Sub, worker queues, object storage, quotas, retries, and observability appear only in the section labeled "Architecture notes (general software architecture, not AIP rules)". — The API surface contains no callback field or event-specific RPC, and the design doc states that no AIP governs event delivery.
- [x] **PASS** — Canonical AIP links are used for non-obvious decisions instead of bare rule names. — See `design-doc.md` AIP references and inline citations.

## Consistency of deliverables

- [x] **PASS** — Design doc resource model matches the proto messages and annotations. — One `Transcript` resource with identical pattern/type in both files.
- [x] **PASS** — Method matrix matches the actual RPCs and HTTP paths. — Six API RPCs plus the two standard Operations methods are listed in both.
- [x] **PASS** — Open questions are listed with owners, not silently resolved. — Five open questions with owners and decision deadlines.

## Findings

| Severity | Location | Issue | AIP | Recommended fix |
| --- | --- | --- | --- | --- |
| — | — | None found. | — | — |

## Deviations

| AIP | Rule | Rationale | Mitigation | Comment present? |
| --- | --- | --- | --- | --- |
| — | None | No intentional AIP violations. [AIP-152](https://google.aip.dev/152) was considered and rejected in favor of [AIP-151](https://google.aip.dev/151) as a pattern choice, not a deviation. Event delivery is outside AIP scope. | Design doc records the pattern choice; proto documents why no custom status/cancel RPC exists. | N/A |

## Verdict

Ready for review — the surface is resource-oriented, long-running work uses the standard Operations pattern for status and cancellation, and non-AIP architecture advice is clearly separated.
