# Video Transcription API — AIP-Aligned Design

## Scope

A Google-style Cloud API (`v1`, gRPC + HTTP/JSON transcoding) for a service where a transcription job runs for several minutes. Requirements: submit a job, check status, cancel, download a transcript artifact, and emit a completion event.

This document deliberately separates **normative AIP rules** from **general software architecture advice** (which is useful but is *not* required by AIP).

---

## 1. AIP rules (normative)

### 1.1 Resource-oriented model — AIP-151, AIP-162, AIP-194

Model nouns, not actions. The job is a `Transcription` resource; the artifact is a singleton child `Transcript` resource.

| Resource | Full resource name |
| --- | --- |
| `Transcription` (the job) | `projects/{project}/locations/{location}/transcriptions/{transcription}` |
| `Transcript` (the finished artifact) | `projects/{project}/locations/{location}/transcriptions/{transcription}/transcript` |

- Use the plural collection segment `transcriptions` in URLs and the singular `Transcription` in message names (AIP-194).
- Reference resources by their **full resource name string**, never by a bare numeric ID (AIP-162).
- Declare `(google.api.resource)` descriptors with `type`, `pattern`, `plural`, and `singular` so generated clients and IAM/auditing can understand the type.
- Do **not** create a separate `TranscriptionStatus` resource: state is a field on the resource (AIP-124).

### 1.2 Standard methods — AIP-132, AIP-133, AIP-134, AIP-136, AIP-137, AIP-203

| Need | AIP-aligned solution |
| --- | --- |
| Submit a job | `CreateTranscription` (AIP-134) with `parent`, `transcription`, optional `transcription_id` (idempotency key) |
| Status endpoint | `GetTranscription` (AIP-132) — read `Transcription.state`, timestamps, and `error` |
| List jobs | `ListTranscriptions` (AIP-133) with `page_size` / `page_token` / `next_page_token` (AIP-158) |
| Cancel | **Operations mixin** `CancelOperation` (AIP-121) — *not* a custom `CancelTranscription` method (AIP-137) |
| Download artifact | `GetTranscript` (AIP-132) on the singleton child resource |
| Cleanup | `DeleteTranscription` (AIP-136), optional depending on retention policy |

Use custom methods only when no standard method fits (AIP-137). None are required here.

### 1.3 Long-running operations — AIP-121

- `CreateTranscription` returns `google.longrunning.Operation`, because the work takes minutes. It does **not** return a bare `Transcription`.
- `Operation.metadata` is a typed message (`CreateTranscriptionMetadata`), not a free-form string. It carries the full `transcription_name` so clients can correlate the LRO with the resource.
- `Operation.response` is the `Transcription` resource on success; `Operation.error` is a `google.rpc.Status` on failure.
- Expose the `google.longrunning.Operations` mixin (`GetOperation`, `ListOperations`, `CancelOperation`, `WaitOperation`) via the service config. Cancellation is `CancelOperation(name)` and is **best-effort**; document this and mirror the outcome in `Transcription.state = CANCELLED`.
- There is one durable status source (`Transcription.state`); the `Operation` is the transport wrapper. Avoid a second custom "status" endpoint.
- Declare `response_type` / `metadata_type` via `google.longrunning.operation_info` so generated clients can unwrap the `Any` payloads.

### 1.4 Fields, enums, and behavior — AIP-124, AIP-170, AIP-182, AIP-193, AIP-220

- Apply `google.api.field_behavior` consistently:
  - `REQUIRED`: `parent`, `transcription`, `source_uri`, resource `name` on Get.
  - `IMMUTABLE`: `source_uri`, `language_code`, `name`.
  - `OUTPUT_ONLY`: `name`, `state`, timestamps, `error`, `transcript_uri`, `Transcript.content`, `Transcript.download_uri`.
  - `OPTIONAL`: `transcription_id`, `filter`, `order_by`, `labels`.
- State enum (AIP-124, AIP-170): `STATE_UNSPECIFIED = 0`, then `PENDING`, `RUNNING`, `SUCCEEDED`, `FAILED`, `CANCELLED`. Never omit the zero value.
- Use `google.protobuf.Timestamp` for `create_time` / `start_time` / `end_time` (AIP-182).
- Use `google.rpc.Status` for both the LRO error and the resource-level `error` field (AIP-152).
- Use `google.api.resource_reference` annotations on name fields to express reference types.

### 1.5 HTTP/JSON transcoding — AIP-210, AIP-211, AIP-212

