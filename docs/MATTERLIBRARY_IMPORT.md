# Add a MatterLibrary object to a Virtual Matter world

A maker should be able to pick a fort, see it in the intended editor and press **Place**. Their agent should be able to do the same thing through Virtual Matter MCP. Both should use one server operation. Install shared assets once. Give each placed object a separate scene identity.

## What works today

MatterLibrary 1.4 searches, verifies the release, plans a set of kits and stages files in a **new folder**. It cannot change a hosted framing, run a bake, place an object, publish a world or spend credits. The following commands run locally. The project argument points to an existing local asset root for a read-only comparison. Omit it to compare kits alone.

```sh
matterlibrary search "medieval fort"
matterlibrary search "colonial fort"
matterlibrary plan 80001 80007 --object-only --project ./Montage --json
matterlibrary stage 80001 80007 --object-only --project ./Montage --out ./ready
```

For MCP run `matterlibrary mcp`, optionally with `--project ./Montage` at server startup. A tool call cannot select a filesystem root. Search with `search_recipes`, then use `plan_import` with the following arguments.

```json
{"recipes":[80001,80007],"object_only":true}
```

The response contains the release pins, counts, estimated project bytes, external dependencies and conflicts. The first 32 UIDs in each exception list are shown with full counts. `projectChecked` is false unless a local root was configured. The full CLI plan has every UID and revision. `plan` exits with status 2 on conflicts. Staging stops before writing any files. An engine check is still necessary to see layered sources, overrides and unavailable engine assets.

