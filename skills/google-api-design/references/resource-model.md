# Google AIP resource-model reference digest

Use this when designing gRPC/proto APIs with named resources, standard methods, resource hierarchies, references, and declarative-friendly behavior.

All eight AIPs summarized here are **approved**; no draft or reviewing rules are included.

## Contents

- [AIP-111 — Planes](#aip-111--planes)
- [AIP-121 — Resource-oriented design](#aip-121--resource-oriented-design)
- [AIP-122 — Resource names](#aip-122--resource-names)
- [AIP-123 — Resource types](#aip-123--resource-types)
- [AIP-124 — Resource association](#aip-124--resource-association)
- [AIP-128 — Declarative-friendly interfaces](#aip-128--declarative-friendly-interfaces)
- [AIP-129 — Server-modified values and defaults](#aip-129--server-modified-values-and-defaults)
- [AIP-156 — Singleton resources](#aip-156--singleton-resources)

## AIP-111 — Planes

Canonical page: https://google.aip.dev/111

- **Management plane:** a uniform, resource-oriented API that primarily configures and retrieves resources (virtual machines, VPNs, virtual disks, blob store instances, projects/accounts).
- **Data plane:** a heterogeneous API (ideally resource-oriented) that reads/writes user data, often against management-provisioned entities (table rows, queue messages, blobs).
- Data plane APIs **may** be heterogeneous due to throughput, latency, or an existing interface specification (e.g. ANSI SQL). Data-plane resources/methods **may** also be exposed through resource-oriented management APIs; if so, they **must** adhere to AIP-131 through AIP-135.
- Declarative clients operate on the management plane **exclusively**. Data planes are on the critical path of user-facing functionality, so they have higher availability requirements, are more performance-sensitive, and need higher throughput.
- AIPs define only interface planes; networking's control/power planes are out of scope.

## AIP-121 — Resource-oriented design

Canonical page: https://google.aip.dev/121

- Building blocks are individually named **resources** (nouns) plus their relationships and hierarchy. A few standard **methods** (verbs) cover most operations; custom methods exist where standard ones do not fit. Interactions are stateless.
- An API **should** generally be a hierarchy where each node is a simple resource or a collection. A collection holds resources of the **same type**; a resource has fields and may have sub-resources (usually collections).
- Design order: resources, relationships/hierarchy, per-resource schema, then methods, relying as much as possible on standard verbs.
- **Anti-pattern:** mirroring the database schema. A resource-oriented service is not necessarily a database; an API identical to its underlying schema tightly couples the surface to the underlying system.

### Method rules

| Standard method | Request | Response |
| --- | --- | --- |
| Create | Contains the resource | Is the resource |
| Get | None | Is the resource |
| Update | Contains the resource | Is the resource |
| Delete | None | None |
| List | None | Contains the resources |

- If a standard-method request or response — or that of a custom method **in the same service** — **is** or **contains** a resource, that resource's schema **must** be identical across all methods.
- A resource **must** support `Get` so clients can validate state after `Create`, `Update`, or `Delete`; it **must** support `List`, except singletons where more than one instance is impossible.
- APIs **should** prefer standard methods. Custom methods are for functionality that does not cleanly map to them (transactions, import/export, analysis). A custom method does **not** add a new HTTP verb: it uses a traditional verb (usually `POST`) with the custom verb in the URI.

### Consistency and statelessness

- For management-plane operations, completion (success, error, long-running operation, or synchronous return) **must** mean resource existence and all user-settable values have reached a steady state. Output-only values unrelated to state **should** also be steady.
- After the latest successful create, `Get` **must** return the resource; after the latest successful update, it **must** return the final requested values; after the latest successful delete, it **must** return `NOT_FOUND` (or a `DELETED` state for soft delete).
- Why: clients orchestrate sequences (create A, then create B depending on A) and rely on completion as the signal to proceed. Output-only fields may change afterward because they reflect live state.
- APIs **must** use a stateless protocol: each request's behavior is independent of others, and resources are directly addressable without replaying a sequence of requests. The server persists shared data; the client alone maintains application state.

### Cyclic references

- Relationships, including resource references, **must** be representable as a directed acyclic graph. Parent-child relationships **must** be acyclic, and a resource instance has one canonical parent (AIP-124).
- A cycle forces create A, create B referencing A, then update A referencing B; deletion also requires dereferencing order. Output-only fields are exempt because users need not specify them.

## AIP-122 — Resource names

Canonical page: https://google.aip.dev/122

- Resource names **must** be unique within an API and follow URI path syntax without a leading slash, e.g. `publishers/123/books/les-miserables`, `users/vhugo1802`. Components **should** alternate collection identifiers (`publishers`, `books`) and resource IDs (`123`, `les-miserables`).
- `/` **must** separate segments; non-terminal segments **must not** contain `/`; the terminal segment **should not** contain `/`.
- Names **should** use RFC-1123 DNS characters; resource IDs **should not** use uppercase letters. Avoid URL-escaping or non-ASCII characters; if Unicode is unavoidable, store names in Normalization Form C (AIP-210).
- A resource **must** expose `name`. It **may** expose its resource ID (e.g. `book_id`) or a system-generated `uid`, but both **must** be `OUTPUT_ONLY`. It **must not** expose tuples, self-links, or other identification forms. All ID fields **should** be strings.

### Collection identifiers

- Collection identifiers **must** be plural, concise American English, `camelCase`, start lowercase, and match `/[a-z][a-zA-Z0-9]*/`.
- Where no plural exists or singular equals plural (`info`, `moose`), use the non-pluralized form; **must not** coin `infos`. Identifiers **must** be unique within one resource name: `people/xyz/people/abc` is invalid.
- If a parent collection name prefixes a child collection, the child name **may** omit it and **should** use the less redundant form: `users/vhugo1802/userEvents/birthday-dinner-226` becomes `users/vhugo1802/events/birthday-dinner-226`.
- Only `pattern` collection/resource identifiers are shortened; message name, resource type, `singular`, and `plural` stay unchanged, and the shortening **must** be consistent across all patterns and references or not used at all.

### IDs, aliases, full names

- User-specified IDs: allowed formats **must** be documented; **should** follow RFC-1034 lowercase `^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$`. Non-ASCII **should not** be allowed; Unicode follows AIP-210. Non-settable IDs: **should** document basic format and upper bounds (e.g. at most 63 characters).
- APIs **may** provide aliases such as `users/me`, but all returned data **must** use the canonical name.
- For cross-API references where the owner is ambiguous, use a full resource name (schemeless URI with service name, no version): `//library.googleapis.com/publishers/123/books/les-miserables`. **Should not** be used when the owning API is clear. It persists across versions; endpoint correlation is conventional (a service may have several endpoints).

### Fields and annotations

- In a resource, the first field **should** be `name`: type `string`, called `name`, with a `google.api.resource` annotation:

```proto
message Book {
  option (google.api.resource) = {
    type: "library.googleapis.com/Book"
    pattern: "publishers/{publisher}/books/{book}"
  };
  string name = 1 [(google.api.field_behavior) = IDENTIFIER];
}
```

- For a method acting on an existing resource, the first request field **should** be `string name` and **should** carry `resource_reference`:

```proto
message ArchiveBookRequest {
  string name = 1 [
    (google.api.field_behavior) = REQUIRED,
    (google.api.resource_reference) = { type: "library.googleapis.com/Book" }
  ];
}
```

- `name` **must not** be used for anything else; use a specific term such as `display_name`.
- For collection retrieval/creation (`ListBooks`, `CreateBook`), the first request field **should** be `string parent` with a `resource_reference` to the parent type; if multiple parent types are possible, use `child_type` instead:

```proto
message ListBooksRequest {
  string parent = 1 [
    (google.api.field_behavior) = REQUIRED,
    (google.api.resource_reference) = { child_type: "library.googleapis.com/Book" }
  ];
}
```

- `parent` **should not** be used for other purposes.
- Fields representing another resource **should** be a `string` holding its resource name, named like the referenced message in snake_case; a leading adjective **may** be used (`dusty_book`). Avoid `_name` unless ambiguous (`crypto_key_name`); use `_id` only if the name is impossible and the ID alone is strictly necessary. **Should** carry `resource_reference`, e.g. `string shelf = 2 [(google.api.resource_reference) = { type: "library.googleapis.com/Shelf" }];`
- **Anti-pattern:** embedding a resource message as a field of another resource. Exceptions: internal-only APIs with tight lifecycle relationships and inherited access permissions, or AIP-162 revisions. Embedding complicates lifecycle/cleanup, bypasses per-resource permissions, and tightly couples schema, permissions, and rollouts.

## AIP-123 — Resource types

Canonical page: https://google.aip.dev/123

- Each resource **must** define a type `{Service Name}/{Type}` (e.g. `pubsub.googleapis.com/Topic`): match the containing API type's name, start uppercase, contain only alphanumerics, be the singular noun, and use PascalCase. Different APIs **may** reuse the same short type name.
- APIs **should** annotate each type:

```proto
message Topic {
  option (google.api.resource) = {
    type: "pubsub.googleapis.com/Topic"
    pattern: "projects/{project}/topics/{topic}"
    singular: "topic"
    plural: "topics"
  };
}
```

- Patterns **must** match resource names. Variables **must** be `snake_case`, **must not** use `_id`, **must** match `[a-z][_a-z0-9]*[a-z0-9]`, and **must** be unique within a pattern (`projects/{abc}/topics/{abc}` is invalid).
- `singular` **must** be lower camel case of the type; a pattern variable for a resource ID **must** be the singular type (`{topic}`). `plural` **must** be lower camel case plural of `singular`; collection segments **must** match it, except for shortened nested collections.
- Multi-pattern resources **must** append new patterns at the end and **must not** remove or reorder existing ones (client-library backward compatibility). Patterns on one resource **must** be mutually unique after deleting ID segments and leaving `/` separators: `user/{user}` and `user/{user_part_1}~{user_part_2}` **must not** coexist.
- Type/message alignment enables coherent schemas, simpler lookups, and aligned generated code and docs.

## AIP-124 — Resource association

Canonical page: https://google.aip.dev/124

- A resource **must** have at most one canonical parent; `List` requests **must not** require two distinct "parents".
- **Many-to-one with multiple types:** choose at most one canonical parent; associate others through ordinary fields. The name pattern declares the parent:

```proto
message Book {
  option (google.api.resource) = {
    type: "library.googleapis.com/Book" pattern: "publishers/{publisher}/books/{book}" };
  string name = 1 [(google.api.field_behavior) = IDENTIFIER];
  string author = 2 [(google.api.resource_reference) = { type: "library.googleapis.com/Author" }];
}
```

- Such a `List` RPC **must** treat `string parent` as required (AIP-132), **must not** add other required arguments, and **should** include `string filter` for other associations (AIP-160). Reference fields **must** accept the same name format as the referenced resource's `name`.
- **Many-to-many:** an API **may** use them and **should** use `repeated string` resource names (AIP-144), e.g. `repeated string authors = 2 [(google.api.resource_reference) = { type: "library.googleapis.com/Author" }];`
- If a repeated field is too restrictive or association metadata is needed, **may** model it as a sub-resource with two one-to-many associations (e.g. `publishers/{publisher}/books/{book}/authors/{book_author}` plus an `author` reference). **Only recommended** when metadata is required or repeated-field restrictions preclude the simpler form.

## AIP-128 — Declarative-friendly interfaces

Canonical page: https://google.aip.dev/128

- Declarative-friendly resources **must** use only strongly consistent standard methods for lifecycle management so tooling can support them generically. They **should** declare the style:

```proto
message Book {
  option (google.api.resource) = {
    type: "library.googleapis.com/Book" pattern: "publishers/{publisher}/books/{book}"
    style: DECLARATIVE_FRIENDLY };
}
```

- If updates take more than a few seconds to realize, the resource **should** expose `bool reconciling`, which **must** be output only. It **must** be `true` whenever current state differs from intended state and the system is reconciling, regardless of user or system cause. `GET` **must** return current, not intended, state.
- Related stricter guidance: **should not** use custom methods (AIP-136); **must** handle repeated fields via `Update` (AIP-144); **must** include certain standard fields (AIP-148); **must** have `etag` (AIP-154); **should** provide change validation (AIP-163); **should not** soft-delete, but if IDs cannot be reused **must** implement soft delete and `Undelete` (AIP-164).

## AIP-129 — Server-modified values and defaults

Canonical page: https://google.aip.dev/129

- Every field **must** have one owner, client or server. Server-owned fields **must** use `OUTPUT_ONLY`; all others are client-owned, and the server **must** respect the provided (or absent) value and **must not** modify it.
- An effective value (generated, allocated, or assigned by the service) **must** be two fields: a mutable field the user may set and the service **must not** modify, plus an `OUTPUT_ONLY` field with the service's value. Prefix the effective field with `effective_`:

```proto
string ip_address = 4;
string effective_ip_address = 5 [(google.api.field_behavior) = OUTPUT_ONLY];
```

- User-specified fields **must** be returned unchanged for strings, except a normalized string **may** be returned when the field has a data type annotation.
- A normalized field **must** carry `google.api.field_info` (AIP-202); allowed formats: `uuid`, `ipv4`, `ipv6`, `email`. Normalizations **must** be described with that annotation.
- Why: shared ownership can trap declarative clients in a correction loop; normalization metadata communicates the comparison method (not the algorithm) so clients can judge semantic equality.

## AIP-156 — Singleton resources

Canonical page: https://google.aip.dev/156

- An API **may** define singletons. A singleton **must** always exist by virtue of its parent, exactly one per parent (typically config):

```proto
message Config {
  option (google.api.resource) = {
    type: "api.googleapis.com/Config" pattern: "users/{user}/config"
    singular: "config" plural: "configs" };
}
```

- Singletons **must not** have user-provided or system-generated IDs: the name is parent name plus one static segment (`users/1234/config`), always singular (`users/1234/thing`). They **must** define both `singular` and `plural`, and **may** parent other resources.
- **Must not** define `Create` or `Delete`; they are implicit in parent lifecycle. **Should** define `Get` and `Update`, **may** define custom methods, and **must not** define `Update` when all fields are output only:

```proto
rpc GetConfig(GetConfigRequest) returns (Config) {
  option (google.api.http) = { get: "/v1/{name=users/*/config}" };
}
rpc UpdateConfig(UpdateConfigRequest) returns (Config) {
  option (google.api.http) = { patch: "/v1/{config.name=users/*/config}" body: "config" };
}
```

- Singletons **may** define `List` per AIP-159. The trailing path segment **should** be the plural form (`/v1/{parent=users/*}/configs`). If a real parent ID is supplied instead of `-`, the service **should** return a collection of one singleton for that parent (`users/{user}` behaves like a one-element list; use `GetConfig` instead).

```proto
message ListConfigsRequest {
  string parent = 1 [(google.api.resource_reference).child_type = "api.googleapis.com/Config"];
}
```

Sources: google.aip.dev AIP-111, AIP-121, AIP-122, AIP-123, AIP-124, AIP-128, AIP-129, AIP-156 — content licensed CC BY 4.0; code samples Apache 2.0. Canonical pages are authoritative.
