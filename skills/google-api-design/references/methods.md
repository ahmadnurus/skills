# Google AIP Method Design Reference
Use this when designing gRPC/proto methods with HTTP transcoding and you need canonical AIP rules for method choice, standard CRUD, custom verbs, long-running operations, and batch operations.

## Contents
- Choosing method category: AIP-130
- Standard methods: AIP-131 (Get), AIP-132 (List), AIP-133 (Create), AIP-134 (Update), AIP-135 (Delete)
- Custom methods: AIP-136
- Long-running operations: AIP-151
- Batch methods: AIP-231 (Get), AIP-233 (Create), AIP-234 (Update), AIP-235 (Delete)

## AIP-130 — Choosing a method category
Canonical: https://google.aip.dev/130
Categories: standard collection (`List`, `Create`), standard resource (`Get`, `Update`, `Delete`), batch resource, aggregated list (AIP-159), custom collection/resource fetch, custom mutations (backup, restore, rename, state transitions), stateless custom, streaming.
- When designing a method, authors **should** choose in this order: (1) standard methods on collections/resources, (2) standard batch or aggregate methods, (3) custom methods on collections/resources or stateless, (4) streaming methods.
- Rationale: resource-oriented methods work across declarative clients, CLIs, UIs, and SDKs; resource- or collection-mounted custom methods still let clients infer scope; stateless methods need handwritten integration; streaming is least uniform.

## AIP-131 — Standard methods: Get
Canonical: https://google.aip.dev/131
APIs **must** provide `Get` to return data from a single resource.
```proto
rpc GetBook(GetBookRequest) returns (Book) {
  option (google.api.http) = {
    get: "/v1/{name=publishers/*/books/*}"
  };
  option (google.api.method_signature) = "name";
}
```
- Naming: RPC **must** begin `Get` and remainder **should** be singular resource message name; request **must** match RPC name with `Request` suffix; response **must** be the resource itself (no `GetBookResponse`) and **should** be fully populated unless partial response is justified (AIP-157).
- HTTP: verb **must** be `GET`; URI **should** hold one variable for the resource name, called `name`, as the only path variable; all other parameters **should** be query parameters; no `body` key (**must not**). Exactly one `google.api.method_signature` = `"name"` (**should**).
- Request: `string name = 1 [(google.api.field_behavior) = REQUIRED, (google.api.resource_reference) = {type: "library.googleapis.com/Book"}]` — field **must** exist, **should** be named `name`, **should** be annotated required, **must** identify the referenced resource type; comment **should** document the pattern.
- No other required fields (**must not**); no other optional fields except via another AIP (**should not**). The request `name` is populated from the URI variable; errors follow AIP-193 (`PERMISSION_DENIED` vs `NOT_FOUND`).

## AIP-132 — Standard methods: List
Canonical: https://google.aip.dev/132
APIs **must** provide `List` for resources unless singleton; it returns a finite collection.
```proto
rpc ListBooks(ListBooksRequest) returns (ListBooksResponse) {
  option (google.api.http) = {
    get: "/v1/{parent=publishers/*}/books"
  };
  option (google.api.method_signature) = "parent";
}
```
- Naming: RPC **must** begin `List`, remainder **should** be plural; request/response **must** have `Request`/`Response` suffixes. HTTP verb **must** be `GET`; collection maps to path (**should**), `parent` **should** be the only path variable, collection id (`books`) **must** be literal, `body` **must** be omitted.
- Signature: non-top-level resources **should** have exactly one `"parent"`; top-level resources **should** have none or exactly one `""`.
- Request fields: `string parent = 1` (**must** unless top-level, **should** required, **must** set `resource_reference.child_type`); `int32 page_size = 2` and `string page_token = 3` (**must** on all list requests); `string filter`, `string order_by` (**may**). No other required fields (**must not**); no other optional fields (**should not**).
- `page_size` comments **should** document max/default (or a changeable sensible default); values above max **should** be coerced; negative/invalid values **must** be `INVALID_ARGUMENT`. Adding filter/order later is fine; removing is breaking. `List` **should** return the same results to any permitted caller.
```proto
message ListBooksResponse {
  // The books from the specified publisher.
  repeated Book books = 1;
  // A token, which can be sent as `page_token` to retrieve the next page.
  // If this field is omitted, there are no subsequent pages.
  string next_page_token = 2;
}
```
- Response **must** have one repeated resource field, **should not** have other repeated fields (except another AIP), **should** be fully populated unless partial response applies, and **must** have `next_page_token` set iff more pages exist. `int32`/`int64 total_size` **may** appear, **may** be an estimate (documented), and **should** reflect post-filter size.
- Ordering, if supported: comma-separated fields, ascending default, `" desc"` suffix, insignificant extra spaces, `.` for subfields, natural type comparator; different ordering **must** be documented in `order_by`. Soft-deleting APIs **should not** list deleted resources by default and **should** add `bool show_deleted`.

