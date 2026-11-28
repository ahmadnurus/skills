# API Design Review Checklist: <API name>

Reviewer/Agent: <name> · Date: <date> · Version: <v1>

Mark each item pass, fail, or N/A. For every fail, link the canonical AIP and describe the fix. For every deliberate deviation, confirm there is an `aip.dev/not-precedent` comment in the proto and a rationale in the design doc.

## Resources and naming

- [ ] Resources are user-facing nouns, not database tables or implementation types. (AIP-121)
- [ ] Resource hierarchy is acyclic and each resource has one canonical parent. (AIP-121, AIP-124)
- [ ] Collection identifiers are lowercase `camelCase` plural nouns and unique within a name. (AIP-122)
- [ ] Resource name patterns alternate collections and IDs; IDs are DNS-safe. (AIP-122)
- [ ] Resource messages declare `google.api.resource` with `type`, `pattern`, `singular`, `plural`. (AIP-123)
- [ ] Every resource has `string name = 1` as `IDENTIFIER`; `name` is not used for display labels. (AIP-122, AIP-203)
- [ ] Requests for single resources use `name`; collection requests use `parent`; both are annotated with `resource_reference`. (AIP-122, AIP-123)
- [ ] Cross-resource references use name strings rather than embedded resource messages. (AIP-122)
- [ ] Non-singleton resources support `Get` and `List`. (AIP-121)

## Methods

- [ ] Method category order is respected: standard → batch/aggregate → custom → streaming. (AIP-130)
- [ ] Every custom method has a concrete reason a standard method cannot express it. (AIP-136)
- [ ] RPC names and request/response message names match the standard suffixes. (AIP-131–136)
- [ ] `Get`: `GET` on resource path, `name` field, `method_signature = "name"`. (AIP-131)
- [ ] `List`: `GET` on collection path, `parent`, `page_size`, `page_token`, `next_page_token`. (AIP-132, AIP-158)
- [ ] `Create`: `POST` on collection, `body: "<resource>"`, optional `<resource>_id`. (AIP-133)
- [ ] `Update`: `PATCH` with `update_mask`, resource's `name` in path. (AIP-134, AIP-161)
- [ ] `Delete`: `DELETE` on resource path; soft delete rules honored if present. (AIP-135, AIP-164)
- [ ] Long-running work uses `Operation` (AIP-151) or the jobs pattern (AIP-152), not custom polling fields.
- [ ] Batch methods follow the standard batch request/response shapes and document partial failures. (AIP-231–235)

## Fields and types

- [ ] Field names are `snake_case`, clear, and avoid arbitrary abbreviations. (AIP-140, AIP-202)
- [ ] Standard fields are reused with their canonical names and types. (AIP-148)
- [ ] Field behaviors annotate required, output-only, immutable, and identifier fields. (AIP-203)
- [ ] Field numbers are unique, never reused, and reserved when removed. (AIP-180)
- [ ] Time, duration, quantity, and money use well-known types or standard patterns. (AIP-141, AIP-142)
- [ ] Enums have a meaningful UNSPECIFIED zero value. (AIP-126)
- [ ] Repeated fields are plural; maps/unordered lists are marked appropriately. (AIP-144, AIP-203)
- [ ] Sensitive fields are identified; secrets are not part of resource names. (AIP-147)

## Patterns

- [ ] Optional patterns (filtering, ordering, partial responses, revisions, import/export) are justified in the design doc. (AIP-157–165)
- [ ] Filtering syntax and ordering semantics are documented if exposed. (AIP-160, AIP-132)
- [ ] `Update` field masks have documented semantics; unset fields are handled consistently. (AIP-161, AIP-149)
- [ ] Authorization failures use `PERMISSION_DENIED` vs `NOT_FOUND` consistently. (AIP-193, AIP-211)
- [ ] Retry behavior is documented for idempotent and long-running methods. (AIP-194)

## Polish and evolution

- [ ] Every message, RPC, and field has a useful American English comment. (AIP-192)
- [ ] HTTP annotations are consistent with transcoding rules. (AIP-127)
- [ ] Package, file layout, and resource type names follow conventions. (AIP-190, AIP-191)
- [ ] Versioning strategy and stability level are documented. (AIP-181, AIP-184, AIP-185)
- [ ] All intentional deviations are marked `aip.dev/not-precedent` with rationale. (AIP-100, AIP-200)

## Consistency of deliverables

- [ ] Design doc resource model matches the proto messages and annotations.
- [ ] Method matrix matches the actual RPCs and HTTP paths.
- [ ] Open questions are listed with owners, not silently resolved.

## Findings

| Severity | Location | Issue | AIP | Recommended fix |
| --- | --- | --- | --- | --- |
| <blocker/major/minor/nit> | <file:line> | <issue> | <link> | <fix> |

## Deviations

| AIP | Rule | Rationale | Mitigation | Comment present? |
| --- | --- | --- | --- | --- |
| ... | ... | ... | ... | yes/no |

## Verdict

<Ready for review / needs revision / blocked> — <one sentence>.
