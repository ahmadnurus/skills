# Versioning, Compatibility, and Polish: Google AIP Reference Digest

Use this when designing or reviewing a gRPC/proto API that must stay backward compatible, map cleanly to HTTP, and read like a Google API.

## Contents

- [Design review and precedent](#design-review-and-precedent)
  - [AIP-100 — API Design Review FAQ](#aip-100--api-design-review-faq)
  - [AIP-200 — Precedent](#aip-200--precedent)
- [Compatibility and versioning](#compatibility-and-versioning)
  - [AIP-180 — Backwards compatibility](#aip-180--backwards-compatibility)
  - [AIP-181 — Stability levels](#aip-181--stability-levels)
  - [AIP-184 — API version identifiers](#aip-184--api-version-identifiers)
  - [AIP-185 — API Versioning](#aip-185--api-versioning)
- [HTTP transcoding](#http-transcoding)
  - [AIP-127 — HTTP and gRPC Transcoding](#aip-127--http-and-grpc-transcoding)
- [Naming and file layout](#naming-and-file-layout)
  - [AIP-190 — Naming conventions](#aip-190--naming-conventions)
  - [AIP-191 — File and directory structure](#aip-191--file-and-directory-structure)
- [Documentation and errors](#documentation-and-errors)
  - [AIP-192 — Documentation](#aip-192--documentation)
  - [AIP-193 — Errors](#aip-193--errors)
  - [AIP-194 — Automatic retry configuration](#aip-194--automatic-retry-configuration)

## Design review and precedent

### AIP-100 — API Design Review FAQ

Canonical: https://google.aip.dev/100

- Design review exists to keep APIs **simple**, **intuitive**, and **consistent** across the corpus. It is expected when the public is intended to read docs and write code against the service; network exposure is irrelevant.
- Approval is **required** for beta and GA surfaces (and for GA changes that differ from beta). It is **recommended** for alpha and for APIs permanently limited to a small contracted customer set. It is **not required** for Googler-only/internal APIs or APIs called only by a released executable.
- A time-sensitive alpha **may** launch without approval but **must** be limited to known users; this does not enshrine decisions, and beta review is still required. Bypassing review or ignoring feedback **should** be an explicit director/VP-level tradeoff.
- Reviewer approach: act as a naïve user, focus on the API surface and user-facing docs, ask the questions users would ask, and check consistency with existing APIs and established patterns (naming, pagination, LROs, import/export).
- To speed review: start early, run the API linter first (explain any disablement), make every message/RPC/field usefully commented, and put explanations requested by reviewers **into the proto comments**. Incremental changes take days; new large surfaces take a week or more.
- If the API violates a guideline, add an internal proto comment prefixed with `aip.dev/not-precedent` (see AIP-200). Precedent "should" be binding: only beta/GA APIs count as precedent-setting.
- Escalation: reviewer → other reviewer → AIP-1 escalation; for specific design questions consult the style guide, AIP index, public APIs, then api-design@google.com.

```proto
// (-- aip.dev/not-precedent: Rationale for the deviation goes here. --)
```

### AIP-200 — Precedent

Canonical: https://google.aip.dev/200

- If an API violates AIP standards for any reason, there **must** be an internal comment linking to `aip.dev/not-precedent`, explaining what violates the standard and why, so others do not copy the violation or cite it as approved precedent.
- APIs are precedent-setting only if they are beta or GA. New APIs **must not** inherit violations merely because an existing API has them.

```proto
message Book {
  // (-- aip.dev/not-precedent: This field was present before there was a
  //     standard field. Ordinarily, it should be spelled `create_time`. --)
  google.protobuf.Timestamp creation_time = 1;
}
```

- Allowed reasons for deviations:
  - **Local consistency:** keep an API's own established pattern (e.g. `creation_time` everywhere) rather than jarring users; still mark it not-precedent.
  - **Pre-existing functionality:** stable APIs may predate a rule or contain an overlooked mistake; document it.
  - **Adherence to an external spec:** follow the external spec (e.g. OAuth) when it conflicts with AIPs.
  - **Adherence to existing systems:** fit an existing system or partner API where appropriate.
  - **Expediency:** review councils **may** grant exceptions for hard deadlines/business needs.
  - **Technical concerns:** very specific implementation needs may justify a deviation when conformance adds little user value.

## Compatibility and versioning

### AIP-180 — Backwards compatibility

Canonical: https://google.aip.dev/180

- Existing client code **must not** break on minor/patch updates: old clients **must** work against newer servers of the same major version.
- Three compatibility axes: **source** (recompiles/runs with newer client libs), **wire** (serialization/deserialization still matches), and **semantic** (reasonable developer expectations still hold). Guidance assumes protobuf and JSON.
- New interfaces, methods, messages, fields, enums, and enum values **may** be added within a major version, provided old clients are treated identically.
  - New required fields **must not** be added to existing requests/resources; any client-populated field **must** default to pre-field behavior; server-populated fields **must** remain populated.
  - Adding pagination is risky: a smaller new `page_size` default makes old clients think they received everything.
  - Enum values **may** be freely added to request-only enums; response/resource enums expected to grow **should** say so, and additions still need caution. Generated-code name conflicts (e.g. `foo` then `foo_value`) are a risk.
- **Breaking (must not in the same major version):** removing or renaming components (rename = remove + add); moving components between files (source-breaking for C++/Python imports even if wire-compatible); moving fields into/out of oneofs; changing field/message types even when wire-compatible.
- Raising an input string's maximum size **should** be treated as incompatible (users store names in fixed columns/URLs); filler padding **may** be used but **must** be documented.
- A resource **must not** change its name, and the set of valid names **should not** change; this constraint applies across major versions too, so v1 and v2 resources must be mutually addressable.
- Visible behavior **must not** change in ways likely to break reasonable code. An existing field's format/construction algorithm **must not** change even if output-only (IPv4 → IPv6 requires a new version). Static resource defaults **must not** change; default serialization **must not** change (omitted field must not suddenly appear).
- Treat this list as indicative, not exhaustive; narrowly-scoped APIs with controlled clients may define their own rules.

### AIP-181 — Stability levels

Canonical: https://google.aip.dev/181

- **Alpha:** curated, manageable user set; breaking changes **must** be allowed and expected, with no stability expectation.
- **Beta:** feature-complete, should be public rather than allowlisted. Changes **should** be minimal but **may** be breaking after a reasonable deprecation period defined when the component is marked beta. Beta **should** be time-boxed (rule of thumb: 90 days) and promoted to stable if no issues are found.
- **Stable:** fully supported for the major version; **no breaking changes**. When breaking changes are needed, create the next major version and start a deprecation clock. A turndown process with advance warning **must** be defined at stable designation.
- Rare isolated in-place breaking changes **may** be made only with continued support for the normal turndown period; at Google this requires governance approval. Emergency changes (security/regulatory) **may** break any level with no promised deprecation.
- Interface-based axes: **call-time compatibility** is producer-managed (live version changes must not affect unchanged clients); **upgrade compatibility** is consumer-managed (moving between versions).
- **Experimental:** no call-time/upgrade guarantee, no guaranteed lifetime, exempt from compatibility policies; direct communication with consumers is encouraged.
- **Preview:** strict time-box communicated at inception; strives for call-time compatibility but offers no upgrade compatibility; **must not** be used for production workloads. Expiration is phased (onboarding closure, then turndown/rejection) with upfront timing and communication.
- **GA:** long-term support, call-time compatibility guarantee, SLA/SLO backing, subject to deprecation policy; deprecated/redesigned features may change across consecutive GA versions after proper notice.

### AIP-184 — API version identifiers

Canonical: https://google.aip.dev/184

- Format **must** be `[VARIANT-]YYYY-MM-DD[-DECORATOR]`, e.g. `2025-01-01`, `v2-2025-01-05`, `2025-02-01-preview`, `2025-02-02-experimental`, `2025-03-01-gke-autopilot`.
  - `VARIANT` is optional lower camel case (`v1`, `v1alpha`, `v2`) disambiguating variants; `YYYY-MM-DD` is mandatory ISO 8601 date; `DECORATOR` is optional lower kebab case (e.g. `gke-autopilot`).
  - Dates **must** increase monotonically and **must not** repeat within a variant; decorators **should** signal stability or special-purpose versions (`preview`, `experimental` are common).
- GA **must** use `YYYY-MM-DD` with no decorator; private GA **may** use a private decorator. `-preview` **must** be used only for pre-GA validation; `-experimental` for highly volatile, time-bound versions. Common decorators **should** be preferred, with local consistency where precedent conflicts.
- Identifiers **should** follow AIP-210 uniqueness constraints: ASCII, only letters/digits/hyphens/underscores, max 64 characters, normalized and **must** be stored normalized. Externally they are opaque: clients **must not** infer meaning beyond equality; special data-plane APIs **may** use another format.
- Requests **must** carry the identifier in `X-Goog-Api-Version` **or** `$apiVersion`, not both. Under this scheme, an absent identifier **must** fail with `400 Bad Request`.

```
GET /projects/p/aggregated/instances?$apiVersion=2025-01-01
X-Goog-Api-Version: 2025-01-01
```

- Identifiers are immutable after release; changes target one version without affecting others. Documentation **must** use identifiers to state API version, stability, and available elements.

### AIP-185 — API Versioning

Canonical: https://google.aip.dev/185

- Every interface **must** have a major version in the final proto package component and the first REST URI path component (`v1`). Minor/patch numbers **must not** be exposed (`v1`, never `v1.1`).
- A new major version **must not** depend on the previous one; API surfaces **must not** depend on other APIs except per AIP-213/AIP-215. Different versions of the same API **must** coexist in one client during a transition, with a well-communicated deprecation period before shutdown.
- Alpha/beta stability **must** be appended via one of: **channel-based** (recommended), **interface-based**, **release-based**, or **visibility-based** versioning.
- Channel-based: at most one channel per level (`v1alpha`, `v1beta`, `v1`); alpha/beta **must** append the level, stable **must not**. Functionality is superset-ordered alpha ⊇ beta ⊇ stable. Deprecated elements **must not** graduate channels and **must not** arrive pre-deprecated; beta removals are allowed after sufficient deprecation (recommended 180 days), alpha removals may be immediate.
- Interface-based (IBV): version scope can be one interface or a whole service; producers annotate element version ranges, requests carry an identifier, resources are co-versioned but stored version-agnostically. Stable versions are `YYYY-MM-DD`, preview `YYYY-MM-DD-preview`; previews **must not** be used for stable releases. Missing identifiers may default, honor an override, or be rejected per configuration.
- Release-based (legacy): `v1alpha1`, `v1beta1`, with incrementing release numbers for breaking changes; each release may get compatible in-place updates; shutdown after graduation (beta transition recommended 180 days).
- Visibility-based: labels such as `PREVIEW`/`INTERNAL` act as allow-listed views (implicit `PUBLIC`, comma-separated labels are logical OR, one label per request via `X-Goog-Visibilities`); features progress INTERNAL → PREVIEW → labels removed at GA.

## HTTP transcoding

### AIP-127 — HTTP and gRPC Transcoding

Canonical: https://google.aip.dev/127

- Every RPC **must** have an HTTP definition via `google.api.http`, except bidirectional streaming (not natively HTTP/1.1 supportable); a non-streaming alternative **should** be offered.
- First key is the verb: `get`, `post`, `patch`, or `delete`. `put` and `custom` **should not** be used. Standard methods **must** use their prescribed verb; custom methods **should** use theirs.
- URI variables use `{foo=bar/*}` and populate request fields; resource-name variables **must** capture the full name, not just the ID. `*` matches all URI-safe characters except `/`; `**` **may** be the final segment when `/` must be matched. Nested variable names are allowed (and required for Update).
- `body` names one top-level request field; `body: "*"` means the whole request is the JSON body. `body` **must not** appear on GET/DELETE, be nested (`.`), duplicate a URI parameter, or name a repeated field; `json_name` **should not** change JSON names except for compatibility. Unbound fields become camelCase query parameters.
- Standard mappings (from AIP-131–135):

| Method | Verb + path | Body |
| --- | --- | --- |
| Get | `GET /v1/{name=publishers/*/books/*}` | none |
| List | `GET /v1/{parent=publishers/*}/books` | none |
| Create | `POST /v1/{parent=publishers/*}/books` | `body: "book"` |
| Update | `PATCH /v1/{book.name=publishers/*/books/*}` | `body: "book"` |
| Delete | `DELETE /v1/{name=publishers/*/books/*}` | none |

- Custom methods (AIP-136) **should** be used only when standard methods cannot express the intent. Use `GET` for read-only state retrieval and `POST` for side effects (or large read payloads). URI **must** end in `:verb` matching the RPC verb in `camelCase`; `body: "*"` **should** be used. Method names are `VerbNoun`, **must not** use prepositions or `Async` (`LongRunning` **may** be used), and **should not** reuse standard verbs.

```proto
rpc ArchiveBook(ArchiveBookRequest) returns (ArchiveBookResponse) {
  option (google.api.http) = {
    post: "/v1/{name=publishers/*/books/*}:archive"
    body: "*"
  };
}
```

- Multiple URIs **may** be added with `additional_bindings`; bindings **must not** nest, and their `body` clause **must** match the top-level annotation.

## Naming and file layout

### AIP-190 — Naming conventions

Canonical: https://google.aip.dev/190

- Names of interfaces, resources, collections, methods, and messages **should** be straightforward, intuitive, consistent, and in correct American English (`license`, `color`); accepted abbreviations **may** be used (`API`).
- Unless specified otherwise, definitions **must** use `UpperCamelCase` (Google Java Style). Use familiar terms (`delete`, not `erase`), the same term for the same concept, and distinct names for distinct concepts.
- Avoid ambiguous, overly general names (`Instance`, `Info`, `Service`) and name overloading; language keywords **may** be used but will get extra review scrutiny.
- Interface names: intuitive nouns (`Library`, `BlobStore`) that **should not** collide with runtime concepts (`File`); use an `Api`/`Service` suffix in rare conflicts.
- Method names **should** be `VerbNoun` in `UpperCamelCase` with the resource as noun; standard methods follow AIP-131–135/231/233–235, everything else is a custom method (AIP-136).
- Message names **should** be short, omit redundant adjectives, and **should not** contain prepositions (`With`, `For`); prefer optional fields instead. Request/response names follow the method-specific AIPs.

### AIP-191 — File and directory structure

Canonical: https://google.aip.dev/191

- APIs **must** use `proto3`; each API **must** live in a single package ending in a version component (`google.cloud.translation.v3`), and directories **must** mirror the package (`google/cloud/translation/v3`).
- File names **must** be `snake_case`; an obvious entry file named after the API **should** exist (one per service **may** be used for small service counts). Version **must not** appear in filenames (`v3.proto` is prohibited). Service definitions and their RPC request/response messages **should** be in the same file.
- File layout **should** be: license notice, `syntax`, `package`, alphabetical `import`s, file options, services (methods grouped by resource, standard before custom), resource messages (parent before child), RPC request/response messages in method order (request before response), other messages, enums; separate sections with blank lines.
- Packaging: `java_package` **must** be set, `java_multiple_files` **must** be `true`, `java_outer_classname` **must** be set (`LibraryProto` **should** be used). Other language package directives **must** be in every file or none, with identical values; compound package segments **must** set C#/Ruby/PHP options; `go_package` **should** derive from the package with `v1` → `apiv1` and a product-name terminal segment suffixed `pb` (team-owned decision). Packaging options **should** be alphabetical; adding/changing them can be breaking.

## Documentation and errors

### AIP-192 — Documentation

Canonical: https://google.aip.dev/192

- Public comments **must** precede every component (service, method, message, field, enum, enum value). Services **should** explain what they are and what users can do. Comments **should** be clear to non-native English speakers: no jargon, slang, obscure metaphors, or pop culture.
- Comments **should** be grammatical American English; the first sentence **should** omit the subject and use third-person present tense: `// Creates a book under the given publisher.`
- Descriptions **should** be brief but complete: explain what it is, usage, success/failure, idempotency, units, side effects, expected format, accepted range (inclusive/exclusive), string length/characters, presence, and defaults.
- Formatting **must** be CommonMark: no headings or tables, no raw HTML, no ASCII art; use `code font` for field/method names and literals; link diagrams externally.
- Cross-references use fully qualified, scope-relative, or implied Markdown links (`[Book][google.example.v1.Book]`, `[Sci-Fi genre][Genre.GENRE_SCI_FI]`, `[Book][]`); containing field names **must not** be used as targets. External links **must** be absolute URLs and **should not** assume a host. Trademark names **should** follow owner branding.
- Deprecated components **must** set `option deprecated = true`, and the comment's first line **must** begin `Deprecated: ` with an alternative (or a reason if none exists).
- Internal content (non-public links, TODO/FIXME, implementation notes) **must** be wrapped in `(-- ... --)`. Use leading comments only; **must not** split description between leading and trailing comments.

### AIP-193 — Errors

Canonical: https://google.aip.dev/193

- Services **must** return `google.rpc.Status` with canonical `google.rpc.Code` values. Messages **should** be brief, actionable, technically understandable, and free of implementation assumptions; extra detail belongs in `details` (and possibly a help link).
- `Status.code` is the numeric enum value (e.g. `5` = `NOT_FOUND`). `Status.details` holds `Any` payloads; each detail type **must** appear at most once. Every error response **must** include `ErrorInfo`.
- `ErrorInfo.reason` is UPPER_SNAKE_CASE (regex `[A-Z][A-Z0-9_]+[A-Z0-9]`, ≤63 chars); `domain` is globally unique (usually `service.googleapis.com`); the `(reason, domain)` pair must be stable and unique per logical error. `metadata` keys ≤64 chars, `[a-z][a-zA-Z0-9-_]+`; all dynamic text in a message **must** be in metadata, existing keys **must** persist (new keys **may** be added).
- `LocalizedMessage` **should** be localized where possible; `locale` and `message` **must** both be set (BCP 47, e.g. `en-US`). `Help` **must** be used when messages lack actionable next steps; description is plain text and URL absolute; public docs must be reachable unauthenticated.
- `Status.message` may change only if `ErrorInfo` was always present; otherwise it **must** stay stable and improvements **should** go in `LocalizedMessage`. APIs **should not** support partial errors; bulk cases **should** use LRO metadata with `google.rpc.Status` payloads.
- Permission rules: check permission **before** existence. No permission to resource/parent → `PERMISSION_DENIED` (HTTP 403) regardless of existence; permission OK but missing → `NOT_FOUND` (HTTP 404). Invalid client input (e.g. negative `page_size`, missing required fields) → `INVALID_ARGUMENT` (HTTP 400); duplicate ID → `ALREADY_EXISTS` unless the duplicate is hidden, then `PERMISSION_DENIED`.
- Other canonical codes used across AIPs: `OK`, `CANCELLED`, `UNKNOWN`, `DEADLINE_EXCEEDED`, `FAILED_PRECONDITION`, `ABORTED` (etag mismatch), `OUT_OF_RANGE`, `RESOURCE_EXHAUSTED`, `UNIMPLEMENTED`, `INTERNAL`, `UNAVAILABLE`, `DATA_LOSS`, `UNAUTHENTICATED`.
- HTTP/JSON errors use an `error` wrapper with `code` (HTTP status), `message`, `status` (enum name), and `details`; e.g. `code: 404`, `status: "NOT_FOUND"`.

### AIP-194 — Automatic retry configuration

Canonical: https://google.aip.dev/194

- Clients **should** auto-retry only unary, non-transactional requests whose repetition causes no unintended state changes; transactional requests **should** restart the whole transaction with application logic. Client/bidirectional streaming is out of scope.
- Retryable: `UNAVAILABLE` (transient network hiccup).
- Never auto-retry: `OK`, `CANCELLED`, `DEADLINE_EXCEEDED`, `INVALID_ARGUMENT`, `DATA_LOSS` (surface immediately).
- Generally not retryable: `RESOURCE_EXHAUSTED` (quota/cost; maybe short non-quota waits), `INTERNAL` and `UNKNOWN` (file a bug, surface immediately), `ABORTED` (retry the enclosing transaction, not the single request).
- Also not auto-retried until conditions change: `NOT_FOUND`, `ALREADY_EXISTS`, `PERMISSION_DENIED`, `UNAUTHORIZED`, `UNAUTHENTICATED`, `FAILED_PRECONDITION`, `OUT_OF_RANGE`, `UNIMPLEMENTED`.

Sources: google.aip.dev AIP-100, 127, 131–136, 180, 181, 184, 185, 190, 191, 192, 193, 194, 200 — content licensed CC BY 4.0; code samples Apache 2.0. Canonical pages are authoritative.