## AIP-133 — Standard methods: Create
Canonical: https://google.aip.dev/133
APIs **should** generally provide `Create` in an existing collection.
```proto
rpc CreateBook(CreateBookRequest) returns (Book) {
  option (google.api.http) = {
    post: "/v1/{parent=publishers/*}/books"
    body: "book"
  };
  option (google.api.method_signature) = "parent,book";
}
```
- Naming: RPC **must** begin `Create` + singular name; request **must** be `...Request`; response **must** be the resource (no `CreateBookResponse`), **should** be fully populated and **must** include provided fields unless input-only or partial response. Management plane **must** be strongly consistent on completion.
- HTTP: verb **must** be `POST`; `parent` **should** be sole path variable with literal collection id; `body` **must** map to resource field; all else **should** be query parameters. Signature **should** be `"parent,{resource},{resource}_id"` or `"parent,{resource}"` without an ID.
- Request: `string parent` (**must** unless top-level, **should** required, **must** reference child type); `{resource}_id` (**must** on management plane, **should** on data plane); resource field (**must** exist and map to body); no other required fields (**must not**).
- User IDs: **must** be allowed on management plane, **should** on data plane; field lives on request not resource, and resource `name` **must** be ignored; field **may** be `OPTIONAL` with generated ID; duplicates **must** return `ALREADY_EXISTS` (or `PERMISSION_DENIED` if hidden). ID is a query parameter in REST.
- Slow creates **should** be LROs: response **must** be `google.longrunning.Operation` resolving to resource; `response_type` **must** be the resource and both LRO types **must** be set. Declarative-friendly resources **should** use LROs; an already-done operation **may** be returned.
## AIP-134 — Standard methods: Update
Canonical: https://google.aip.dev/134
APIs **should** generally provide `Update` for changes without side effects.
```proto
rpc UpdateBook(UpdateBookRequest) returns (Book) {
  option (google.api.http) = {
    patch: "/v1/{book.name=publishers/*/books/*}"
    body: "book"
  };
  option (google.api.method_signature) = "book,update_mask";
}
```
- Naming: RPC **must** begin `Update` + singular resource name; request **must** be `...Request`; response **must** be resource, **should** be full, and **must** include fields sent and in mask unless input-only/partial. Management plane **must** be strongly consistent.
- HTTP: `PATCH` **should** be used for partial update; `PUT` **may** be used only for full replacement but is strongly discouraged. Resource `name` **should** be the sole path variable (`book.name`, snake_case separators); `body` **must** map to resource field; others **should** be query params; signature **should** be `"{resource},update_mask"`.
- Request: resource field **must** exist, **must** map to PATCH body, **should** be required, **must** identify type, and resource **must** have `name`; `google.protobuf.FieldMask update_mask` **must** exist if partial update is supported, **must** be named `update_mask`, **must** be optional, and refers to resource fields.
- Omitted mask **must** imply all populated (non-empty) fields; explicit empty mask (`paths: []`) **should** be a no-op returning the resource. `*` **must** be supported for full replacement as an API-level convention (standard protobuf mask helpers do not recognize it; service must implement it, and new mutable fields make it risky).
- No other required fields (**must not**); no other optional fields (**should not**). Side effects **should not** occur; state fields **must not** be writable via `Update`.
- `bool allow_missing` **may** exist with client-assigned names: missing resource is created with all fields applied regardless of mask (invalid data → `INVALID_ARGUMENT`); existing identical resource is returned; existing differing resource updates masked fields; update permission still required, otherwise `NOT_FOUND`.
- `string etag` **should** be on the resource for concurrency: if sent, success **must** require match, otherwise `ABORTED`; `update_mask` does not affect it. Expensive fields **may** be omitted on response and that **should** be documented. Slow updates **should** use LRO with `response_type` = resource and both types set.