- [Rookgate Keep](https://library.virtualmatter.ai/props/80001) offers 2 or 4 towers, a width of 28–36 m, roof and livery colors, a gate and a well.
- [Fort Saffron](https://library.virtualmatter.ai/props/80007) offers 2 or 4 towers, a width of 23–29 m, stucco, shutters, tile and flag colors. Check for clearance under its drawbridge.
- A width setting describes the construction parameter. The full default bounds for Rookgate span 35.8 × 30.8 m horizontally. Recompute bounds and motion clearance after changing settings.
- Both forts have a 32 voxels/m base and finer part settings. Their demo viewers have one UID with different revisions. Full-kit staging surfaces the conflict. The reviewed object profiles stage ten UIDs together, one recipe and four sounds per fort. They leave out the viewer, touch kit and demo operator. All twelve reviewed studies have this option. An unsupported request fails explicitly.

The Library catalog has an optional `inventory` record. Its `file` is relative to the catalog. Check the byte count, SHA-256 and exact release pin. Each `matterlibrary-inventory/v1` document has a UID map with type, size, payload revision and metadata revision. A reviewed `object` profile also has role bindings, allowed settings, defaults and bounds. Plans can use these records without downloading ZIPs. If a reviewed inventory is absent, the full kit may still be planned from its verified UID receipt. A missing receipt is an error. Staging downloads verified kits and checks their contents against the inventory. Missing-only network transfer is a future server feature.

## Proposed maker experience

1. **Add to project** on a card or detail page opens Virtual Matter. Preserve the release and options across sign-in. From an editor, preselect that editor. From the public site, show the maker's recent editable projects with thumbnails. Show the selected project by name throughout. A play link must resolve to its editable source with authorization.
2. **Preview** at the cursor or the camera target. Show a quick footprint first, then the object. Snap to ground, move, rotate, adjust options and show blocked areas on desktop and touch. Never cut terrain to make it fit without an explicit decision. Cancel discards the preview. Offer an optional details drawer for maker, license, costs, settings and dependencies.
3. **Place** adds one grouped, editable instance. Select it and offer **Undo** and **Place another**. A repeat reuses installed assets. Leave the existing player, cameras, controls, terrain and published play sessions alone.

A free, compatible placement already requested by a maker can proceed through an authorized agent. Ask when a target is ambiguous, rights or payment require approval, or a proposed change affects existing work. Show a direct explanation for a block, for example “The fort overlaps the bridge” or “This project has your edited version of the controller.” A receipt links back to the exact release and lists what was added and reused.

## Proposed platform contract

Keep browsing public. Let the signed-in Virtual Matter service own all project writes. A Library link carries a listing ID and a release pin. Opening it performs no mutation. Do not send project credentials in links or give the public Library service editor credentials.

| Step | Maker or agent | Shared operation |
|---|---|---|
| Find | Gallery or Library MCP `search_recipes` | Select a listing and a reviewed, immutable release. |
| Target | Project chooser or existing Virtual Matter MCP `select_project` | Resolve through the existing edit-target flow. Require an authorized `make` framing. |
| Preview | Editor or proposed Virtual Matter MCP `plan_library_import` | `POST /api/v1/framings/{framing_id}/library-imports/plan` validates access, scope, revision, profile, options, costs, dependencies, transform and clearance. |
| Place | Place button or proposed Virtual Matter MCP `apply_library_import` | `POST /api/v1/framings/{framing_id}/library-imports` takes the plan ID and a stable operation ID. |
| Resume | Reopen or retry the request | `GET .../library-imports/{operation_id}` returns progress, failures or the saved result. |
| Undo | Editor undo or a scoped agent action | `POST .../library-imports/{operation_id}/undo` checks the current revision and other references before applying the inverse. |

The two proposed Virtual Matter MCP tools run in the maker's editor session. They use its selected framing and delegated permissions. Refuse a stale selection. An example plan request for an already selected project would be

```json
{
  "listing": 80007,
  "release": "<Git head selected from the catalog>",
  "profile": "object",
  "settings": {"towers": 2, "width": 26, "stucco": "e6ad58", "joinery": "244a70"},
  "position": [40, 0, 12],
  "yawDegrees": 90
}
```

Treat client coordinates as a proposed placement. A plan is short lived and binds the authorized principal, maker, project, editable framing, editor epoch, scene revision, asset revision, release, parameters, placement, license and quote. A changed target, changed revision or edited transform requires fresh validation. Return a specific action for each failure. A disabled or withdrawn listing must be checked again at commit.

### Resolve the UID graph

- Listing IDs select releases. Maker IDs identify accounts. **Virtual Matter UIDs alone identify assets** including Lua, voxel models, prefabs, sounds, images and textures. A placement has its own instance ID. Never derive identity from file names, extensions, paths, author or content.
- Resolve against the editor's effective asset sources, in engine priority order. Compare revisions only after matching the UID. Include semantic sidecar settings such as rig bindings. Moving or relabeling a file leaves its identity unchanged.
- Reuse an identical revision. Add an absent UID under collision-free storage. Preserve distinct UIDs even with identical bytes. On conflicting revisions, pause with a diff. Leave the original intact. A permitted fork requires fresh UIDs for the changed assets and explicit remapping of every dependent reference. Block missing UIDs or unverified links.
- Check external engine assets and expected types. Distinguish built-in dependencies, project assets, source references and demo-only roles. For the two forts, use the reviewed object closure. Never run a demo installer in the target scene.
- Keep settings per instance. The current studies use a Lua `EDITION` table. A placement adapter must take validated instance settings or generate a separately identified derivative. Editing the shared script in place could change an earlier fort.

### Enforce a single durable edit

1. Check edit permission, delegated scope and library rights on the server. Separate installation from public remixing and publishing. Explicitly approve any charge and tie the reservation to the operation. Settle once after verification or release on failure.
2. Resolve a small verified inventory first. Stage only missing UID revisions server to server, outside the file watcher. Do not pass archive bytes through a model. Use bounded parallel transfers and cache authorized immutable inputs. Cache bakes by recipe UID and revision, dependency UID revisions, runtime and engine build, normalized settings, seed and voxel resolution. Recheck access on cache hits.
3. Prepare the preview in isolation. Validate the recipe contract and allow only reviewed runtime capabilities. For these studies run the object builder at unit scale and identity rotation in a compatible worker. Inspect the result, then transform the assembled root. A creator's arbitrary Lua must never run with editor privileges just because a ZIP was downloaded.
4. Serialize the final edit on the target framing. Fence it using the editor epoch and base revisions. Check permission, dependency conflicts, placement and quote again. Journal the intended additions, original state, per-operation IDs and inverse before exposing changes. Use an editor batch to install assets and place one root. No other framing receives the edit.
5. Check every UID and type in the effective engine view. Verify bindings, parts, placement and a durable scene save before returning success. Store the maker, actor, origin, publisher, release, parameters, installed and reused UIDs, new instance UID, revisions and undo receipt. Never publish automatically.
6. Scope idempotency to principal, framing and operation ID. An identical retry returns the prior result. Reject reusing a key with a different request. A deliberate second placement gets a new operation and instance. Recover interrupted work from the journal. Undo or rollback may remove only the operation's own additions that have no other users. Do not overwrite subsequent edits.

### Where to implement

In the Virtual Matter platform checkout, reuse `cli/src/mcp.ts` project selection and the edit checks in `backend/app/routers/framings.py`. Add a dedicated framing import service and a session-agent batch operation. The existing `backend/app/routers/assets.py` attachment records a montage-wide association, then `backend/app/services/asset_propagation.py` attempts to copy it to live framings. It cannot guarantee an installation in exactly one editor. The individual file calls in `session-agent/server/api/files.py` also lack a multi-file scene transaction.

Start with both forts in a disposable editable framing. Verify two differently configured copies, a renamed dependency, a different UID in the old location, a shared viewer conflict, an occupied footprint, concurrent edits, revoked permissions, a stale plan, interrupted transfers, duplicate retries, undo after reuse and save/reopen. Check that the existing player and other framings are unchanged. Test walk, turn, actions and reset on desktop and touch, in both phone orientations. Record physical-device and emulation results separately. Only enable new asset classes after proving their object contracts and host requirements.
