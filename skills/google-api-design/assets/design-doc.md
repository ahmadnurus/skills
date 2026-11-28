# API Design: <API name>

> Status: <draft | proposed | approved> · Version: <v1> · Stability: <alpha | beta | GA>
> Audience: <who codes against this API> · Owner: <team>

## Summary

<One paragraph: the capability, why this API exists, and what is explicitly out of scope.>

## Assumptions and constraints

- <Assumption or constraint; remove section if none.>

## Goals / non-goals

- **Goal:** ...
- **Non-goal:** ...

## Resource model

### Resource hierarchy

```text
<service>
└── <parent collection>/{<parent>}
    └── <collection>/{<resource>}
        └── ...
```

| Resource type | Pattern | Parent | Singular / plural | Owner | Declarative-friendly? |
| --- | --- | --- | --- | --- | --- |
| `<type>` | `<pattern>` | — | `<x>` / `<xs>` | `<service>` | yes/no |

Notes on associations, cycles, and references (AIP-121, AIP-122, AIP-124):

- <Why references are by resource name, and how cycles are avoided.>

## Method matrix

| RPC | Resource/collection | HTTP mapping | AIP category | Why this category | Errors |
| --- | --- | --- | --- | --- | --- |
| `Get<X>` | `<pattern>` | `GET /v1/<pattern>` | Standard | — | `NOT_FOUND`, `PERMISSION_DENIED` |
| `List<Xs>` | `<collection>` | `GET /v1/<collection>` | Standard | — | `INVALID_ARGUMENT` |
| `<CustomVerb><X>` | `<pattern>` | `POST /v1/<pattern>:<verb>` | Custom | <Reason a standard method does not fit> | ... |

Every resource has `Get` and `List` unless it is a singleton: <explain any exception>.

## Field and type decisions

| Field | Type | Behavior | Reason / AIP |
| --- | --- | --- | --- |
| `name` | `string` | `IDENTIFIER` | Canonical resource name (AIP-122) |
| ... | ... | ... | ... |

- Standard fields reused: <create_time, update_time, uid, etag, ...>.
- Well-known types and units: <Timestamp, Duration, Money, Decimal, ...>.
- Enums and their zero-value meaning: <...>.
- Sensitive fields: <...>.

## Common patterns

For each pattern present, state why it is needed and what it commits us to:

- **Pagination (AIP-158):** ...
- **Filtering / ordering (AIP-160, AIP-132):** ...
- **Field masks / partial responses (AIP-161, AIP-157):** ...
- **Long-running operations or jobs (AIP-151, AIP-152):** ...
- **Soft delete / revisions / import-export (AIP-164, AIP-162, AIP-153):** ...

Patterns deliberately omitted and when they can be added later: <...>.

## Errors and retries

- Canonical error codes used and when: <...>.
- Retry behavior: <...> (AIP-193, AIP-194).

## Architecture notes (general software architecture, not AIP rules)

- **Service boundaries / ownership:** ...
- **Management vs. data plane:** ...
- **Consistency and invariants:** ...
- **Observability, quotas, migration:** ...

## Versioning and evolution

- Versioning strategy: <...> (AIP-184, AIP-185)
- Compatibility rules we will honor: <...> (AIP-180)
- Migration path from an existing surface: <...>

## Deviations from AIP

| AIP | Rule | Reason for deviation | Mitigation |
| --- | --- | --- | --- |
| AIP-### | <rule> | <why> | <how clients are protected> |

Each deviation is also documented in the proto with an `aip.dev/not-precedent` comment.

## Open questions

- <Question, owner, decision deadline.>

## AIP references

- [AIP-121](https://google.aip.dev/121) — Resource-oriented design
- [AIP-122](https://google.aip.dev/122) — Resource names
- [AIP-130](https://google.aip.dev/130) — Methods
- [AIP-193](https://google.aip.dev/193) — Errors
- <Add the canonical links used by this design.>