## AIP-135 — Standard methods: Delete
Canonical: https://google.aip.dev/135
APIs **should** generally provide `Delete`; success **should** require an existing deleted resource, otherwise `NOT_FOUND`.
```proto
rpc DeleteBook(DeleteBookRequest) returns (google.protobuf.Empty) {
  option (google.api.http) = {
    delete: "/v1/{name=publishers/*/books/*}"
  };
  option (google.api.method_signature) = "name";
}
```
- Naming: RPC **must** begin `Delete` + singular name; request **must** be `...Request`; response **should** be `google.protobuf.Empty` (resource for soft delete, `google.longrunning.Operation` if LRO). Management plane **must** be strongly consistent.
- HTTP: verb **must** be `DELETE`; `name` **should** be sole URI variable; other params **should** be query params; no `body` (**must not**); signature **should** be `"name"` (`etag`/`force` **may** be included).
- Request: `string name = 1 [(google.api.field_behavior) = REQUIRED, (google.api.resource_reference) = {type: "library.googleapis.com/Book"}]` — **must** exist, **should** required, **must** identify type, comment **should** document pattern; no other required fields (**must not**), no other optional fields (**should not**).
- Children present **must** cause `FAILED_PRECONDITION` (except singleton children). `bool force` **should** opt in to cascading delete; without it and with children, **must** fail with `FAILED_PRECONDITION`.
- `string etag` **may** be accepted; mismatch **must** be `ABORTED`; declarative-friendly resources **must** provide it. `bool allow_missing` **may** make missing deletes a no-op (etag ignored); declarative-friendly resources **should** expose it. Permission **must** be checked before existence (`PERMISSION_DENIED`).
- Soft delete/undelete is AIP-164: excluded from `List` by default, `bool show_deleted` includes them, and response **should** be the resource. Slow deletes **should** be LROs with `response_type` = `google.protobuf.Empty` (or resource for soft delete) and both types set.

## AIP-136 — Custom methods
Canonical: https://google.aip.dev/136
Use custom methods **should** only for functionality not easily expressed by standard methods; do not contort standard methods.
```proto
// Archives the given book.
rpc ArchiveBook(ArchiveBookRequest) returns (ArchiveBookResponse) {
  option (google.api.http) = {
    post: "/v1/{name=publishers/*/books/*}:archive"
    body: "*"
  };
}
```
- Name **should** be verb + noun; **must not** contain prepositions; verb **should not** be a standard verb; name **must not** contain `Async` (suffix `LongRunning` **may** distinguish an LRO variant).
- HTTP verb **must** be `GET` or `POST`: `GET` **must** retrieve data/state; `POST` **may** be used for retrieval if payload would exceed URL limits; `POST` **must** be used for side effects/mutations, including billing. URI **must** end with `:` + verb matching the RPC name, `camelCase` for word separation; `body` **should** be `"*"`.
- Request/response messages **should** be named after the RPC with `Request`/`Response` suffixes; resource-based methods **may** return the resource itself.
- Resource-based custom methods **must** be used if the API can be modeled that way: resource parameter **must** be `name` and the only URI path variable. Collection-based methods **may** use `parent` as the only path variable (**must** if the collection has a parent); collection key **must** be literal.
```proto
// Sorts the books from this publisher.
rpc SortBooks(SortBooksRequest) returns (SortBooksResponse) {
  option (google.api.http) = {
    post: "/v1/{parent=publishers/*}/books:sort"
    body: "*"
  };
}
```
- Stateless methods **should** name a scope field after the scope resource (`snake_case` **must** for separators) and **should** place verb and noun after `:` (`:translateText` over `text:translate`).
- Declarative-friendly resources usually **should not** use custom methods, except imperative operations such as `Move`/`Rename`.

