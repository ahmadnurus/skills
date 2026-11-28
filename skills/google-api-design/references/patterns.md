# Google AIP design-pattern reference digest

Use this when designing gRPC/proto APIs that need Google AIP-conformant request/response shapes, lifecycle methods, and error semantics.

## Contents

- [Common request/response patterns](#common-requestresponse-patterns)
  - [AIP-157 — Partial responses](#aip-157--partial-responses)
  - [AIP-158 — Pagination](#aip-158--pagination)
  - [AIP-160 — Filtering](#aip-160--filtering)
  - [AIP-161 — Field masks](#aip-161--field-masks)
- [Lifecycle patterns](#lifecycle-patterns)
  - [AIP-152 — Jobs](#aip-152--jobs)
  - [AIP-153 — Import and export](#aip-153--import-and-export)
  - [AIP-162 — Resource revisions](#aip-162--resource-revisions)
  - [AIP-163 — Change validation](#aip-163--change-validation)
  - [AIP-164 — Soft delete](#aip-164--soft-delete)
  - [AIP-165 — Criteria-based delete](#aip-165--criteria-based-delete)
- [Cross-cutting concerns](#cross-cutting-concerns)
  - [AIP-211 — Authorization checks](#aip-211--authorization-checks)
  - [AIP-217 — Unreachable resources](#aip-217--unreachable-resources)
  - [AIP-159 — Reading across collections](#aip-159--reading-across-collections)

## Common request/response patterns

### AIP-157 — Partial responses

Canonical: https://google.aip.dev/157

- APIs **MAY** support partial responses; when needed, view enumerations are the **primary** pattern. Field masks via infrastructure are the alternative.
- A view enum **SHOULD** be a `view` field on the request, named with a `-View` suffix, with at least `BASIC` and `FULL` values, defined at top level of the proto (nest it in the resource if view namespaces might collide).
- `UNSPECIFIED` **MUST** be valid (not an error), and the API **MUST** document its behavior. List defaults **SHOULD** be `BASIC`; Get/Create/Update/Soft Delete/Custom Method **SHOULD** default to `BASIC` or `FULL`.
- The API **MAY** add fields to a view over time, **MUST NOT** remove fields from a view (breaking).
- If field-mask-based reads are used, the mask **MUST** be a `google.protobuf.FieldMask` and **MUST** be optional (out-of-band: HTTP query/header, gRPC metadata, or system parameter). Omission **MUST** return all fields or the method's documented default view.
- Wildcard `*` and non-terminal repeated paths (e.g. `authors.*.given_name`) are not recognized by standard protobuf runtimes; non-terminal repeated fields in read masks are discouraged. Intermediaries may normalize or omit mask paths; treat an empty mask as "all fields"/default view.
- An explicit `read_mask` field on the request is **DEPRECATED** for Google APIs; the system parameter **MUST** be used instead. Legacy usage: field **MUST** be `FieldMask`, **SHOULD** be named `read_mask`, **SHOULD** be optional, and omission **MUST** return all fields.
- Changing the default mask is a breaking change. A full-resource view is preferred for declarative clients.

### AIP-158 — Pagination

Canonical: https://google.aip.dev/158

- RPCs returning collections **MUST** provide pagination from the outset; adding it later is a behavioral breaking change, and the pagination fields **MUST** actually be implemented with a finite default.

```proto
message ListBooksRequest {
  string parent = 1;              // REQUIRED, child_type Book
  int32 page_size = 2;            // optional, documented default
  string page_token = 3;          // optional
}
message ListBooksResponse {
  repeated Book books = 1;        // results field: first, number 1
  string next_page_token = 2;     // empty iff no more pages
}
```

- `page_size` **SHOULD** be `int32`, **MUST NOT** be required. Unset/0 **MUST NOT** error; use a documented default. Above the API maximum **SHOULD** be coerced down; negative **MUST** return `INVALID_ARGUMENT`. The API **MAY** return fewer results than requested, including zero, mid-collection.
- `page_token` **SHOULD** be `string`, **MUST NOT** be required. A changed `page_size` on a subsequent request **MUST** be honored. Other arguments **MUST** match the original call; differing arguments **SHOULD** return `INVALID_ARGUMENT`.
- Responses **MUST NOT** be streaming. Results **SHOULD** be the first field, field number 1, and repeated. At end of collection `next_page_token` **MUST** be empty — the only end-of-collection signal; if not at end (or undetermined), it **MUST** be provided.
- `int32 total_size` **MAY** be provided, **MAY** be an estimate (document this).
- `int32 skip` **MAY** be provided; it counts resources, not pages. An unfulfillable skip **MUST** return `200 OK` with an empty result set; if known to exceed the collection, the response **MUST NOT** include `next_page_token`.
- Tokens **MUST** be opaque, URL-safe, not user-parseable; base64 of a transparent token is insufficient. An internal proto serialized and base64-encoded **MAY** be used when no DB state or sensitive data is involved.
- Tokens **MUST** only indicate where to resume; they **MUST NOT** confer authorization. Authorization **MUST** be checked on every request. Tokens **MAY** expire after a reasonable undocumented time (~3 days).

### AIP-160 — Filtering

Canonical: https://google.aip.dev/160

- APIs **MAY** offer filtering on `List`/`Search`; if so they **SHOULD** use one `string filter` field with this common syntax. Bare literals match anywhere by default; limiting to certain fields is allowed but **MUST** be documented.
- Whitespace between literals acts as a fuzzy `AND`. **SHOULD** provide `AND`/`OR`; `OR` binds tighter than `AND` (`a AND b OR c` = `a AND (b OR c)`). Explicit parentheses **SHOULD** be encouraged but **MUST NOT** be required.
- If negation is supported, both `NOT` and `-` **MUST** be supported (`NOT a`, `-a`).
- Comparisons `=`, `!=`, `<`, `>`, `<=`, `>=` **SHOULD** apply to strings, numbers, timestamps, durations; **SHOULD NOT** to booleans/enums. Field names **MUST** be on the left-hand side. Enums use case-sensitive string values, booleans `true`/`false`, timestamps RFC-3339, durations `20s`; string equality **SHOULD** support `*` wildcards.
- `.` traversal **SHOULD** be supported using resource field names (snake_case); undefined fields **SHOULD** yield `INVALID_ARGUMENT`. If any intermediate field is unset, the entry does not match (even for `!=`). `.` **MUST NOT** traverse repeated fields except with `:`.
- `:` ("has") **MUST** be supported: `r:42` / `r.foo:42` for repeated fields, `m:foo` / `m.foo:*` / `m.foo:42` for maps and messages, `r:*` / `p:*` / `m:*` for presence. Specific indices (`e[0].foo`) are invalid.
- Functions `call(arg...)` **MAY** be defined and **MUST** be documented. Additional limits **MUST** be documented and **MUST NOT** violate this AIP.
- Invalid filters **SHOULD** return `INVALID_ARGUMENT`: fields **MUST** exist, values **MUST** match field types, enum values **MUST** be valid, timestamps/durations **MUST** follow standards.

### AIP-161 — Field masks

Canonical: https://google.aip.dev/161

- Masks **MUST** use `google.protobuf.FieldMask` and **MUST** be relative to the resource. Explicit request-field read masks are deprecated (see AIP-157).

```proto
message UpdateBookRequest {
  Book book = 1 [(google.api.field_behavior) = REQUIRED];
  // Paths relative to book: `title`, `author.given_name` — not `book.title`.
  google.protobuf.FieldMask update_mask = 2;
}
```

- Read/write behavior **MUST** be self-consistent: update with a mask then read with the same mask returns the same data (except output-only fields), and read-then-update-with-same-mask is a no-op. Any mask valid for one **MUST** be valid for the other.
- Specific fields **MUST** be selectable with `.`; a whole message or a subfield (`author` or `author.given_name`) **MUST** be valid.
- Repeated fields **MUST** be selectable as a whole (`authors`) and **MUST** be terminal. Indexed elements (`authors.0`) **MUST NOT** be allowed and **MUST** return `INVALID_ARGUMENT`.
- Output-only fields **MUST** be ignored whether included directly or indirectly via a parent message.
- On reads, masks **MAY** ignore nonexistent paths. On writes, such entries **SHOULD** return `INVALID_ARGUMENT`, though the service **MAY** permit deletions.
- Map-key traversal (``reviews.`John Smith` ``) and collection wildcards (`authors.*.given_name`) are **non-standard** extensions requiring custom parsing/processing; standard protobuf runtimes do not support them.

## Lifecycle patterns

### AIP-152 — Jobs

Canonical: https://google.aip.dev/152

- An API **MAY** define a `Job` resource for tasks with distinct setup, configuration, and execution (e.g. recurring, or separately permissioned) where a transient long-running operation is inappropriate.
- Resource name **MUST** end in `Job`; prefix **SHOULD** be a valid RPC name (verb + noun). The service **SHOULD** define all five standard methods as the primary configuration surface.
- A `Run` custom method **SHOULD** execute immediately: RPC name **MUST** begin `Run`, remainder **SHOULD** be the singular resource; request **MUST** match the RPC name with `Request` suffix.

```proto
rpc RunWriteBookJob(RunWriteBookJobRequest) returns (google.longrunning.Operation) {
  option (google.api.http) = {
    post: "/v1/{name=publishers/*/writeBookJobs/*}:run"
    body: "*"
  };
}
message RunWriteBookJobRequest { string name = 1; } // REQUIRED, resource_reference
```

- The method **SHOULD** return an LRO whose response **MUST** include the run result (name with `Response` suffix); metadata message is arbitrary. HTTP **MUST** be `POST`, `body` **SHOULD** be `"*"`, path **SHOULD** carry a single `name`, and **MUST** end `:run`.
- Errors preventing execution from starting **MUST** be error responses. Errors during execution **MAY** go in metadata, but **MUST** still be `google.rpc.Status`.
- Execution resources as a child collection **MAY** be stored; if so, `Get`/`List`/`Delete` **SHOULD** be defined and the `Run` LRO **SHOULD** reference the child.

### AIP-153 — Import and export

Canonical: https://google.aip.dev/153

- APIs **MAY** support import/export of many resources or of data within one resource.
- Multi-resource methods: **MUST** return an LRO unless completion is guaranteed to take only a few seconds; HTTP `POST` with `body: "*"`; `parent` **SHOULD** appear in the URI; suffix **SHOULD** be `:import`/`:export`.
  - If multiple parents are needed, keep `parent` and use `-` (AIP-159). On import with a specific parent, the API **MUST** reject resources targeting a different parent.
- Single-resource methods: same LRO and HTTP rules, but the URI field names the resource (not `name`), and the suffix includes verb and noun, e.g. `:importPages`/`:exportPages`.
- Source/destination configuration **MUST** be grouped into `oneof source` (import) or `oneof destination` (export), even with one option; data-specific configuration **MUST** be top-level in the request.

```proto
message ImportBooksRequest {
  string parent = 1;                 // REQUIRED, child_type Book
  oneof source {
    AuthorSource author_source = 2;
    TranslatorSource translator_source = 3;
  }
  string isbn_prefix = 4;            // data-specific config
}
```

- Inline content **MAY** be used with `InlineSource`/`InlineDestination` **SHOULD** containing a repeated resource field; if a separate representation is needed, the same format **MUST** be used for import and export.
- Partial failures are generally discouraged, but import/export **SHOULD** report them in LRO metadata as `google.rpc.Status` objects.

### AIP-162 — Resource revisions

Canonical: https://google.aip.dev/162

- APIs **MAY** keep revision history; revisions **SHOULD** be a nested collection (top-level allowed if revisions outlive the parent). The subcollection **MUST** be named `revisions`: `{resource_name}/revisions/{revision_id}`. Avoid multiple levels of revisions.
- The message **MUST** be annotated as a resource, named `{ResourceType}Revision`, and contain an OUTPUT_ONLY `snapshot` field of the parent resource type, an OUTPUT_ONLY `create_time`, and **MAY** have `alternate_ids`.

```proto
message BookRevision {
  string name = 1;
  Book snapshot = 2 [(google.api.field_behavior) = OUTPUT_ONLY];
  google.protobuf.Timestamp create_time = 3 [(google.api.field_behavior) = OUTPUT_ONLY];
  repeated string alternate_ids = 4 [(google.api.field_behavior) = OUTPUT_ONLY];
}
```

- Revision creation strategy is API-specific (on any change, on important state change, on request) and **MUST** be documented. `snapshot` **MUST** reflect the parent at revision creation time.
- Server aliases **MAY** exist (e.g. `latest`); `latest` **MUST** mean the most recently created revision, which **MAY** differ from current resource state.
- User aliases **MAY** use an `:alias` custom method with required, resource-referenced `name` and required `alias_id`; re-aliasing an existing ID **MUST** succeed by updating the target.
- A `:rollback` custom method **SHOULD** handle rollback: `POST`, **SHOULD** return the revision, request **MUST** have a required, typed `name` of the target revision.
- Standard methods **MUST** follow their AIPs; List **MUST** default to reverse chronological order (`order_by` overrides); deleting by alias **MUST** remove the alias, not the resource.

### AIP-163 — Change validation

Canonical: https://google.aip.dev/163

- APIs **MAY** validate without executing, returning the same response (status code, headers, body) as a live request. Use `bool validate_only` in the request.
- The API **MUST** perform the same permission checks and validation; a validation request **MUST** fail if the live request would fail. Fields that cannot be known at validation time (e.g. generated IDs) **SHOULD** be omitted.
- Declarative-friendly resources **MUST** include `validate_only` on every method that mutates the resource.

### AIP-164 — Soft delete

Canonical: https://google.aip.dev/164

- APIs **MAY** support undelete. `Delete` **MUST** only mark the resource deleted, **SHOULD** return the updated resource instead of `Empty`.
- Resources **SHOULD** have `delete_time` and `purge_time`, and a `DELETED` state if a `state` field exists. Document the purge strategy/timing.
- An `Undelete` method **SHOULD** exist: `POST`, `body: "*"`, response **MUST** be the resource (fully populated **SHOULD**); if LRO, response **MUST** be an Operation resolving to the resource with both `response_type` and `metadata_type` set.

```proto
rpc UndeleteBook(UndeleteBookRequest) returns (Book) {
  option (google.api.http) = {
    post: "/v1/{name=publishers/*/books/*}:undelete"
    body: "*"
  };
}
message UndeleteBookRequest { string name = 1; } // only field; REQUIRED
```

- Soft-deleted resources **SHOULD NOT** appear in `List` unless `show_deleted` is true; `Get` **SHOULD** still return them. Declarative clients have a poorer experience with soft delete.
- `Expunge` **MAY** force permanent deletion: `:expunge`, `POST`, `body: "*"`, `Empty` or LRO, request with only required `name`. An explicit expunge permission distinct from delete **MUST** be required.
- Errors: authorization **MUST** be checked before existence — `PERMISSION_DENIED` if unauthorized (regardless of existence), `NOT_FOUND` if authorized but absent/expunged. Soft-deleting an already-deleted resource **MUST** succeed if `allow_missing` is true and **SHOULD** return `NOT_FOUND` otherwise. `Undelete` on a non-deleted resource **MUST** return `ALREADY_EXISTS`; `Expunge` on a missing resource **MUST** return `NOT_FOUND`, and on a resource not ready/soft-deleted **MUST** return `FAILED_PRECONDITION`.

### AIP-165 — Criteria-based delete

Canonical: https://google.aip.dev/165

- Most APIs **SHOULD** use `Delete`/`Batch Delete` only and **SHOULD NOT** delete by criteria. A `Purge` method **MAY** exist for thousands of resources only when Batch Delete is insufficient.
- RPC name **MUST** begin `Purge` (plural resource remainder), request with `Request` suffix, response **MUST** be an LRO resolving to a `Response`-suffixed message. HTTP **MUST** be `POST` with `body: "*"`; URI **SHOULD** be the collection with `parent` (allowing `-` per AIP-159).

```proto
message PurgeBooksRequest {
  string parent = 1;              // REQUIRED; "publishers/-" for all
  string filter = 2;             // REQUIRED; AIP-160 semantics; "*" MAY work
  bool force = 3;                // false => dry run
}
message PurgeBooksResponse {
  int32 purge_count = 1;
  repeated string purge_sample = 2; // only when force == false
}
```

- `filter` **MUST** be a singular string following AIP-160 (wildcard `"*"` **MAY** be supported), and **SHOULD** be required. `force` **MUST** exist even if counts/samples are omitted: if false, the API **MUST** return a count and sample without deleting.
- `purge_count` **SHOULD** be included, **MAY** be an estimate (documented). `purge_sample` **SHOULD** be present only when `force` is false (~100 names is a good documented maximum, random or deterministic and documented), with resource references.

## Cross-cutting concerns

### AIP-211 — Authorization checks

Canonical: https://google.aip.dev/211

- Services **MUST** check authorization before validating any request. An operation **MAY** require multiple permissions/preconditions.
- Failed authorization **MUST** return `PERMISSION_DENIED` with a message like `Permission '{p}' denied on resource '{r}' (or it might not exist).` so existence is not leaked.
- If authorization cannot be determined because the resource does not exist, the service **SHOULD** check permission to read children on the parent and return `NOT_FOUND` if that check passes.
- When different operations have different permissions, check only the permission for the operation called; **SHOULD NOT** probe related permissions to reveal existence.

### AIP-217 — Unreachable resources

Canonical: https://google.aip.dev/217

- Methods that can partially fail due to unreachable resources **MUST** include a `repeated string unreachable` field, **SHOULD** named `unreachable`, annotated `UNORDERED_LIST`.

```proto
message ListBooksResponse {
  repeated Book books = 1;
  string next_page_token = 2;
  repeated string unreachable = 3 [(google.api.field_behavior) = UNORDERED_LIST];
}
```

- Entries **MUST** be service-relative resource names (e.g. `shelves/scifi1/books/starwars4`), never full names, URIs, IDs, or parent-relative names; they may name blocking parents (e.g. a location). No other error details **MUST** be returned.
- The service **MUST** allow a more specific request that yields details and **MUST** allow repeating the original call with more restrictive parameters. Names **MAY** be heterogeneous; document possible types and any documented maximum count (independent of `page_size`).
- `unreachable` **MUST NOT** have meaningful ordering. If nothing can be returned at all, the whole request **MUST** fail with an error.
- Per page, unreachable names **MUST** be included at their most appropriate scope regardless of `order_by`; recovered resources **MUST** appear on a later page if paging parameters allow.
- Existing services **MAY** retain incompatible pagination behavior if documented on the field.
- Brownfield adoption: retain the default behavior, add `bool return_partial_success` to the request and `unreachable` to the response **simultaneously**. With `true`, the guidance above applies. Unsupported scope **SHOULD** return `INVALID_ARGUMENT`; supported granularity **MUST** be documented on the field.

### AIP-159 — Reading across collections

Canonical: https://google.aip.dev/159

- APIs **MAY** allow `-` as a wildcard collection ID in `List`/`Get`: `GET /v1/publishers/-/books?filter=...`.
- HTTP patterns **MUST** use `*` (never hard-code `-`), and support **MUST** be documented. Responses **MUST** use canonical resource names with real parent IDs, not `-`.
- Cross-parent `List` **MAY** be supported regardless of child ID uniqueness; `Get` **MUST NOT** support it if child IDs might collide. `order_by` **SHOULD NOT** be supported across parents; if supported, it **MUST** be documented as best effort.
- If cross-collection listing can partially fail (e.g. unreachable locations), the method **MUST** follow AIP-217.
- Unique lookup across parents **MAY** be supported with `-` only when the resource ID **MUST** be unique across parent collections.

Sources: google.aip.dev AIP-152, AIP-153, AIP-157, AIP-158, AIP-159, AIP-160, AIP-161, AIP-162, AIP-163, AIP-164, AIP-165, AIP-211, AIP-217 — content licensed CC BY 4.0; code samples Apache 2.0. Canonical pages are authoritative.
