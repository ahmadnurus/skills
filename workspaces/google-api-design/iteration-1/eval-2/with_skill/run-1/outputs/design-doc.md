# API Design: Video Transcription API

> Status: draft · Version: v1 · Stability: beta (target)
> Audience: application developers integrating transcription into media workflows · Owner: Media AI API team

## Summary

The Video Transcription API lets a caller submit a video for transcription, track the multi-minute work, cancel it, and retrieve a downloadable transcript artifact. The public surface is resource-oriented: a `Transcript` resource is created under a Cloud project, and creation returns a `google.longrunning.Operation` ([AIP-151](https://google.aip.dev/151)) because the work takes minutes. Status and cancellation use the standard `google.longrunning.Operations` service rather than bespoke polling or cancel fields. The resulting transcript is retrieved as a short-lived signed URL via one justified custom method. Event notification is described only in the separately labeled architecture section: there is no general AIP governing event delivery.

Explicitly out of scope for v1: recurring/scheduled jobs, batch transcription, inline media upload, customer-supplied output buckets, and multi-region failover.

## Assumptions and constraints

- Greenfield API, no legacy surface to migrate. Assumed public/beta target, so a design review is expected ([AIP-100](https://google.aip.dev/100)).
- The parent is an existing Cloud project identifier (`projects/{project}`). The API does not define a `Project` resource; it only references the name.
- A transcription takes several minutes (well beyond the ~10s rule of thumb in [AIP-151](https://google.aip.dev/151)), so a synchronous `Create` response is not viable.
- Each submission is one-shot: there is no separate "configure" and "run" lifecycle, no recurrence, and no distinct permissions for configuration vs. execution. This is why the [AIP-152](https://google.aip.dev/152) jobs pattern is **considered and rejected** in favor of an LRO (see Common patterns).
- Operation records are retained for 30 days after completion; `Transcript` resources and artifacts are retained per project retention configuration (an engineering decision, not an AIP rule).
- A signed download URL expires quickly; therefore it is not stored as a "steady" field on the resource. Clients call `FetchTranscript` when they need to download.
- **Scope separation:** resource naming, method choice, LRO/status/cancellation, field types/behaviors, errors, HTTP mappings, and versioning below are AIP-governed. Worker queues, object storage, the completion event/Pub/Sub topic, quotas, retries, and observability in the architecture section are general engineering advice and are **not** AIP rules.

## Goals / non-goals

- **Goal:** A consistent, discoverable surface where submitting, observing, cancelling, and downloading a transcript feel like other Google APIs.
- **Goal:** Status and cancellation require no API-specific machinery beyond the standard Operations service.
- **Goal:** Make the resource usable from declarative tooling where possible: `Get`/`List` show a state enum even while work is in flight ([AIP-151](https://google.aip.dev/151), [AIP-216](https://google.aip.dev/216)).
- **Non-goal:** Defining a generic notification or webhook standard in the API surface.
- **Non-goal:** Exposing worker topology, object-store buckets, or internal job IDs as public resources.

## Resource model

### Resource hierarchy

```text
<external parent>
└── projects/{project}
    └── transcripts/{transcript}
```

| Resource type | Pattern | Parent | Singular / plural | Owner | Declarative-friendly? |
| --- | --- | --- | --- | --- | --- |
| `videotranscription.googleapis.com/Transcript` | `projects/{project}/transcripts/{transcript}` | `projects/{project}` (external) | `transcript` / `transcripts` | Video Transcription API | no (operational; LRO state transitions) |

Notes on associations, cycles, and references ([AIP-121](https://google.aip.dev/121), [AIP-122](https://google.aip.dev/122), [AIP-124](https://google.aip.dev/124)):

- There is one user-facing noun: `Transcript`. It carries both the immutable request configuration and the output-only result metadata; a separate "Job" resource would duplicate state and create a two-resource create sequence for a one-shot operation.
- `parent` is only a reference to an external project name. No `Project` message is embedded ([AIP-122](https://google.aip.dev/122)).
- No cycles exist: `Transcript` has no user-settable cross-resource references. The artifact is not modeled as an API resource because the API does not own its lifecycle; `FetchTranscript` returns a URL to bytes held by the storage subsystem.
- Collection IDs `projects` and `transcripts` are lowercase plural `camelCase`; pattern variables are `{project}` and `{transcript}` and follow the singular type naming rule ([AIP-123](https://google.aip.dev/123)).
- `Transcript` is not declarative-friendly: it has a transient operation and imperative cancellation via the Operations service. `reconciling`/`etag`-driven declarative lifecycle ([AIP-128](https://google.aip.dev/128)) is deliberately not applied; `etag` is still present for optimistic concurrency on `Update`.

## Method matrix

| RPC | Resource/collection | HTTP mapping | AIP category | Why this category | Errors |
| --- | --- | --- | --- | --- | --- |
| `GetTranscript` | `projects/*/transcripts/*` | `GET /v1/{name=projects/*/transcripts/*}` | Standard ([AIP-131](https://google.aip.dev/131)) | Resource must be observable after create | `NOT_FOUND`, `PERMISSION_DENIED` |
| `ListTranscripts` | `projects/*/transcripts` | `GET /v1/{parent=projects/*}/transcripts` | Standard ([AIP-132](https://google.aip.dev/132)) | Clients need a paginated collection | `INVALID_ARGUMENT`, `PERMISSION_DENIED` |
| `CreateTranscript` | `projects/*/transcripts` | `POST /v1/{parent=projects/*}/transcripts` (`body: "transcript"`) | Standard + LRO ([AIP-133](https://google.aip.dev/133), [AIP-151](https://google.aip.dev/151)) | Work takes minutes; response type is `Operation` resolving to `Transcript` | `INVALID_ARGUMENT`, `ALREADY_EXISTS`, `PERMISSION_DENIED`, `RESOURCE_EXHAUSTED` |
| `UpdateTranscript` | `projects/*/transcripts/*` | `PATCH /v1/{transcript.name=projects/*/transcripts/*}` (`body: "transcript"`) | Standard ([AIP-134](https://google.aip.dev/134)) | Only user-owned metadata (`display_name`) is mutable | `NOT_FOUND`, `ABORTED` (etag), `INVALID_ARGUMENT` |
| `DeleteTranscript` | `projects/*/transcripts/*` | `DELETE /v1/{name=projects/*/transcripts/*}` | Standard ([AIP-135](https://google.aip.dev/135)) | Remove resource and its artifact metadata | `NOT_FOUND`, `FAILED_PRECONDITION` (still running), `PERMISSION_DENIED` |
| `FetchTranscript` | `projects/*/transcripts/*` | `POST /v1/{name=projects/*/transcripts/*}:fetch` (`body: "*"`) | Custom ([AIP-136](https://google.aip.dev/136)) | Standard `Get` returns the resource, not freshly minted download credentials; issuing a signed URL is a side effect, so `POST` is required | `NOT_FOUND`, `FAILED_PRECONDITION` (not `SUCCEEDED`), `PERMISSION_DENIED` |
| `Operations.GetOperation` | `operations/*` | `GET /v1/{name=operations/*}` | Provided by `google.longrunning` ([AIP-151](https://google.aip.dev/151)) | This **is** the status endpoint; no `GetTranscriptStatus` is defined | `NOT_FOUND`, `PERMISSION_DENIED` |
| `Operations.CancelOperation` | `operations/*` | `POST /v1/{name=operations/*}:cancel` | Provided by `google.longrunning` ([AIP-151](https://google.aip.dev/151)) | This **is** cancellation; no `CancelTranscript` is defined | `NOT_FOUND`, `FAILED_PRECONDITION`, `PERMISSION_DENIED` |

Every non-singleton resource has `Get` and `List` ([AIP-121](https://google.aip.dev/121)). `Update` is included because `display_name` is user-owned and mutable, even though most configuration fields are `IMMUTABLE`. The `Operations` service is implemented as required by [AIP-151](https://google.aip.dev/151); it is imported, not redefined.

## Field and type decisions

| Field | Type | Behavior | Reason / AIP |
| --- | --- | --- | --- |
| `name` | `string` | `IDENTIFIER` | Canonical resource name, first field ([AIP-122](https://google.aip.dev/122), [AIP-203](https://google.aip.dev/203)) |
| `display_name` | `string` | `OPTIONAL` | Human-readable, mutable, ≤63 chars ([AIP-148](https://google.aip.dev/148)) |
| `input_uri` | `string` | `REQUIRED`, `IMMUTABLE` | Source video URI; arbitrary URI named `uri` ([AIP-140](https://google.aip.dev/140)) |
| `language_code` | `string` | `OPTIONAL`, `IMMUTABLE` | IETF BCP-47 code ([AIP-143](https://google.aip.dev/143)) |
| `output_format` | `Transcript.OutputFormat` | `OPTIONAL`, `IMMUTABLE` | Enum with meaningful zero value ([AIP-126](https://google.aip.dev/126)) |
| `state` | `Transcript.State` | `OUTPUT_ONLY` | `PENDING`/`RUNNING`/`SUCCEEDED`/`FAILED`/`CANCELLED` ([AIP-216](https://google.aip.dev/216)) |
| `create_time`, `update_time`, `complete_time` | `google.protobuf.Timestamp` | `OUTPUT_ONLY` | Absolute times with `_time` suffix ([AIP-142](https://google.aip.dev/142), [AIP-148](https://google.aip.dev/148)) |
| `media_duration` | `google.protobuf.Duration` | `OUTPUT_ONLY` | Input media span ([AIP-142](https://google.aip.dev/142)) |
| `result` | `Transcript.Result` | `OUTPUT_ONLY` | Stable artifact metadata; `mime_type` is an IANA media type ([AIP-143](https://google.aip.dev/143)) |
| `etag` | `string` | no behavior annotation | Resource checksum per [AIP-154](https://google.aip.dev/154); request copies are `OPTIONAL` |
| `transcript_id` | `string` (request) | `OPTIONAL` | Caller ID on create, RFC-1034 lowercase, duplicates → `ALREADY_EXISTS` ([AIP-122](https://google.aip.dev/122), [AIP-133](https://google.aip.dev/133)) |
| `page_size`, `page_token` | `int32`, `string` (request) | `OPTIONAL` | Mandatory pagination fields ([AIP-158](https://google.aip.dev/158)) |
| `download_url`, `expire_time` | `string`, `Timestamp` (custom response) | not annotated | Short-lived HTTPS URL only; named `url` per [AIP-140](https://google.aip.dev/140) |

- Standard fields reused: `name`, `display_name`, `create_time`, `update_time`, `expire_time`, `etag`.
- Well-known types: `google.protobuf.Timestamp`, `google.protobuf.Duration`, `google.protobuf.FieldMask`, `google.rpc.Status`. No money or complex quantities are needed.
- Enums: `State.STATE_UNSPECIFIED = 0` and `OutputFormat.OUTPUT_FORMAT_UNSPECIFIED = 0` are meaningful defaults meaning "not provided"; new state values may be added, and clients must tolerate them ([AIP-180](https://google.aip.dev/180)).
- Sensitive fields: no secrets are accepted. `input_uri` must not embed credentials; callers use service identity. Signed URLs are returned only from `FetchTranscript` and never persisted on the resource or logged ([AIP-147](https://google.aip.dev/147)).
- Field numbers are unique within each message and none are reused; removal would reserve the number ([AIP-180](https://google.aip.dev/180)).

## Common patterns

For each pattern present, why it is needed and what it commits us to:

- **Pagination ([AIP-158](https://google.aip.dev/158)):** `ListTranscripts` must page from day one with opaque tokens, documented default (50) and maximum (1000), and `next_page_token` only when more pages exist. Changing the default later is risky.
- **Field masks ([AIP-134](https://google.aip.dev/134), [AIP-161](https://google.aip.dev/161)):** `UpdateTranscript` uses `update_mask`; only `display_name` is writable. Output-only fields are ignored even if named in the mask.
- **Long-running operations ([AIP-151](https://google.aip.dev/151)):** `CreateTranscript` returns `Operation` with `response_type: "Transcript"` and `metadata_type: "TranscriptOperationMetadata"`. Changing either type is breaking. The resource appears in `Get`/`List` while unusable, marked by `state` ([AIP-216](https://google.aip.dev/216)). Failures before start are normal errors; failures during execution are `Operation.error` (`google.rpc.Status`). Operations may expire after 30 days.
- **Jobs pattern considered and rejected ([AIP-152](https://google.aip.dev/152)):** a `Job` is for tasks with distinct setup/configuration and execution (recurring work or separate permissions). A transcript is a one-shot request whose configuration is supplied at creation, so it adds a needless `Run` step and a second resource. This is a deliberate pattern choice, not a deviation.
- **Custom method ([AIP-136](https://google.aip.dev/136)):** `FetchTranscript` mints a short-lived signed URL. No standard method returns download credentials, and the side effect (credential issuance/audit) rules out `GET`. Kept to one method; adding more is a separate design review.
- **Status and cancellation:** exclusively `Operations.GetOperation` and `Operations.CancelOperation`. No `status`, `progress`, `cancel_requested`, or `cancel` field is added to `Transcript`; no custom polling field is invented.

Patterns deliberately omitted and when they can be added later:

- Filtering/ordering ([AIP-160](https://google.aip.dev/160), [AIP-132](https://google.aip.dev/132)): not needed for v1; `filter` can be added later as an optional field.
- Partial responses ([AIP-157](https://google.aip.dev/157)) and read masks: not needed; adding later is feasible, removing is not.
- Import/export ([AIP-153](https://google.aip.dev/153)): no customer-supplied destination in v1; could be added as `:exportTranscript` with a `oneof destination` if that requirement appears.
- Soft delete ([AIP-164](https://google.aip.dev/164)), revisions ([AIP-162](https://google.aip.dev/162)), batch methods ([AIP-231](https://google.aip.dev/231)–[AIP-235](https://google.aip.dev/235)): deferred; none is needed for a one-shot artifact.
- Unreachable-resource reporting ([AIP-217](https://google.aip.dev/217)): deferred; add together with cross-project listing if that is introduced.

## Errors and retries

- Canonical codes ([AIP-193](https://google.aip.dev/193)): `INVALID_ARGUMENT` for malformed URIs/languages/negative `page_size`; `ALREADY_EXISTS` for duplicate `transcript_id` (or `PERMISSION_DENIED` if the duplicate is hidden); `NOT_FOUND` for authorized but missing resources/operations; `PERMISSION_DENIED` before existence checks ([AIP-211](https://google.aip.dev/211)); `FAILED_PRECONDITION` for `FetchTranscript` before `SUCCEEDED`, deleting a running transcript, or cancelling a completed operation; `ABORTED` for etag mismatch or a parallel operation that is disallowed ([AIP-151](https://google.aip.dev/151)); `RESOURCE_EXHAUSTED` for quota; `UNAVAILABLE` for transient worker unavailability.
- Every error carries `google.rpc.ErrorInfo` with a stable `(reason, domain)` pair; dynamic details go in `metadata`. Execution failures are `Operation.error`; non-terminal issues may appear in `TranscriptOperationMetadata.issues` as `google.rpc.Status`.
- Retry behavior ([AIP-194](https://google.aip.dev/194)): only `UNAVAILABLE` is auto-retried by clients. `CreateTranscript` is protected by caller-supplied `transcript_id` so a retry cannot enqueue a duplicate. `CANCELLED`, `DEADLINE_EXCEEDED`, `INVALID_ARGUMENT`, and `DATA_LOSS` are surfaced immediately. Clients poll `Operations.GetOperation` with backoff; they do not retry `Operations.CancelOperation` blindly.

## Architecture notes (general software architecture, not AIP rules)

Everything in this section is engineering guidance informed by the API shape. It is **not** AIP doctrine and should not be cited as such.

- **Event notification (not governed by an AIP):** the completion event is a product-level integration, not part of the AIP-governed surface. Publish a CloudEvent when a transcript reaches a terminal state (`SUCCEEDED`, `FAILED`, `CANCELLED`) to a project-scoped Pub/Sub topic. Suggested event type `videotranscription.googleapis.com/Transcript.Completed`, subject equal to the canonical transcript name, with payload containing transcript name, operation name, terminal state, completion time, and a stable event ID. Treat delivery as at-least-once: consumers dedupe on event ID/transcript name, and must use `Operations.GetOperation` or `GetTranscript` as the source of truth. Do **not** add a `callback_url`/webhook field to `CreateTranscriptRequest`; that would put an SSRF-prone, hard-to-evolve delivery mechanism into the public API.
- **Service boundaries / ownership:** the Video Transcription service owns `Transcript` state and answers `Get`/`List`. A separate worker pool performs media decoding and ASR; an object store holds artifact bytes; a notifier publishes events. The public API is the only authority for state transitions; workers report outcomes through an internal lease/outbox rather than writing client-visible fields arbitrarily.
- **Management vs. data plane ([AIP-111](https://google.aip.dev/111) is the only AIP concept here):** management plane = `Transcript` resources plus the standard Operations service; data plane = artifact byte transfer via signed URLs. Bytes never flow through the management API, which keeps control-plane latency and availability independent of large downloads.
- **Consistency and invariants:** persist the `Transcript` record and the `Operation` record in one transaction; update both states atomically when a worker finishes. Worker handlers are idempotent keyed by transcript name plus attempt generation. Cancellation is best effort: a worker may already have completed when cancellation arrives; the operation stays terminal and no event is retracted. Artifact metadata (`size_bytes`, `sha256_checksum`) is computed once and never recomputed on download.
- **Observability, quotas, migration:** emit metrics for queue depth, media minutes processed, cancellation rate, operation age, and event publish lag; trace the full submit → worker → operation → event path with the operation name as correlation ID. Quotas should be expressed in concurrent transcriptions and billable media minutes. There is no legacy surface to migrate; if a synchronous prototype exists, keep it private and route it through the same worker service before deprecation.
- **Deliberately deferred why:** recurring jobs (would justify revisiting [AIP-152](https://google.aip.dev/152)), multi-file/batch input, inline upload, customer-managed encryption keys, and cross-region replication. Each changes ownership or lifecycle assumptions and should be a separate design review.

## Versioning and evolution

- Versioning strategy: channel-based ([AIP-185](https://google.aip.dev/185)) with `v1alpha` → `v1beta` → `v1` packages and `/v1/...` REST paths; stable `v1` has no channel suffix. Beta is time-boxed; deprecated elements do not graduate.
- [AIP-184](https://google.aip.dev/184) date-based version identifiers are **not** used: this API uses channel-based versioning, not interface-based versioning, so requests do not carry `X-Goog-Api-Version`.
- Compatibility rules ([AIP-180](https://google.aip.dev/180)): old clients continue to work within `v1`. Never reuse field numbers, rename messages/fields, change `response_type`/`metadata_type`, or change resource name patterns. New enum values and new optional fields/methods are allowed; clients must tolerate unknown `State` values.
- Migration path from an existing surface: none (greenfield). Future major versions must coexist with `v1` and keep resource names mutually addressable.
- Documentation: every message, RPC, field, enum, and enum value is commented in American English ([AIP-192](https://google.aip.dev/192)); internal notes are wrapped in `(-- ... --)`.

## Deviations from AIP

| AIP | Rule | Reason for deviation | Mitigation |
| --- | --- | --- | --- |
| — | None | No intentional AIP violations in this design. | — |

Notes: the completion event in the architecture section is not an AIP deviation because no AIP governs event delivery. Choosing [AIP-151](https://google.aip.dev/151) over [AIP-152](https://google.aip.dev/152) is a pattern choice, not a deviation. No `aip.dev/not-precedent` comments are required; if a deviation is introduced later, it must be added to this table and to the proto comment ([AIP-100](https://google.aip.dev/100), [AIP-200](https://google.aip.dev/200)).

## Open questions

- Artifact and operation retention windows per project — owner: Storage lead; decision before beta.
- Whether to support caller-provided output destinations via `:exportTranscript` ([AIP-153](https://google.aip.dev/153)) — owner: API lead; decision at beta review.
- Whether language auto-detection is on by default and how it is represented — owner: ASR lead; decision before alpha.
- Event schema versioning and topic naming conventions — owner: Platform events lead; decision before alpha.
- Whether cancellations should be billed for media minutes already processed — owner: Product; decision before GA.

## AIP references

- [AIP-100](https://google.aip.dev/100) — API Design Review FAQ
- [AIP-111](https://google.aip.dev/111) — Planes
- [AIP-121](https://google.aip.dev/121) — Resource-oriented design
- [AIP-122](https://google.aip.dev/122) — Resource names
- [AIP-123](https://google.aip.dev/123) — Resource types
- [AIP-124](https://google.aip.dev/124) — Resource association
- [AIP-126](https://google.aip.dev/126) — Enumerations
- [AIP-127](https://google.aip.dev/127) — HTTP and gRPC Transcoding
- [AIP-128](https://google.aip.dev/128) — Declarative-friendly interfaces (considered, not applied)
- [AIP-130](https://google.aip.dev/130) — Choosing a method category
- [AIP-131](https://google.aip.dev/131) — Standard methods: Get
- [AIP-132](https://google.aip.dev/132) — Standard methods: List
- [AIP-133](https://google.aip.dev/133) — Standard methods: Create
- [AIP-134](https://google.aip.dev/134) — Standard methods: Update
- [AIP-135](https://google.aip.dev/135) — Standard methods: Delete
- [AIP-136](https://google.aip.dev/136) — Custom methods
- [AIP-140](https://google.aip.dev/140) — Field names
- [AIP-141](https://google.aip.dev/141) — Quantities
- [AIP-142](https://google.aip.dev/142) — Time and duration
- [AIP-143](https://google.aip.dev/143) — Standardized codes
- [AIP-147](https://google.aip.dev/147) — Sensitive fields
- [AIP-148](https://google.aip.dev/148) — Standard fields
- [AIP-151](https://google.aip.dev/151) — Long-running operations
- [AIP-152](https://google.aip.dev/152) — Jobs (considered and rejected)
- [AIP-153](https://google.aip.dev/153) — Import and export (deferred)
- [AIP-154](https://google.aip.dev/154) — Resource freshness validation
- [AIP-158](https://google.aip.dev/158) — Pagination
- [AIP-160](https://google.aip.dev/160) — Filtering (deferred)
- [AIP-161](https://google.aip.dev/161) — Field masks
- [AIP-180](https://google.aip.dev/180) — Backwards compatibility
- [AIP-181](https://google.aip.dev/181) — Stability levels
- [AIP-185](https://google.aip.dev/185) — API Versioning
- [AIP-190](https://google.aip.dev/190) — Naming conventions
- [AIP-191](https://google.aip.dev/191) — File and directory structure
- [AIP-192](https://google.aip.dev/192) — Documentation
- [AIP-193](https://google.aip.dev/193) — Errors
- [AIP-194](https://google.aip.dev/194) — Automatic retry configuration
- [AIP-200](https://google.aip.dev/200) — Precedent
- [AIP-203](https://google.aip.dev/203) — Field behavior documentation
- [AIP-211](https://google.aip.dev/211) — Authorization checks
- [AIP-216](https://google.aip.dev/216) — States
