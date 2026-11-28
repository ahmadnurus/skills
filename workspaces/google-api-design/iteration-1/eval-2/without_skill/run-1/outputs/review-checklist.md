# Review Checklist — Video Transcription API

Two distinct sections: **AIP rules** (normative) and **general software architecture advice** (non-normative). Do not treat the second section as AIP compliance criteria.

---

## A. AIP compliance (normative)

### Resource model — AIP-151, AIP-162, AIP-194

- [ ] The job is modeled as a `Transcription` resource, not as an action RPC (`AIP-151`).
- [ ] Full resource name follows `projects/{project}/locations/{location}/transcriptions/{transcription}` (`AIP-162`).
- [ ] Collection segments are plural (`transcriptions`) and message names singular (`Transcription`) (`AIP-194`).
- [ ] `(google.api.resource)` descriptors declare `type`, `pattern`, `plural`, `singular` for both `Transcription` and `Transcript`.
- [ ] All name fields use `google.api.resource_reference` (`child_type` on `parent`, `type` on `name`).
- [ ] No numeric IDs are used as resource identifiers; no parallel status resource exists.
- [ ] The artifact is modeled as a singleton child resource: `.../transcriptions/{transcription}/transcript`.

### Standard methods — AIP-132, AIP-133, AIP-134, AIP-136, AIP-137, AIP-203

- [ ] `CreateTranscription` uses `parent`, `transcription`, and optional `transcription_id` (`AIP-134`).
- [ ] Status is exposed via `GetTranscription`, not a custom `GetTranscriptionStatus` (`AIP-132`, `AIP-137`).
- [ ] `ListTranscriptions` supports `page_size`, `page_token`, `next_page_token` (`AIP-133`, `AIP-158`).
- [ ] `DeleteTranscription` uses standard Delete semantics if retention cleanup is exposed (`AIP-136`).
- [ ] Artifact retrieval is `GetTranscript`, a standard Get on the singleton child (`AIP-132`).
- [ ] No custom method is introduced where a standard method suffices (`AIP-137`).

### Long-running operations — AIP-121

- [ ] `CreateTranscription` returns `google.longrunning.Operation`, not a bare `Transcription`.
- [ ] `operation_info` declares `response_type: "Transcription"` and `metadata_type: "CreateTranscriptionMetadata"`.
- [ ] `Operation.metadata` is a typed message carrying the full `transcription_name`.
- [ ] `Operation.error` is a `google.rpc.Status`; success `response` is the `Transcription` resource.
- [ ] The `google.longrunning.Operations` mixin is configured in the service config (Get/List/Cancel/Wait).
- [ ] Cancellation uses `CancelOperation(name)`, not a bespoke `CancelTranscription` RPC.
- [ ] Docs state that cancellation is best-effort and that terminal state is reflected in `Transcription.state`.
- [ ] There is a single durable status source; LRO state and resource state do not disagree by design.

### Fields, enums, and behavior — AIP-124, AIP-170, AIP-182, AIP-193, AIP-220

- [ ] `State` starts with `STATE_UNSPECIFIED = 0`, followed by `PENDING`, `RUNNING`, `SUCCEEDED`, `FAILED`, `CANCELLED` (`AIP-124`, `AIP-170`).
- [ ] `REQUIRED`: `parent`, `transcription`, `source_uri`, Get `name`.
- [ ] `IMMUTABLE`: `source_uri`, `language_code`, resource `name`.
- [ ] `OUTPUT_ONLY`: `name`, state, timestamps, `error`, `transcript_uri`, `Transcript.content`, `Transcript.download_uri`.
- [ ] `OPTIONAL`: `transcription_id`, `page_size`, `page_token`, `filter`, `order_by`, `labels`.
- [ ] Timestamps use `google.protobuf.Timestamp`; no string-encoded times (`AIP-182`).
- [ ] Errors use `google.rpc.Status` in both the LRO and `Transcription.error` (`AIP-152`).
- [ ] `google.api.method_signature` options are present for generated clients.

### HTTP/JSON transcoding — AIP-210, AIP-211, AIP-212

- [ ] Every RPC has a `google.api.http` annotation.
- [ ] Create uses `POST /v1/{parent=projects/*/locations/*}/transcriptions` with `body: "transcription"`.
- [ ] Get/Delete use `/v1/{name=...}`; List uses `/v1/{parent=...}/transcriptions`.
- [ ] Artifact uses `/v1/{name=.../transcriptions/*/transcript}`.
- [ ] Query parameters (`page_size`, `page_token`, `filter`, `order_by`) are not placed in the URL path (`AIP-211`).
- [ ] Body mapping matches the request field (`AIP-212`); no colon-verb custom URLs where none are needed.

### Errors, versioning, docs — AIP-141, AIP-152, AIP-215

- [ ] Canonical codes used: `INVALID_ARGUMENT`, `NOT_FOUND`, `PERMISSION_DENIED`, `ALREADY_EXISTS`, `RESOURCE_EXHAUSTED`, `FAILED_PRECONDITION` (`AIP-152`).
- [ ] Structured error details are attached where applicable (`BadRequest`, `ResourceInfo`, `RetryInfo`, `ErrorInfo`).
- [ ] Package is `...v1`; all changes are additive/backward-compatible (`AIP-141`).
- [ ] Every service, RPC, message, and field has a leading comment documenting behavior (`AIP-215`).

### Event notification — AIP boundary

- [ ] Event payload carries the **full resource name** of the `Transcription`.
- [ ] Event payload reuses the `State` enum; no duplicate/competing status vocabulary.
- [ ] The event is documented as a secondary notification; the LRO remains the primary completion signal for the submitter.
- [ ] Reviewer acknowledges: the eventing protocol itself is **not** governed by AIP; CloudEvents/`google.events` is a convention.

---

## B. General software architecture advice (NOT AIP rules)

These are good-practice checks for implementation, explicitly outside AIP compliance.

- [ ] Jobs are durably persisted; a queue decouples API from workers; workers update state atomically.
- [ ] Cancellation is cooperative with worker checkpoints; cancel-vs-finish races resolved by one transactional transition; partial artifacts cleaned up.
- [ ] Transcripts stored in object storage; short-lived signed URLs returned; large bytes not streamed through gRPC.
- [ ] Pub/Sub (or equivalent) topic is scoped per project/region; at-least-once delivery assumed; consumers dedupe by resource name.
- [ ] Dead-letter topic, bounded retries with exponential backoff and jitter, and alerting on undelivered events.
- [ ] IAM enforced on parent; input type/size validated; encryption/CMEK and PII handling defined; audit logging for state changes and downloads.
- [ ] Structured logs, traces across API → queue → worker, and metrics for queue depth, duration, failure rate, cancellation latency, event lag.
- [ ] Quotas/concurrency limits and lifecycle expiration for transcripts to control cost.
- [ ] Data residency reviewed for input, workers, output, and event topic within chosen `locations`.