## AIP-151 — Long-running operations
Canonical: https://google.aip.dev/151
Methods taking significant time **should** return `google.longrunning.Operation` (rule of thumb: 10s).
```proto
// Create a book.
rpc CreateBook(CreateBookRequest) returns (google.longrunning.Operation) {
  option (google.api.http) = {
    post: "/v1/{parent=publishers/*}/books"
    body: "book"
  };
  option (google.longrunning.operation_info) = {
    response_type: "Book"
    metadata_type: "OperationMetadata"
  };
}
```
- Response type **must** be `Operation` (never streaming, never copied into an API). The method **must** annotate both response and metadata types via `google.longrunning.operation_info`; types **must** be in the file or an import, fully qualified across packages. Response **should not** be `Empty` except `Delete` unless never needed; metadata **should not** be `Empty` unless never needed — metadata carries progress/partial failures per `GetOperation`.
- APIs returning `Operation` **must** implement the standard `Operations` service; custom LRO interfaces **must not** be defined. `Create`/`Update`/`Delete` **may** return LROs with `response_type` = standard response; in-flight resources **should** appear in `List`/`Get` marked unusable via state enum.
- Parallel work **may** be queued; if disallowed, **must** return `ABORTED` with explanation. Declarative-friendly APIs **may** let new updates preempt old ones, marking those `ABORTED`. Operation expiry **may** occur after completion (rule of thumb: 30 days).
- Pre-start failure **must** be a normal error; execution failure **must** be `google.rpc.Status` in `Operation.error`; non-terminal issues **may** be in metadata and **must** be AIP-193-compliant statuses.
- Validate-only **must** return either a done `Operation` (`done=true`, valid possibly empty `response` in `Any`, `name` **may** be empty), an immediate error, or an incomplete `Operation` with `name` **must** set and eventual `done=true` success/failure. Changing either LRO type is breaking.

## AIP-231 — Batch methods: Get
Canonical: https://google.aip.dev/231
APIs **may** support batch get for a consistent-time read of specific resources.
```proto
rpc BatchGetBooks(BatchGetBooksRequest) returns (BatchGetBooksResponse) {
  option (google.api.http) = {
    get: "/v1/{parent=publishers/*}/books:batchGet"
  };
}
```
- RPC **must** begin `BatchGet` + plural name; request/response **must** have `Request`/`Response` suffixes. HTTP verb **must** be `GET`, URI **must** end `:batchGet`, path **should** match CRUD collection (`-` **may** wildcard across parents), no body (**must not**).
- Operation **must** be atomic: fail all or succeed all, no partial success (use `List` for partial); if one of several locations is down, **must** fail. Pagination **should not** be supported.
- Request: `string parent` (**should** unless top-level, **should** required for one parent, **must** reference child type; mismatch with any name **must** fail); `repeated string names = 2 [(google.api.field_behavior) = REQUIRED, (google.api.resource_reference) = {type: "library.googleapis.com/Book"}]` (**must** exist, **should** be named `names`, required, typed, max documented in comment); empty `names` **should** be `INVALID_ARGUMENT`. Other Get fields **may** be hoisted; no other required fields (**must not**).
- Response: `repeated Book books = 1` (**must**), ordered identically to request `names`. Alternative `repeated GetBookRequest requests` **may** be used when fields differ per resource (generally discouraged); hoisted values at batch and child level **must** match; still no pagination.

## AIP-233 — Batch methods: Create
Canonical: https://google.aip.dev/233
APIs **may** support batch create synchronously or as an LRO.
```proto
rpc BatchCreateBooks(BatchCreateBooksRequest) returns (BatchCreateBooksResponse) {
  option (google.api.http) = {
    post: "/v1/{parent=publishers/*}/books:batchCreate"
    body: "*"
  };
}
```
```proto
rpc BatchCreateBooks(BatchCreateBooksRequest) returns (google.longrunning.Operation) {
  option (google.api.http) = {
    post: "/v1/{parent=publishers/*}/books:batchCreate"
    body: "*"
  };
  option (google.longrunning.operation_info) = {
    response_type: "BatchCreateBooksResponse"
    metadata_type: "BatchCreateBooksOperationMetadata"
  };
}
```
- RPC **must** begin `BatchCreate` + plural name; request **must** be `...Request`; LRO **must** specify both types. HTTP verb **must** be `POST`, URI **must** end `:batchCreate`, path **should** match CRUD collection (`-` **may** wildcard), body **should** be `"*"`.
- Synchronous batch create **must** be atomic; asynchronous **may** be atomic or partial. Simple passthrough transactions **should** be atomic; complex resources **should** use partial success.
- Request: `string parent` (**should** unless top-level; mismatch **must** fail; child parents may be omitted); `repeated CreateBookRequest requests = 2 [(google.api.field_behavior) = REQUIRED]` (**must**, **should** required, max documented). Other Create fields **may** be hoisted and **must** agree across levels; unique fields (caller IDs) **cannot** be hoisted; no other required fields (**must not**).
- Response: `repeated Book books = 1` (**must**). LRO metadata **must** be `{RPC}OperationMetadata` or `Batch*OperationMetadata` if shared. For partial success, metadata **must** include `map<int32, google.rpc.Status> failed_requests` keyed by `requests` index, mirroring singular `Create` errors; transient errors **must not** appear; if all fail, `Operation.error` **must** be `ABORTED` pointing to `failed_requests`.
- Adopting partial success **must** keep atomic default; LRO APIs **must** add `bool return_partial_success` plus `failed_requests`; synchronous APIs **must not** adopt it (new version returning `Operation` instead).

