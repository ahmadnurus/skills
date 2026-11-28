# Fields and types — Google AIP digest

Use this when designing or reviewing protobuf/gRPC field names, types, and annotations for an AIP-aligned API.

**MUST / SHOULD / MAY** mirror the normative language of the source AIPs. This is a condensed working reference; canonical pages are authoritative.

## Contents

- Field naming: [AIP-140](#aip-140--field-names), [AIP-202](#aip-202--fields), [AIP-203](#aip-203--field-behavior-documentation)
- Common types and units: [AIP-141](#aip-141--quantities), [AIP-142](#aip-142--time-and-duration), [AIP-143](#aip-143--standardized-codes), [AIP-144](#aip-144--repeated-fields), [AIP-145](#aip-145--ranges)
- Special field categories: [AIP-146](#aip-146--generic-fields), [AIP-147](#aip-147--sensitive-fields), [AIP-148](#aip-148--standard-fields), [AIP-149](#aip-149--unset-field-values), [AIP-216](#aip-216--states)
- Enum baseline: [AIP-126](https://google.aip.dev/126) (zero values; summarized under AIP-216)

_Field naming (AIP-140, 202, 203)_

## AIP-140 — Field names

Canonical: https://google.aip.dev/140

- Proto field definitions **must** use `lower_snake_case`; no word may begin with a number, and fields **must not** have leading, trailing, or adjacent underscores. Names **should** be correct American English: clear, precise, and free of unnecessary words or always-true adjectives (`proxy_settings`, not `shared_proxy_settings`).
- APIs **should** use the same name for the same concept and different names for different concepts, across APIs as well as within one API.
- Repeated fields **must** be plural (`books`, `authors`); non-repeated fields **should** be singular (`book`, `author`). Resource names **should** be singular: `repeated Book books`, not `Books books`.
- Prepositions **should not** appear (`error_reason` not `reason_for_error`, `author` not `written_by`); exception: "per" in units (AIP-141). Well-known abbreviations **should** be used: `config`, `id`, `info`, `spec`, `stats`, and unit abbreviations (`distance_km`, `width_px`).
- Adjective+noun names **should** put the adjective first (`collected_items`). Names **must not** be verbs or express intent/action; they **must** be nouns describing current/desired value (`disabled` not `disable`).
- Booleans **should** omit `is` (`disabled`, `required`); reserved-word collisions are the exception (`is_new` not `new`).
- Services **should** use `bytes` for binary wire data (JSON base64-encodes it); do not make users manually base64-encode into `string`. Services **may** use `string` when data is intentionally base64-encoded at rest and double encoding is undesirable.
- Arbitrary URIs **should** be named `uri` (optionally prefixed); URL-only fields **should** be named `url`. Existing `uri` URL fields may remain for compatibility.
- Reserved language keywords (`new`, `class`, `function`, `import`, ...) **should** be avoided, and a field **should not** match its enclosing message name (ignoring case).
- A human-readable UI name **should** be `display_name` with no uniqueness requirement; an official/formal name **may** be `title`, also without uniqueness.

```proto
message Book {
  string name = 1 [(google.api.field_behavior) = IDENTIFIER];
  // A URL pointing to an image of the book.
  string image_url = 2;
  // A URI identifying the book; this could be an ISBN or a URL.
  string uri = 3;
}
```

## AIP-202 — Fields

Canonical: https://google.aip.dev/202

- Decorate fields with `google.api.field_info` only where this or another AIP explicitly calls for it.
- Primitive fields can declare a `FieldInfo.Format` via `(google.api.field_info).format`: `UUID4`, `IPV4`, `IPV6`, `IPV4_OR_IPV6`. Each **must** be used only on a `string` field (see AIP-148 for `uid`/`ip_address`).
- Services **may** normalize values (lowercase UUIDs/IPv6, stripped IPv4 leading zeros); equivalence comparison **must not** be primitive text comparison — use an RFC-compliant implementation.
- Adding a format to an existing unspecified field is **not** backward compatible unless it always conformed; changing an existing format is **not** backward compatible.
- New `FieldInfo.Format` values **must** be governed by an IETF-approved RFC or a Google-approved AIP.

## AIP-203 — Field behavior documentation

Canonical: https://google.aip.dev/203

- APIs **must** apply `google.api.field_behavior` to every field of any message or sub-message used in a request; unannotated fields are interpreted as `OPTIONAL`, but the annotation **must not** be omitted. Exceptions: an AIP-154 resource `etag` **should not** carry a behavior annotation; `oneof` fields **may** omit it, but **should** document behavior in comments.
- Include every accurate value; `FIELD_BEHAVIOR_UNSPECIFIED` **must not** be used. At minimum use one of `REQUIRED`, `OPTIONAL`, `OUTPUT_ONLY`. The annotation is descriptive only — it adds no validation. Nested message behavior is independent of the parent field's behavior (`REQUIRED` subfield under an `OPTIONAL` parent).

Vocabulary:

- `IDENTIFIER`: marks the resource's identifying field; **must** be on `name` and **must not** be on any other field or resource reference. It implies `OUTPUT_ONLY` on create and `IMMUTABLE` for resource-mutating methods.
- `IMMUTABLE`: cannot change after creation. On update, **should** ignore a matching value and error with `INVALID_ARGUMENT` on change; conditionally immutable fields **must not** use it.
- `INPUT_ONLY`: present in requests, absent from output; **should** only appear on resource messages or their sub-messages, not `Request` messages; rare.
- `OPTIONAL`: not required; independent of proto3 `optional` presence (AIP-149).
- `OUTPUT_ONLY`: returned but ignored on input; the server **must** clear any supplied value, **must not** error, and **must** ignore it in update masks. Use on resource fields, not `Response` messages; empty values are allowed.
- `REQUIRED`: must be present and "truthy" (non-zero/non-empty; repeated/map with an entry; message with a truthy field). Missing request value **must** error (usually `INVALID_ARGUMENT`); a required boolean must be `true`. Do not use for always-returned, conditional, or never-user-supplied fields.
- `UNORDERED_LIST`: a repeated resource field whose order the service does not guarantee, including server-side sorting; may be returned stably or unstably.
- `NON_EMPTY_DEFAULT`: from `google.api.FieldBehavior`, the service returns a non-empty default when the field is unset — an empty value supplied by the user yields a non-empty value they cannot predict.
- Adding `REQUIRED`, `OUTPUT_ONLY`, `INPUT_ONLY`, or `IMMUTABLE` to an existing field, or removing `IDENTIFIER`/`OUTPUT_ONLY`, is backward incompatible; adding `OPTIONAL` or `IDENTIFIER` on `name`, or relaxing `REQUIRED`, is compatible.

```proto
// The audio data to be recognized.
RecognitionAudio audio = 2 [(google.api.field_behavior) = REQUIRED];
```

_Common types and units (AIP-141–145)_

## AIP-141 — Quantities

Canonical: https://google.aip.dev/141

- A quantity with a clear unit **must** include the unit as a suffix; accepted abbreviations **should** be used and **must not** be pluralized (`distance_km`, not `distance_kilometers`). Counts of items **should** end in `_count`, not start with `num_` (`node_count`). Fields **must not** use unsigned integer types.
- Compound units **may** use underscores for clarity; unabbreviated units **must** be separated, abbreviated units **should not** be unless ambiguous. Compound units **should** be plural with singular components except the final one (plural unless abbreviated): `energy_kwh`, `energy_kw_fortnights`. Metric prefixes **must not** be separated from the base unit.
- Inverse units **should** follow non-inverse units with "per", inverse compound singular: `speed_miles_per_hour`, `event_count_per_hour`, `price_per_kwh`. Derived names with special symbols (e.g. `hertz`) are exempt.
- Messages **may** model quantities (grouping values, or varying units, e.g. `google.protobuf.Duration`, `google.type.Money`); as a field, the message name **should** be the field suffix where intuitive.

```proto
message Cluster {
  int32 node_count = 1;   // The number of nodes in the cluster.
  int32 distance_km = 2;  // Unit suffix; not "distance_kilometers".
}
```

## AIP-142 — Time and duration

Canonical: https://google.aip.dev/142

- Absolute points in time **should** use `google.protobuf.Timestamp` (nanosecond precision) with names ending `_time` (`_times` for repeated). Activity times **should** use `{imperative}_time` (`publish_time`), not past tense (`published_time`, `created_time`, `last_updated_time`).
- Spans between points **should** use `google.protobuf.Duration` (e.g. `flight_duration`). Timestamp and Duration share a wire shape but carry different semantics and tooling behavior.
- Relative stream segments **should** use `Duration` with an `_offset` suffix; the field comment **must** state what the offset is relative to.
- Calendar/wall-clock values **should** use `google.type.Date` (`_date`), `google.type.TimeOfDay` (`_time`), or timezone-aware `google.type.DateTime` (`_time`); `Date`/`TimeOfDay` are timezone-naïve.
- Legacy formats **may** be used for compatibility: integer fields include meaning (`time`, `duration`, `delay`, `latency`) plus final unit (`seconds`, `millis`, `micros`, `nanos`), e.g. `send_time_millis`; string fields include meaning but no unit. Document format and rationale.

```proto
message FlightRecord {
  google.protobuf.Timestamp takeoff_time = 1;
  google.protobuf.Duration flight_duration = 2;
}
```

## AIP-143 — Standardized codes

Canonical: https://google.aip.dev/143

- Where a standardized code exists and is common, fields **should** use it for input and output; the correct type (usually `string`) **must** be used. Enums **should not** be used even for small subsets; the standard **must** be identified, preferably by link. Names **should** end in `_code` or `_type` unless a clearer suffix exists. Validation **should** be case-insensitive; output **should** use canonical case (`en-GB`).
- Content/media types **must** use IANA media types and the field **should** be `mime_type`.
- Country/region **must** use Unicode CLDR region codes and the field **must** be `region_code` (not `country_code`). Currency **must** use ISO-4217 codes and the field **must** be `currency_code`; amounts use `google.type.Money`. Spoken languages **must** use IETF BCP-47 codes and the field **must** be `language_code`.
- Time zones **should** use IANA TZ codes and the field **must** be `time_zone`; a UTC offset **may** be used instead, **must** be ISO-8601, and **must** be named `utc_offset`.

```proto
// The IETF BCP-47 language code of the original book.
string language_code = 99;
```

## AIP-144 — Repeated fields

Canonical: https://google.aip.dev/144

- Repeated field names **must** be plural; if singular and plural are identical ("moose", "info"), use the dictionary word.
- An upper bound **should** be enforced (~100 elements is a good rule of thumb); large data **should** move to a sub-resource. Repeated fields **must not** inline the body of another resource — store resource names instead.
- Repeated fields **should** use scalars when no extra data will ever be needed; proactively use messages if extra data is likely, to avoid parallel repeated fields.
- Standard `Update` may be used (whole-list only; field masks cannot target entries); ETags can guard races. Declarative-friendly resources **must** use standard `Update`, not `Add`/`Remove`.
- For atomic modifications, custom `Add`/`Remove` methods **should** be used: RPC name begins `Add`/`Remove` (**must**) plus singular field name (**should**); request name follows RPC (**must**); response **should** be the resource (else `*Response`); `POST` (**must**); URI ends `:add*`/`:remove*` (**must**, snake-case singular); `body: "*"` (**should**).
- Requests **must** include the resource field (named after the resource, required, resource-reference annotated) and singular value field (required), with no other required fields. Duplicate add **must** return `ALREADY_EXISTS`; missing remove **must** return `NOT_FOUND`.

```proto
rpc AddAuthor(AddAuthorRequest) returns (Book) {
  option (google.api.http) = {
    post: "/v1/{book=publishers/*/books/*}:addAuthor"
    body: "*"
  };
}
```

## AIP-145 — Ranges

Canonical: https://google.aip.dev/145

- A range **should** normally be two same-typed fields prefixed `start_` and `end_`, using half-closed `[start_xxx, end_xxx)` (inclusive start, exclusive end) unless colloquial usage strongly favors otherwise.
- Timestamp ranges conforming to `google.type.Interval` **should** use that type; plain start/end timestamps **may** be used where nesting is undesirable.
- Where inclusive ends have strong precedent (calendar dates, days of week), use `first_`/`last_` prefixes (**should**) and **must** document whether each range is inclusive or exclusive.

_Special field categories (AIP-146–149, 216; enum baseline AIP-126)_

## AIP-146 — Generic fields

Canonical: https://google.aip.dev/146

- Generic fields **may** be used where needed, but services **should** choose the least generic approach that satisfies the use case.
- `oneof` **may** express a type union or semantic difference among same-typed fields; it preserves the most type safety and **should** be preferred when feasible. Adding a case is non-breaking; moving fields into/out of a `oneof` is breaking (Go stubs).
- Maps **may** be used for many same-typed values with unknown/user-chosen keys.
- `google.protobuf.Struct` **may** hold arbitrary nested JSON; if the service needs to reason about the schema, it **should** use JSON Schema (itself storable in a `Struct`).
- `google.protobuf.Any` **should not** be used unless other options are infeasible (consumers need the proto, registration, and manual deserialization).

## AIP-147 — Sensitive fields

Canonical: https://google.aip.dev/147

- If the sensitive value is required for the resource to exist, accept it as `INPUT_ONLY` with no output field (**should**).
- If optional, expose an `OUTPUT_ONLY` boolean with `_set` suffix (**should**) to report presence.
- If identification without full readback is needed, an `obfuscated_`-prefixed field of the same type **may** replace the `_set` boolean; obfuscation details are out of scope.

```proto
message Integration {
  string uri = 2;
  string shared_secret = 3 [(google.api.field_behavior) = INPUT_ONLY];
  bool shared_secret_set = 4 [(google.api.field_behavior) = OUTPUT_ONLY];
}
```

## AIP-148 — Standard fields

Canonical: https://google.aip.dev/148

Standard fields **should** describe their corresponding concept and **should not** be used for anything else.

| Field | Exact type / behavior | Key rule |
| --- | --- | --- |
| `name` | `string` | **Must** exist on every resource; **should** be first field; carries `IDENTIFIER` (AIP-203). |
| `parent` | `string` | Parent resource name; **should** appear in most `List`/`Create` requests. |
| `display_name` | `string`, mutable, user-settable | **Must** mean human-readable UI name; no uniqueness; **should** be ≤ 63 chars. |
| `title` | `string` | Official/formal entity name; e.g. company name. |
| `given_name` | `string` | **Must** mean given name; **must not** use `first_name`. |
| `family_name` | `string` | **Must** mean family name; **must not** use `last_name`. |
| `create_time` | `google.protobuf.Timestamp`, output only | **Must** be when the resource was created (start or completion). |
| `update_time` | `google.protobuf.Timestamp`, output only | **Must** be most recent user-driven update (internal changes **may** refresh). |
| `delete_time` | `google.protobuf.Timestamp`, output only | **Must** be soft-delete time; **must** be empty if not soft deleted. |
| `expire_time` | `google.protobuf.Timestamp` | **Should** be when the resource/attribute stops being useful; may be inexact, but no early expiry. |
| `purge_time` | `google.protobuf.Timestamp` | **Should** be when a soft-deleted resource is purged; may be inexact, but no early purge. |
| `annotations` | `map<string, string>` | **May** store small arbitrary client data; **must** obey Kubernetes limits; **should** use dot-namespaced keys. |
| `ip_address` | `string` | **Must** use this name or `_ip_address` suffix; format **must** be `IPV4`, `IPV6`, or `IPV4_OR_IPV6` (AIP-202). |
| `uid` | `string`, output only | System-assigned **must**-UUID4 id with `UUID4` format (AIP-202). |
| `etag` | `string` | Server checksum (AIP-154): **must** be named `etag`; no behavior annotation on the resource; request copies use `REQUIRED`/`OPTIONAL`; mismatch → `ABORTED`. |

Declarative-friendly resources **should** include `display_name`, `create_time`, `update_time`, `uid`, and **must** include `etag`.

## AIP-149 — Unset field values

Canonical: https://google.aip.dev/149

- Use proto3 `optional` on primitives **if and only if** default (`0`, `false`, empty string) must be distinguished from unset; in practice **should** only be needed for integers/floats. Most APIs **should not** need this distinction; prefer a design that avoids it.
- Field presence (`optional`) is separate from `field_behavior`: an `optional` field **may** also be annotated `REQUIRED`.
- Adding/removing `optional` on an existing field is backward incompatible (generated types change, e.g. `string` → `*string` in Go).

```proto
// The rating for the book, from 0 to 5. 0 is distinct from no rating.
optional int32 rating = 2;
```

## AIP-216 — States

Canonical: https://google.aip.dev/216

- State **should** be an enum named `State` (or ending in `State`), nested in the message when used only there; use `State`, not `Status` (reserved for HTTP/gRPC statuses).
- Usable resources are `ACTIVE`; completed terminal actions use past participles (`SUCCEEDED`, `FAILED`, `DELETED`, `SUSPENDED`); temporary in-progress changes use present participles (`RUNNING`, `CREATING`, `DELETING`) and resolve without user action. Only expose states with a customer use case.
- The state field **should** be `OUTPUT_ONLY`; clients **should not** set it on create or update — use custom transition methods.
- Transition methods: verb + singular resource name (**should**), `Request` suffix (**must**), resource response (**should**; `Operation` for LROs), `POST` (**must**), `:<camelCaseVerb>` URI (**must**), `body: "*"` (**must**), `name` as sole path variable (**should**), `FAILED_PRECONDITION` on invalid transitions (**must**).
- Zero value **should** be `STATE_UNSPECIFIED = 0` (not actually provided or used); values **should not** carry a `STATE_` prefix except that zero value. General enum rules (AIP-126): values **must** be `UPPER_SNAKE_CASE`; first value **should** be `<ENUM>_UNSPECIFIED = 0` (or a useful `UNKNOWN` zero); nest single-message enums; prefix package-level values; use documented `kebab-case` strings for frequently changing sets.
- State enums **should** live inside the resource; top-level enums in one package **must not** share values. Adding states is not a breaking change, but docs **should** warn clients to expect new values.
- For only two mutually exclusive states, prefer a `google.protobuf.Timestamp delete_time` over a state enum. Common resting states: `ACCEPTED`, `ACTIVE`, `CANCELLED`, `DELETED`, `FAILED`, `SUCCEEDED`, `SUSPENDED`, `VERIFIED`; active states: `CREATING`, `DELETING`, `PENDING`, `REPAIRING`, `RUNNING`, `SUSPENDING`.

```proto
enum State {
  STATE_UNSPECIFIED = 0;  // Default; not used.
  DRAFT = 1;
  PUBLISHED = 2;
}
// rpc PublishBook(PublishBookRequest) returns (Book): POST .../:publish, body: "*"
```

Sources: google.aip.dev AIP-140, AIP-141, AIP-142, AIP-143, AIP-144, AIP-145, AIP-146, AIP-147, AIP-148, AIP-149, AIP-202, AIP-203, AIP-216, AIP-126, AIP-154 — content licensed CC BY 4.0; code samples Apache 2.0. Canonical pages are authoritative.