- Annotate every RPC with `google.api.http`.
- Create: `POST /v1/{parent=projects/*/locations/*}/transcriptions` with `body: "transcription"`.
- Get/Delete: `GET|DELETE /v1/{name=projects/*/locations/*/transcriptions/*}`.
- List: `GET /v1/{parent=projects/*/locations/*}/transcriptions`, with `page_size`, `page_token`, `filter`, `order_by` as query parameters (AIP-211, AIP-160, AIP-161).
- Artifact: `GET /v1/{name=projects/*/locations/*/transcriptions/*/transcript}`.
- Colon-verb custom-method URLs are unnecessary because no custom methods are introduced.

### 1.6 Errors — AIP-152

Use canonical `google.rpc.Code` values: `INVALID_ARGUMENT` (bad input), `NOT_FOUND`, `PERMISSION_DENIED`, `ABORTED`/`ALREADY_EXISTS` (duplicate `transcription_id`), `RESOURCE_EXHAUSTED` (quota), `FAILED_PRECONDITION` (artifact not ready, cancel after completion). Return structured details (`BadRequest`, `ResourceInfo`, `RetryInfo`, `ErrorInfo`) where applicable.

### 1.7 Versioning and documentation — AIP-141, AIP-215

- Package is `google.cloud.transcription.v1`; changes in `v1` must be additive and backward compatible.
- Document every RPC, message, and field with leading comments, explicitly describing best-effort cancellation, artifact availability window, and event delivery guarantees.

### 1.8 Event notification — AIP boundary

AIP does **not** define an eventing protocol. The AIP-relevant part is consistency of the payload:

- The event payload should carry the **full resource name** of the `Transcription` and use the same `State` enum vocabulary. Do not invent a parallel status value (e.g., a second `completed` boolean) that can drift from `Transcription.state`.
- A CloudEvents / `google.events`-style envelope such as `TranscriptionFinishedEvent { Transcription transcription = 1; }` follows Google Cloud event conventions, but is a convention, not an AIP rule.
- The LRO remains the primary completion signal for the caller that submitted the job; the event is a secondary notification for other subscribers. That is an architectural decision, not an AIP requirement.

---

## 2. General software architecture advice (NOT AIP rules)

These are implementation recommendations. They do not derive from AIP and should be evaluated on their own merits.

- **Durable execution:** persist jobs in a database; use a managed queue (e.g., Pub/Sub) between the API layer and transcription workers. Workers update state transactionally (`PENDING → RUNNING → SUCCEEDED|FAILED|CANCELLED`).
- **Cancellation is cooperative:** set a cancel flag, have workers check between chunks, and resolve cancel-vs-finish races with a single atomic state transition. Delete or expire partial output objects.
- **Artifact delivery:** store transcripts in object storage; return a short-lived signed URL (`Transcript.download_uri`) rather than streaming large bytes through gRPC. Keep `Transcript.content` for small transcripts only, or drop the field entirely and rely on the URI.
- **Event delivery:** publish to a topic scoped per project/region. Assume at-least-once delivery; consumers must deduplicate by full resource name. Use a dead-letter topic, exponential backoff with jitter, and idempotent handlers.
- **Security & privacy:** enforce IAM on the parent resource, validate media type/size, apply encryption (CMEK where required), redact PII as needed, and audit all state changes and artifact accesses. Scope signed URLs tightly with short TTLs.
- **Observability:** structured logs keyed by `transcription_name`, traces spanning API → queue → worker, and metrics for queue depth, job duration, failure rate, and cancellation latency. Define SLOs around job completion and event lag.
- **Quotas & cost:** per-project concurrency and rate limits; lifecycle policies to expire transcripts; store URIs rather than blobs in the database.
- **Multi-region:** choose `locations` deliberately; keep input, worker, output, and topic in the same region when data residency matters.

---

## 3. Requirement → design mapping

| Requirement | AIP mechanism | Non-AIP implementation detail |
| --- | --- | --- |
| Submit job | `CreateTranscription` returning LRO (AIP-121, AIP-134) | Queue + workers, `transcription_id` idempotency |
| Status | `GetTranscription` / `GetOperation`, `state` field (AIP-132, AIP-124) | Durable job table |
| Cancel | `CancelOperation` mixin (AIP-121) | Cooperative cancellation flag |
| Download | `GetTranscript` singleton resource (AIP-132) | Object storage + signed URL |
| Completion event | AIP-consistent resource name/state in payload | Pub/Sub topic, at-least-once, dedupe |