## AIP-234 — Batch methods: Update
Canonical: https://google.aip.dev/234
APIs **may** support batch update synchronously or as an LRO.
```proto
rpc BatchUpdateBooks(BatchUpdateBooksRequest) returns (BatchUpdateBooksResponse) {
  option (google.api.http) = {
    post: "/v1/{parent=publishers/*}/books:batchUpdate"
    body: "*"
  };
}
```
```proto
rpc BatchUpdateBooks(BatchUpdateBooksRequest) returns (google.longrunning.Operation) {
  option (google.api.http) = {
    post: "/v1/{parent=publishers/*}/books:batchUpdate"
    body: "*"
  };
  option (google.longrunning.operation_info) = {
    response_type: "BatchUpdateBooksResponse"
    metadata_type: "BatchUpdateBooksOperationMetadata"
  };
}
```
- RPC **must** begin `BatchUpdate` + plural name; request **must** have `Request` suffix; LRO **must** specify both types. HTTP verb **must** be `POST`, URI **must** end `:batchUpdate`, path **should** match CRUD collection (`-` **may** wildcard), body **should** be `"*"`.
- Synchronous batch update **must** be atomic; asynchronous **may** be partial, with the same atomicity/user-experience tradeoff as AIP-233.
- Request: `string parent` (**should** unless top-level; mismatch **must** fail; child parents may be omitted); `repeated UpdateBookRequest requests = 2 [(google.api.field_behavior) = REQUIRED]` (**must**, **should** required, max documented). Fields **may** be hoisted (notably `update_mask`) and **must** agree across levels; no other required fields (**must not**).
- Response: `repeated Book books = 1` (**must**). LRO metadata naming, `map<int32, google.rpc.Status> failed_requests` semantics (index keys, singular `Update` errors, no transient errors, `ABORTED` when all fail), and partial-success adoption **must** follow AIP-233.

## AIP-235 — Batch methods: Delete
Canonical: https://google.aip.dev/235
APIs **may** support batch delete synchronously or as an LRO.
```proto
rpc BatchDeleteBooks(BatchDeleteBooksRequest) returns (google.protobuf.Empty) {
  option (google.api.http) = {
    post: "/v1/{parent=publishers/*}/books:batchDelete"
    body: "*"
  };
}
```
- RPC **must** begin `BatchDelete` + plural name; request **must** have `Request` suffix; response **should** be `google.protobuf.Empty` (or a response of updated resources for soft delete); LRO **must** specify both types. HTTP verb **must** be `POST` (not `DELETE`), URI **must** end `:batchDelete`, path **should** match CRUD collection (`-` **may** wildcard), body **should** be `"*"`.
- Synchronous batch delete **must** be atomic; asynchronous **may** be partial.
- Request: `string parent` (**should** unless top-level; mismatch **must** fail); `repeated string names = 2 [(google.api.field_behavior) = REQUIRED, (google.api.resource_reference) = {type: "library.googleapis.com/Book"}]` (**must**, **should** required, max documented). Other Delete fields **may** be hoisted; unique fields (e.g. `etag`) **cannot** be hoisted; no other required fields (**must not**). Filter-based matching **must not** be supported (alternative `repeated DeleteBookRequest requests` exists but is discouraged; if filtering is unavoidable, AIP-165).
- Soft-delete response: `repeated Book books = 1` (**must**). LRO metadata naming, `map<int32, google.rpc.Status> failed_requests` semantics (index keys, singular `Delete` errors, no transient errors, `ABORTED` when all fail), and partial-success adoption **must** follow AIP-233.

Sources: google.aip.dev AIP-130, AIP-131, AIP-132, AIP-133, AIP-134, AIP-135, AIP-136, AIP-151, AIP-231, AIP-233, AIP-234, AIP-235 — content licensed CC BY 4.0; code samples Apache 2.0. Canonical pages are authoritative.
