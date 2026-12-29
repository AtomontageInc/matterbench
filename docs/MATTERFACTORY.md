# MatterFactory

Make a private collection of interactive Virtual Matter props. An edition starts with a brief and ends with a Lua recipe. The optional Studio step turns that recipe into a reusable, editable native prefab. Every attempt has a permanent number, including a failed draw, interrupted bake or incomplete guest check. None of these jobs changes benchmark scores or publishes anything.

## Start the workbench

From a trusted checkout on macOS, install the project environment and FFmpeg with the libvorbis encoder. The optional Lua compiler `luac` checks each generated script. These commands start a local review room.

```sh
uv sync --frozen --python 3.12
source .venv/bin/activate
matterfactory serve --open
```

You can also open [MatterFactory.command](../MatterFactory.command). It uses the project environment and loopback port 7846. The CLI chooses a free loopback port by default. Keep the terminal open during production. Control-C closes the room and stops work after the current safe step. Opening the room starts no editor, creator or inference model.

1. Choose **Turn on**. The **Workshop** can run continuously with no model or account. It rotates through original mechanical plans such as a courier bicycle, a spring pump, an orrery, a cutaway toaster, a lunch carousel, a folding emergency beacon, a three-dial postal puzzle, a pushcart library, a boardwalk prize crane and a two-axis telescope. Editions vary the parts, dimensions, finish and sound within those plans.
2. Choose **Hosted creator** for a new design from a written brief or the director’s next commission. Review the displayed configuration and authorize a finite number of subscription sessions for that batch. The permission expires on stop. **New brief** and **Revise** only enqueue work. Neither starts a subscription run.
3. Choose **Bake and test** only on a machine with the pinned private Studio adapter. A recipe can also be baked later as a linked edition. The original stays in the library. **Production settings → Bake existing recipes in batches** makes editable prefabs one at a time. Choose **Run player checks too** for the full guest path.
4. Review the latest pieces as they arrive. **Keep** and **Pass** affect the director’s mix of families. An imported or custom recipe without a family shares its vote across plans with the same interaction type. The most recent decision per design wins, so repeated bakes never multiply a vote. Production settings show the next automatic family and the number of rated recipes. **Revise** queues a new edition. A private note stays in the review history. A written change request goes to the creator with that one assigned design. Decisions can be cleared.
5. Turn on browser notifications in production settings to see each completed edition while the review room is open. The workbench follows new items unless you pick an edition, open a dialog, type a note or watch a clip. Go back to **Workbench** to follow the latest again.

Use the Library search for a title, material, action or edition number. Change the view to scan every loaded design in action, from behind or in section. **Latest** shows current branches, choosing the strongest successful build per design. **Designs** also includes superseded recipes and groups repeat builds. Use **From #** on a linked edition to inspect its predecessor. An older edition can have more runtime evidence than the latest design. **All attempts** includes unsuccessful attempts. The live room loads older pages on demand. The offline gallery includes the entire library.

### Compare a group

Open `index.html#library?ids=12,9,7&angle=operate` to see those three editions in order. Change the angle to `drawing`, `section`, `above` or `rear` to compare construction. You can list up to 64 edition numbers from the same library. Links to missing editions show a notice. A query such as `index.html#library?q=wood&angle=section` finds the latest matching designs. Each bookmark opens a view without submitting a review or starting a job.

Open a card and use the arrows to move through just those results. Choose **Library** to return to the group, or **Latest** in the library to see current editions. Use **Workbench** to return to production. Keep review links local to the same collection. The edition numbers belong to that library.

### Take examples with you

```sh
matterfactory playground ~/MatterFactory/Playground.html
matterfactory playground ~/MatterFactory/Selection.html 12 9 7
```

The first command packs the current rideables and scored puzzles into a single private HTML file. The second takes specific editions and can include other mechanisms. Choose a new filename each time. Open the saved file in a browser with WebGL 2. Try **Ride**, **Play** or **Operate** from a card. Select its picture to inspect sections, see the build evidence and download the compact Lua recipe. The file includes drawings, controls and sound effects. Native prefabs and player scenes stay in the library. It makes no network requests.

Use the bookmark buttons to make a shortlist. **Picks** shows those choices. Choose **Save picks** before closing or reloading. The downloaded JSON contains the selected names, edition numbers and design hashes. No choices go back to the library automatically.

```sh
matterfactory picks ~/Downloads/MatterFactory-picks.json
matterfactory picks ~/Downloads/MatterFactory-picks.json --apply
```

The first command previews what would change. The second records **Keep** for each matching, unreviewed, current design in a single transaction. A newer bake of the identical recipe can receive the vote. Existing decisions and superseded designs are skipped. A mismatched name or hash cancels the import. The list cannot enqueue work or turn on the factory.

### Find and adapt Town Works recipes

Town Works is an authored starter collection for buildings, nature, people, animals, vehicles, strategy games and equipment. It includes the earlier Trail 4x4 and Scout Tank. Search and editing run locally without a model, account or running Factory. The commands below use fresh output names.

```sh
matterfactory town --editor "Building Workshop.html"
matterfactory town --index "Library Index.sqlite3"
matterfactory town --catalog "Library Index.sqlite3" --search "blue colonial fort with two towers" --out fort.json
matterfactory town --catalog "Library Index.sqlite3" --search "7 room cottage"
matterfactory town fort-tribal --width 18 --depth 16 --towers 3 --color '#b64036' --sources palisade.zip
matterfactory town --sources "Town Works.zip"
```

Open the HTML file directly in a modern WebGL 2 browser. Choose a style, change the footprint, open the entrance and drag the section slider through the building. Copy the address to return to the same design and finish. **Save Lua kit** includes scripts and shared building sound effects. **Save JSON** produces the recipe for import. The four fort styles are medieval stone, coastal colonial, an invented community’s timber hill fort and a stepped adobe citadel. Each has 60 layouts with zero to four towers. The cottage, tile garden house, apartments and bakery add another 132 layouts. Room counts include two or three rooms per floor, subject to width and use.

The SQLite file stores 32 patterns and 399 complete layouts before recoloring. `patterns` holds titles, tags, defaults and descriptions. `layouts` holds dimensions, scale, landmarks in metres, canonical recipe JSON and its SHA-256 digest. `--catalog` opens that file read-only and checks the chosen recipe. A new finish uses the corresponding pattern’s trim and shading rules. Search recognizes a small vocabulary of tags, counts, dimensions and colors. Unsupported layouts return no matches. Use a single pattern key and explicit options for detailed validation errors. The search index and downloads stay private.

To add the defaults to an isolated local gallery, run the following command. It imports only missing designs, by exact recipe hash, and leaves unrelated queued jobs alone.

```sh
matterfactory --home "$HOME/MatterFactory/Town Works/Library" town --all
```

The `matterfactory/site-1` schema stores large scenery at reduced scale. Apply `recipe:manifest().placementScale` once to the **prefab root** when placing it. Keep child pivots, joint travel and interaction coordinates in root space. The regular prop contract and its limits are unchanged. Test a new placement, contacts, player reach and sound in a fresh Virtual Matter project before sharing it.

For browser and source checks, use a fresh output directory. With Node installed, `--routes` also measures the open and closed paths from an outside start to named interior points and samples the moving parts across all 372 building layouts. See the JSON lines files in the output directory for individual readings. The method samples the recipe lattice at 128 voxels per model metre. These checks cover source geometry and desktop and emulated touch previews. A real bake, runtime material inspection, guest controls and physical phone tests remain separate.

```sh
python -B scripts/check_town.py --editor "Building Workshop.html" --programs --routes --out town-checks
```

### Try the private Fort Yard pilot

This small set starts with one player task. Board a vehicle, watch the bolt slide back and drive through the gate. The gatehouse has two hollow towers with timber floors, ladders and open arrow slits. The Trail 4×4 has a working steering wheel and wipers. The Scout Tank has a pivoting display turret and ten turning road wheels under fixed track covers. The barrel is sealed. Use **Horn** or J to see each vehicle's extra motion. Open a drawing for sections, material samples and the Lua recipe.

Build in an empty private folder. These three designs are authored locally in `matterfactory/outpost.py`. The commands use no model, Studio instance or public export.

```sh
yard="$(mktemp -d)"
python - "$yard" <<'PY'
from pathlib import Path
import sys
from matterfactory import outpost
from matterfactory.design import encode

for i, make in enumerate((outpost.gatehouse, outpost.trail_jeep, outpost.scout_tank), 1):
    (Path(sys.argv[1]) / f"{i}.json").write_text(encode(make()))
PY
matterfactory --home "$yard/items" import "$yard/1.json"
matterfactory --home "$yard/items" import "$yard/2.json"
matterfactory --home "$yard/items" import "$yard/3.json"
matterfactory --home "$yard/items" playground --fort-yard "$yard/Fort Yard.html" 1 2 3
```

Open `Fort Yard.html` in a WebGL 2 browser. Use `#ride-2` or `#ride-3` for direct entry. Press E to board, W or S to drive, A or D to steer, Space to brake, O for the overview and R to reset. Touch players can drag the stick and turn the camera with another finger. The preview places a double-size gate in the yard. Its collision checks approximate the chassis with discs. It accepts only the three inspected designs. The automatic gate, reverse and crossing check belong to this offline course. The separate Lua assets still need integration and verification in a Virtual Matter world.

## Read MatterLibrary from another machine

The [access guide](https://library.virtualmatter.ai/api/) and [catalog](https://library.virtualmatter.ai/api/v2/catalog.json) are public. Every current reviewed edition has one source kit. Select **Download recipe** on its gallery page or use the standalone command with Python 3.9 or later.

```sh
curl -fsS https://library.virtualmatter.ai/api/v2/matterlibrary.py -o matterlibrary.py
shasum -a 256 matterlibrary.py
python3 -I matterlibrary.py search "steering wheel"
python3 -I matterlibrary.py show 80006 --json
python3 -I matterlibrary.py read "https://library.virtualmatter.ai/props/80002#resolution" --count 30
python3 -I matterlibrary.py get 80002 --out ./palm
```

Compare the CLI digest with the access guide before running it. The project install also provides `matterlibrary`. On other machines with `~/.local/bin` on PATH, use `install -m 755 matterlibrary.py "$HOME/.local/bin/matterlibrary"`. A fresh terminal invocation loads the latest catalog. Search results support pagination with `--limit` and `--offset`. Use `--json` on any lookup or download. Each recipe accepts its numeric ID, a link, exact name or unique match. The six studies also have aliases `fort`, `palm`, `court`, `mill`, `oak` and `rover`. Use the numeric ID to avoid ambiguity.

The CLI verifies byte counts, SHA-256, member paths and package identity before writing to a new directory. It never runs the downloaded scripts. Read `README.md` before using the demo. Baking, game integration and review remain separate operations. To pin content, pass the recorded `--sha256` to `get` and retain the download. A local mirror can supply `--catalog /path/to/catalog.json` before the subcommand or set `MATTERLIBRARY_CATALOG`. Preserve the relative `recipes/` and `inventory/` directories. See [Add a MatterLibrary object to a world](MATTERLIBRARY_IMPORT.md) for UID planning, staging, the proposed editor flow and the limits of local checks.

### Native assemblies

Use [the Data Realms collection](https://library.virtualmatter.ai/?maker=datarealms) or the exact maker filter.

```sh
matterlibrary search --maker datarealms
matterlibrary search "combat robot" --maker datarealms
matterlibrary show 81006 --json
matterlibrary get 81006 --out ./combat-robot
```

Open the kit’s README first. A native kit can contain an editable voxel assembly, a procedural builder or both. The entry and usage modules load separately. Identify every model, sound, image, script, texture and prefab by the UID in its metadata. Keep each .zma sidecar with its payload when moving it. Use paths only to locate bytes. Never fall back to a name or digest for an unbound UID. Check the dependencies before combining kits. Some variants share a controller with a different default rig or wreck.

```sh
matterlibrary plan 81148 81149 --project ./Montage
matterlibrary stage 81148 81149 --project ./Montage --out ./ready
matterlibrary plan 80001 80007 --object-only --json
```

CLI 1.4 checks UID inventories and the optional local project read-only. Distinct UIDs stay distinct even with identical bytes. A changed revision of an existing UID stops staging. Inspect the conflict before choosing a revision. The staged `Project` directory holds only missing assets and their sidecars. Keep the import plan and optional helpers outside Studio. Verify external UIDs and effective engine sources separately. For the twelve reviewed studies, `--object-only` skips the demo installer, viewer and touch kit. It records the recipe, sound UIDs, settings and bounds in the plan.

The Data Realms release contains 228 Cortex Command 3D assets. A kit groups the working parts of one asset. A rocket can include its door, landing legs and wreck sections. Read the description for substitutions and controller adaptations. Entries marked **CC3D Common Assets** refer to engine resources in `recipe.json` under `engineAssets`. Verify the required UIDs in the editor. The shared voxel files remain in the engine library. The drone, pickaxe and brain have an optional high-resolution source at the same display size. Pass `{display=true, detail=true}` to their preview.

Follow the guide for the specific asset. The preview places a separate assembly. Terrain builders expose a planning step before an explicit terrain edit. Full gameplay can require game or mission services. A photograph and measured part volumes verify the preview. Neither establishes that the character, vehicle or weapon was played in a different game.

The current catalog lives at `/api/v2/catalog.json`. Its envelope retains the original schema. The `native` kind extends the file types and allows up to 1,024 members, 25 MiB compressed and 45 MiB expanded per download. The pre-1.2 catalog at `/api/v1/catalog.json` retains workshop and study recipes for installed clients with smaller limits.

### Take an asset to your own Git host

Every reviewed source release has a standalone repository. For example, clone the palm with Git alone.

```sh
git clone --origin library https://library.virtualmatter.ai/git/80002.git palm
git -C palm log --oneline
```

The public Library remote allows reads. A maker can add a separate `origin` for their own repository and choose when to push. Their credentials stay with their Git client. A local Git branch does not register a fork under a Virtual Matter account.

With account remixes enabled, a maker can also clone a published free or optional-tip remix. For example, after editing their local copy, they can check whether the publisher has made further changes without updating their own working files.

```sh
git -C palm fetch library
git -C palm log --oneline HEAD..library/main
git -C palm diff HEAD...library/main
```

The account’s publication history determines which revisions are visible. Drafts and protected edits stay out of public Git history. When a maker sets a price or disables remixing, the Library stops serving the public repository. Existing copies remain on the maker’s machine.

The CLI supports a verified checkout with no remotes. It checks the bundle and source kit, both release commits, file modes, paths and every source byte. It refuses to overwrite an existing folder.

```sh
matterlibrary search --maker virtualmatter palm
matterlibrary history 80002
matterlibrary checkout 80002 -o palm-source
matterlibrary feedback 80002
```

The original release commits were assembled retrospectively from confirmed catalog and source publication dates. The first includes `MatterLibrary.json`, with recorded workshop history. The next contains the exact reviewed release. An earlier design change can have a measured summary without a public source revision. Maker and publisher come from the release manifest or the signed-in Virtual Matter account. A Git author line is editable and provides no account verification.

### MCP access

Use the same script as a local stdio server. For example, from a stable installation directory, run the following command to register it with Codex.

```sh
codex mcp add matterlibrary -- python3 -I "$PWD/matterlibrary.py" mcp
```

`search_recipes` accepts a query, an exact maker handle, a limit and an offset. `get_recipe` inspects metadata and lists files. `read_recipe` returns the main Lua or a specific file, with optional line range. `fetch_recipe` writes to a versioned cache under `~/.cache/matterlibrary` and returns paths. These three single-kit tools take a string `recipe`. Use `plan_import` with `{"recipes":[80001,80007],"object_only":true}` to inspect dependencies for both forts. Start the server with `mcp --project DIR` to check a local asset root. Only a response with `projectChecked` set to true includes that comparison. The client cannot choose an arbitrary file destination or network origin through tool arguments. A server operator can set `mcp --cache DIR` at startup.

The optional comment tool requires an operator-provided 24-hour `MATTERLIBRARY_AGENT_TOKEN`, the official catalog, and `mcp --allow-comments`. The user can revoke or rotate the key in the Library profile. The agent must call `comment_recipe` with `recipe`, `text`, `kind` (note, worked or problem), a stable `operation_id` for retries and `confirm: true`. The CLI equivalent is `matterlibrary comment 80002 "Feedback" --kind note --confirm-public`. Only send feedback the maker has authorized for public posting. Never put the key into a prompt, logs or repository. A key cannot rate, pay, publish or manage recipes.

### Public API

Read the `recipes` array from `https://library.virtualmatter.ai/api/v2/catalog.json`. Use an identifying HTTP User-Agent. For each item, resolve `archive` relative to the index. For example, `https://library.virtualmatter.ai/api/v2/recipes/80002.zip` contains the palm source. Validate both `bytes` and `sha256`. Each `recipe.json` records the engine, `entry`, asset folder, `install`, and base density. Study kits carry the original Lua, settings, part guides, viewer and sounds. Workshop kits use the validated archival design and matching audio with the current compiler and controller templates. No historical controller is loaded from a job. A gallery status describes the recorded edition and does not certify a newly compiled bake.

## Manage published assets

Sign in at https://library.virtualmatter.ai/ with a Virtual Matter admin account. In **Gallery**, narrow the results by maker, category or search, then choose **Select**. Click or tap cards, press Space on a focused card, or Shift-click the end of a range. **Select all matching** covers the full result set, including cards below **Show more**. The toolbar counts any selections outside the current filter. **Clear** and **Done** both clear the selection.

Choose **Tags** to add or remove a tag, or **Delete** to review the selected names, IDs and maker accounts. Confirm the exact count. If a listing changed in the meantime, review the selection again. Deleting a parent temporarily hides dependent remixes. Choose **Undo** immediately or open **Trash** later to search and restore any number of listings. These operations preserve feedback, attribution, files and history. Copies that someone already downloaded remain on their machine.

Open an asset and choose **Edit asset** to correct its listing or change a recipe file. Title, resolution and file edits create new source revisions. The original maker and publisher stay credited. Use CLI 1.3.0 or later for Git checkouts with additional commits. Existing Git clones can fetch the new revisions. See [the admin service](../matterfactory/community/README.md#library-administration) for permissions, file limits and release safeguards.

## Build MatterLibrary

[MatterLibrary](https://library.virtualmatter.ai/) publishes a reviewed snapshot of MatterFactory output with a separate service for signed-in community features. **Gallery** lists the current props using the same edition rules as the workbench. [Activity](https://library.virtualmatter.ai/activity) lists the history of the available recipes, including older editions, repeat bakes and attempts marked for review. A queued job or failure before any recipe exists stays in the private workbench. The refinement count measures design changes, so several refinements can belong to one prop.

Install the WebP command line tools for `cwebp`. Choose a new output directory each time. This command works offline.

```sh
matterfactory log private/factory-log-01
python -IB scripts/check_factory_log.py private/factory-log-01
```

Open `index.html` in that folder or serve the folder over HTTP. Local previews copy links within the preview. The public edition uses Cloudflare Workers Static Assets in the same account as MatterBench. Anyone can open [a particular prop and view](https://library.virtualmatter.ai/props/285/rider) without signing in. Earlier links ending in `#prop/285` and `#prop/278/section` also work. Factory job management, reviews and native world downloads stay in the private workbench. Source distribution requires a separate release option.

To prepare a public release, first review the credits and any player captures as described below. Use two new directories.

```sh
matterfactory log private/library-02 --library --credits /path/to/credits.json
python -IB scripts/check_factory_log.py private/library-02 --cloudflare private/release-02
```

`--library` sets the address used by **Copy link**. The second command checks the exported files, decodes every image and exercises the gallery on desktop and emulated phones. It prepares the second folder with the headers and routes for direct links. Both commands run offline. Publish only the checked release directory to the MatterLibrary host. The gallery reflects the last published export, so new factory work stays private until the next release.

For a release with Git and community features, supply `--publications /path/to/approved.json` together with `--recipes` and any required `--kits`. The reviewed manifest pins the exact selection, titles, handles, release dates and digests. The build needs Git and creates a separate public repository for each approved ID. The [community service notes](../matterfactory/community/README.md) cover the account boundary, switches and tests.

To reproduce a release with UID corrections, also supply `--source-revisions /path/to/revisions.json` with the reviewed `updates/` tree beside it. Preserve all original credits, kits, bindings, sidecars and approved base digests. The release builder reproduces the pinned Git parent, checks each changed member and appends the corrected version. It creates a separate UID inventory per release. The `portable-study/v1` profile requires explicit review of the object-only dependencies. Never reissue IDs on a rebuild. A missing UID blocks import until the publisher supplies authoritative metadata.

### Carrying native assemblies forward

Add `--native /path/to/curated/native.json` to the log command and `--native-kits /path/to/kits` to the release command. Keep the existing credits, study selection, workshop home, study kits and publication manifest. The native selection has schema `matterlibrary-native/v1`. Its items contain the approved ID, time, model credit, packaging brief, design and native metadata. Its sibling `views/` folder holds the selected WebP captures. The release step reads only the listed ID ZIPs. A reviewed publication row binds each digest, original maker and publisher. Keep the private project, sync directory and capture logs out of the release.

### Including the detail studies

[Detail studies](https://library.virtualmatter.ai/studies) shows independent Lua builds alongside the workshop recipes. The public release includes selected Virtual Matter screenshots, recipe drawings, alternate designs and short silent animations. The optional source release includes the selected Lua, editable settings and matching sounds. Test records and workspace files remain local. The first collection uses permanent numbers 80001–80006. The six harbour studies use 80007–80012. Keep the original bake and packaging dates on subsequent releases. The studies do not occupy jobs in the workshop queue.

Supply the reviewed selection on **each** release that includes these builds. For example, with both reviewed files available, use two fresh directories and run the following commands.

```sh
matterfactory log private/with-studies --library --credits /path/to/credits.json --studies "/path/to/combined-studies/MatterLibrary.json"
python -IB scripts/check_factory_log.py private/with-studies --cloudflare private/release-with-studies \
  --recipes "$HOME/MatterFactory" --kits "/path/to/combined-studies/Kits"
```

Use `--recipes` only after approval to disclose the current collection's source. The option packages exactly the reviewed current IDs, never the whole workbench. With studies present, `--kits` must point at their checked catalog, scripts, Ogg files and SHA256SUMS. The builder checks source digests, rejects mismatches, re-reads the packages through the standalone client and stages the CLI, documentation and JSON index alongside the gallery. The private snapshot remains unchanged. Omitting both options produces a gallery without recipe downloads.

When two sets use different versions of the shared viewer, pin the older entries with `viewerSha256` in the private kit catalog. Store each pinned copy under `Viewers/<sha256>/ML Viewer.lua` and include it in `SHA256SUMS`. The exporter keeps `Studies/ML Viewer.lua` inside every ZIP. Check previous ZIP and Git digests before deploying. When combining the objects in a project, use the approved object-only profiles. For a demo, the two viewer revisions conflict. Resolve the common UID explicitly before installing either version.

The selection names the individual public views and their SHA-256 digests. The exporter checks those digests, requires all four gallery angles, encodes the stills as WebP and uses `ffprobe` to check silent MP4 previews. A changed image, unknown field, linked source or reused ID stops the export. Keep the selection file and build folder outside the public directory. Without `--studies`, the log continues to export only the workshop ledger.

For a study, **In game** shows images captured in a Virtual Matter client. The other tabs illustrate the same recipe with an offline tool. The test notes describe the actions and building routes checked in Studio. These are authored examples, separate from the benchmark trials.

### Voxel resolution

Open **Suggested resolution** on a prop to see the base density at recipe size. Expand a group for the individual part names and densities. If the photographed bake differs, the arrow runs from the original to the suggestion. **Copy link** includes `#resolution` when this panel is open. The [palm](https://library.virtualmatter.ai/props/80002#resolution) also compares moving object counts. The [truck](https://library.virtualmatter.ai/props/80006/dash#resolution) shows why the driver’s controls can use a finer grid than the body panels.

A study selection may include a reviewed `resolution` record. It contains `defaultVpm`, `note`, `groups` and `layouts`. Each group gives its `label`, suggested `vpm` and a list of pairs giving the part name and original density. Every original part must appear once. When present, the first layout must match the photographed build. The exporter and release checker reject unrecognised fields, incomplete coverage and invalid densities. Older independent studies without a guide still work and do not inherit workshop assumptions.

The standalone study kits expose `recipe:resolution()`. Set the Lua `BAKE` table **before a fresh bake**. Choose `density="original"` for the gallery settings or `density="suggested"` for the base and exceptions. Group and part overrides take precedence, with a named part last. For the palm, `articulation` selects `segmented`, `whole` or `grove` independently. For [Millrace Willow](https://library.virtualmatter.ai/props/80009#resolution), use `crown="fused"` and `seat="none"` in `EDITION` for a four-object tree. The [sidecar](https://library.virtualmatter.ai/props/80012/dash#resolution) uses 128 voxels/m for its frame and 2,048 only on its two small instrument faces. Use `groups={dial=512}` in `BAKE` to reduce those faces if the player sees them only from a distance. Each kit enforces its own density range. The gallery data contains the reviewed numeric guidance and captions. The source kit also contains the Lua and its editable settings.

The standard MF builder uses 128 voxels per metre at recipe size. New MF Recipe files report this shared setting and its equivalent after any uniform site placement scale through `recipe:resolution()`. This standard builder still requires a 128 voxels/m scene. Verification recognises exact older templates so historical kits do not need rewriting. Scaling an already baked object changes its size. Streaming priority affects what a client sees at a given moment. Neither operation rebakes the source brushes.

### Credits and history

The exporter reads the original maker record for hosted commissions. The model used for a later compile or a benchmark recommendation cannot supply a missing creator credit. The original model and brief follow each edition. The time comes from the matching completion event or the recorded creation time. A later vote has no effect on the date. For the workshop series, front, in-use, back and cutaway views are renders of recipe geometry. Rider poses can change between builds of the same design. Historical player screenshots stay attached to the job that produced them.

Names, descriptions, material lists and the drawings become visible to readers. Examine these before sharing. Explicitly select any other copy or player images for publication with `--credits /path/to/credits.json`. Keep this JSON file private. Each key is the recorded job number as a string. Each value needs the matching `info.design_sha256` as `sha`. An example entry follows.

```json
{
  "12": {
    "sha": "<replace with the design hash>",
    "brief": "Make a small folding cabinet with a working hinge.",
    "shared": true,
    "station": "cabinets"
  }
}
```

Use `shared` only for direction given to a group. For an imported design, include `model` only if the creator model is documented. Select `change` on the relevant revision for a public description of the work. Set `guest` to true only after reviewing all the desktop arrival, active, mounted, ride and view images for that job. The snapshot excludes the review database, raw requests, private notes, logs, Lua and downloads. The separate recipe stage adds only the approved source kits. It checks completed delivery hashes and rejects mismatched credits or linked images.

Run the export and the check again after a batch, review the result and publish only that new output folder to update the log. Generating a snapshot starts no creator or server and makes no hosting changes.

## What the evidence means

| State | What has been checked | What to try |
| --- | --- | --- |
| Recipe ready | Bounded data, generated source, sound files, drawings and inspection. The details report whether a Lua parser was available. | Open **Explore in 3D**, turn the object, isolate a part or material and move the cut through it. |
| Prefab · server checked | A fresh server built the native volumes, saved, reloaded and inspected them, then inserted and exercised an independent copy. | Obtain the prefab under **Get files**. Test player input and sound separately. |
| Native checks passed | The native checks plus the complete desktop, portrait and landscape guest checklist for this edition. | Download the demo scene, watch the silent clip or choose **Play in Virtual Matter** in the live room. |
| Check incomplete | A recipe exists but a later inspection, bake or client check failed or stopped. | Review the receipt and measurements. Retry as another attempt. The room withholds unverified native downloads. |

The browser inspector evaluates the ordered solid and cut brushes on an independent grid at 76 samples per metre. Drag to orbit, pinch or scroll to zoom, and change the cut direction. A striped face marks an actual section through sampled material. The cut stays attached to its part during motion. The inspection report counts a cell as interior when its six immediate neighbours are occupied. Thin hardware can lack an interior sample at this resolution. Zero sampled overlap at a pose cannot establish clearance along an entire path.

On a four-position selector tap **Next** or press E. Each press advances one quarter turn and holds that selection. Wait for the stop before pressing again. A fourth press completes the turn. Watch the Blue Plate serving tray and its pinion rotate at a two-to-one ratio. The cam retracts the push button between positions. The mechanism presents the dishes for inspection. It does not remove them from the tray.

Turn on **Play mechanism sounds** for the switch and moving parts. The separate cue button plays the prop’s action sound. In a three-dial puzzle the same button selects a wheel and the release plays the sound. The recipe chooses short mechanical effects for gears, valves, rolling wheels and similar parts. Audio requests in a controller trace show when a sound should start or end. Browser and hardware playback can differ.

### Ride a vehicle, push a cart or play a puzzle

Choose **Try a ride** on a vehicle or open `index.html#ride-12` with its edition number. Walk up to it, tap **Ride**, push the stick forward and lean it left or right to steer. Drag the yard with another finger to look around. The arrow shows the direction back to a distant vehicle. Use **Overview** for the whole yard. Hold **Brake** until **Step off** becomes available. **Ride FX** switches the rolling and switch sounds. Tap the labelled cue separately to ring the bell or sound the horn.

On desktop use WASD or the arrows to move, E to board or step off, Space to brake, J for the cue, M for rolling sounds, O for the camera and R to reset. Drag to turn and scroll to zoom. The preview pauses drawing when stationary. Closing it releases the controls and graphics buffers.

Make a travelling bookstall with `matterfactory run --family bookcart --count 1`. Choose **Push the cart** and take the bar from behind with **Push** or E. Walk forwards or backwards and steer. Hold **Brake** or Space to park. **Open** or J folds both covers back and lifts the display. Use **Let go** to walk around it. Close it before moving off. The wheels stay locked as the display moves and while it is open.

Each of the twelve books has covers, pages in a solid block, a spine, bands and a label. Open the cutaway to see the steel at the centre of the wrapped handle. The cart has two independently rolling back wheels and a swivelling front assembly. In a turn the outer wheel travels farther, the inner wheel less. The controller integrates the front wheel travel along its steered path. There is no wheel slip or simulated paper flex.

For a puzzle choose **Explore in 3D** or use `index.html#view-12`. An edition with an `alignment` task scores once when all motion settles. A selector counts each completed quarter turn. A timed puzzle counts each coast to rest. Aim all indicated markers at the target, including markers turning in opposite directions. A match sounds the cue. Reset clears the attempts and wins. The server evaluates the signed offsets of the marker centres around their actual axles. The preview calculates the directions independently from the displayed joint rotations. The authoring checks require both a reachable win and a reachable miss.

Try Sky Post with `matterfactory run --family postbox --count 1`. Select a wheel with **Dial** or J, and turn it a quarter turn with **Turn** or E. Point all three arrows up. Each front arrow shares its shaft with a notched bronze cam behind the panel. Look through the back as the three teeth enter the notches, the roof opens, the courier rises and the wings unfold. **Reset** starts over. The Lua release uses the marker directions. Mechanical resistance and gravity are outside the simulation.

The Sky Post tests check all 64 dial combinations in the browser controller. They also lower the fork against each cam in all four positions using independent brush intersections. The solved angle must be clear and the other three must block the fork. Those checks describe the workshop plan. Other `sorter` recipes can use different mechanisms.

Try Tidal Claw with `matterfactory run --family tidal --count 1`. Solve the three dials to lower the crane, close both hooks under a brass and steel stud, lift the octopus, carry it across to the rising tray, release and lower it. Look inside the prize in **Cutaway** to follow a steel tie from the bronze washer through the rubber filling and up the lifting stem. The arms have flexible cores under fabric.

The prize follows the hoist along a prescribed path. The crane test measures the brush extents along the stroke and requires two supporting shoes throughout the crossing. It detects a deliberately mistimed release. These measurements establish clearances in the plan. They do not measure forces or material deformation.

### Survey three stars

Run `matterfactory run --family nightwatch --count 1`. Open **Explore in 3D** or **Play**. Use **Through scope** or O for the eyepiece. Pan with E and tilt with J. The barrel moves one stop at a time and reverses at the ends. Each new star earns one chime. Repeated sightings do not score. When all three are logged, the bay doors slide open, a probe rises and its solar panels unfold. The watchkeeper’s ears lift on their own bearings. Reset for a new survey.

The stars are actual spheres. Each line of sight is checked through the ordered additions and cuts, including the bore, both bearing arms, the scenery and the reward in its closed position. The extended motion check covers all 15 stops, intermediate positions between the stops and the launch from each of the three targets. The Lua exercise compares the barrel’s actual forward direction with the three target vectors after each stop. The browser uses its own joint matrix. The offline scope is a perspective projection through the sampled voxels. It simulates aiming and leaves out optical refraction.

For a native bake the Studio check aims a second copy using the public controls. Nine rays at each target must first strike that star. Sixteen radial rays at each stop must strike the expected bore surfaces at two depths. A different part, a wrong material or a position error of two voxels or more fails the check. The raw ray measurements and stop log are saved separately. The test only runs when a native bake is requested.

### How to read previews

Both WebGL 2 previews are diagnostics of the recipe. **Explore in 3D** holds the object on a stand. **Try a ride** includes the yard and a jointed rider. With Lua and Node installed, `matterfactory check-library --replay` sends identical inputs to the local Lua controls and the browser simulator. Each seated vehicle receives 186 steps. The cart receives 387 steps, including steering in reverse, operating the display and trying to push while the wheels are locked. It checks accepted and refused actions, walking, mounting, steering, braking, dismounting, another boarding and reset. The position and rotation of every moving body and rider segment must agree to within 0.000001 in each component. This comparison cannot certify native construction, handling, contact, sound playback or physical phone controls. The game itself is built entirely with editable Virtual Matter volumes at 128 voxels per metre. No inspection renderer, web page or polygon asset is installed in the world.

### Pause a mechanism

In **Explore in 3D**, choose **Inspect motion** to pause the live controller. Drag the slider, use the one-percent steps or choose **Play** to advance slowly. You can study a shaft, a lid, the release of a solved puzzle, wheel travel, steering or a cue. The list depends on the design. Select one part to follow it with the camera. The cross-section slider now spans that part’s bounds.

Choose **Link pose** to copy the position, viewing angle, zoom, selected part and material, and section. For example, `index.html#view-12?at=500` shows the middle of the first motion for edition 12. The position and cut depth each range from 0 to 1000. Bookmarks on a local gallery need the same gallery file. **Back to controls** resumes your previous attempt. Inspection poses never change the score, trigger sound or enter the engine.

### See the material layers

**Inspect materials** shows a section through the rest pose without requiring WebGL. Use the slider for the cutting plane. Drag the orange measuring line or use the arrow keys to move it by a millimetre. Shift moves ten millimetres. Choose a part to isolate it. Select any thickness in the list to locate that layer in the drawing. Blank intervals are air gaps between solids. Pink hatching marks overlapping bodies. **Find layers** selects a line with several distinct substrates. The list comes from intersecting the line with boxes, spheres, finite cylinders and capsules in the recipe’s original order. Cuts affect only their own body. All distances describe ideal brush geometry. Thin layers and surface colours can change when Studio samples the design.

Choose **Link this cut** and copy the displayed address to reopen the same part, orientation, depth and measuring line. For a measured wall pair the address records its sample ID. The recipient needs the same local edition in their copy of the library.

Use `index.html#layers-12` to open edition 12 at its suggested cut. Run `matterfactory check-library --sections` to compare the line calculations with independent material and colour samples on a 128-per-metre grid. It uses up to nine lines for each of six orientations on every part, including empty cells along each line. These are sample counts. Some orientations revisit the same positions. Any disagreement is retained in the output.

The same command checks fit between parts at rest. It casts parallel lines through overlapping bounding boxes along all three axes and intersects the solid intervals left by the ordered brush operations. Line spacing is at most 1/128 metre. This can locate an intersection thinner than one voxel between a pin and a sleeve. The longest interval is measured along a particular line and can differ from the thickness of the overlap. A narrow defect can still fall between sampled lines. Check the reported coordinates and keep both editions when changing a joint.

Use `index.html#view-12` to open the moving model for edition 12. The interactive drawing and its section view use the same source recipe. Neither requires a running server.

Each new recipe has additional checks when Node and Lua are available.

- The clearance report (`inspection/movement.json`) checks each part’s six-neighbour connectivity at rest. It samples 33 poses across one nominal cycle at 128 samples per metre, with a 76 sample fallback for heavy designs. Part pairs that share cells are listed. Small gaps, deliberate contacts and other phases of a multi-speed mechanism need separate inspection.
- The material report (`inspection/stock.json`) counts same-material cores in each part at 128 samples per metre. A core cell needs all six face neighbours made of the same substrate in that part. Separate surfaces cannot complete its core. Very thin pins can legitimately have none. An axis-aligned search looks for paths to the lowest occupied level across gaps up to five cells. This helps locate floating assemblies. Load transfer, fits and the strength of supports still require judgement.
- The Lua report (`inspection/controls.json`) checks movement, reach, activation, return, reset, sound calls and a second independent copy. It exercises only known controller modules with small test doubles. The compiler checks the part data independently. This path does not start Studio, open a player or run arbitrary maker code.

Toggle designs can link rotating shafts, `rock` and `sweep` arms and `reciprocate` and `stroke` followers to a shared phase. They stay aligned during coast-down. Give the followers different `phase` angles in degrees to stagger the motion. For a six-cylinder model, arrange the piston pairs at 0°, 120° and −120° and draw each at its correct initial height. The controller subtracts the starting displacement so all pistons stay exactly in their drawn positions at rest. The Lua test independently checks the displacement after each step.

The optional `parent` field links a moving part to an earlier moving carrier. The recipe uses one common rest frame. The rig applies a child’s movement, then its carrier’s transform. All volumes remain directly editable under the prefab root. See [the design contract](../matterfactory/briefs/Contract.md) for units and examples. For a level bicycle pedal, give the crank a Z ratio of 1 and each tread a child Z crank ratio of −1, with its own pivot at the spindle. The rider targets the upper face even when the axle bore leaves the centre empty.

Studio retains the native part inventory, world-space material rays, reload, dependency and second-copy checks. Recent builds also measure each joint after subtracting common vehicle translation and yaw as well as a moving parent’s contribution when present. When a same-material inclusion is fully buried, Studio can report that it wrote zero voxels. The builder records that specific failure, clears the same brush inside the same part and refills it once. It stops on a failed replacement. Only the expendable second copy is used for destructive interior measurements. Thick same-material regions are chosen independently of brush centres. The server counts the specified material removed from small boxes in those regions. Thin features may have no suitable sampling point. Earlier receipts lack these extra measurements.

On recent rides, the player looks for a steering body with two solid grips and a travel-driven pedal crank. The demo has separate upper arms and forearms. Elbows bend to keep the hands at the turning grips, and boot soles follow the upper surfaces of cylindrical or rectangular pedals. The Rider tab shows a stationary and a turning pose. A rider-fit record covers a completed mount and 48 pedal phases at nine steering settings. The 3 mm test tolerance measures alignment with the specified anchors. It cannot certify collision-free anatomy or a physical controller. Existing scenes retain their original riders.

The full guest path keeps first-visible frames, waits for visual readiness and allows at least two seconds for stills to settle. It separates keyboard and mouse from simultaneous touch movement and look, actions, reset and the alternate view. Mobile observations use browser emulation. Physical phones require a separate check. Saved screenshots and clips do not test a user’s audio output.

### Look for loose parts during motion

Run `matterfactory check-library --support` to follow each part through the extended motion samples, including the movement of its parents. Each body has its own surface grid at 128 cells per metre. The test looks for a path from each body to the floor. A connection needs two transformed surface cell centres at most six cells apart (46.875 mm). A base needs a centre at or below two cells above the floor. An enclosing box alone cannot make a connection.

Review `support` for the first pose, control state and number of affected poses for each separated body. A gap can reveal a shaft pulling out of a bearing. It can also be deliberate, such as a prize in free flight. This is a geometric check. It cannot certify load bearing, friction or untested instants. These observations stay separate from failing validation. Use `--extended` in the same command for the complementary clearance test.

### Find solid material around a bore

The centre of every cylindrical brush on a wheel can lie in the same empty axle bore. The inspector keeps those misses. If fewer than four rays hit, it also sends rays through up to four columns of the finished section. The section calculation chooses coordinates only. The saved part and a second independent copy each have to register a hit on their own native volume.

On new bakes `native/composition.json` records the quantities removed from the disposable copy. It combines the material collected at the deep sample points with a final cut through each remaining body. The check requires a positive quantity of every material predicted in each part by the independent grid. The receipt records extra materials and volume differences too. A small trim piece can have a large relative difference between grids. A positive count establishes presence somewhere in the part. The separate interior samples give localized evidence.

### Sequence a mechanism

The beacon demonstrates an opening sequence. The bolt retracts into the port shutter over the first 16% of the stroke. From 17% to 43% the shutters open. The mast extends from 44% to 78%. The signal arms can then swing clear of the cabinet. On closing, the arms fold down first. Use `matterfactory run --family beacon --count 1` to make one. The horn is a sound effect. The amber sleeve has a ceramic shell and a separate bulb inside. It casts no light.

On a spring or latch, add a `window` to a slide or swing to make it move during a chosen portion of travel. Use the same interval for parts that move together. The motion eases at each end. Omitting the window keeps the ordinary linear motion. A bolt on a moving shutter can finish its own stroke and still follow the parent. See [the recipe contract](../matterfactory/briefs/Contract.md) for units and bounds.

For bakes with a motion log, open **Build details → First movement by part**. The first step records detectable movement relative to the carrier. Times are simulation times. The independent copy in Studio runs the entire outbound and return strokes of a spring or latch, with at least 80 measurements per direction. The test compares each prescribed slide or swing with its measured pivot and rotated unit axes. It requires less than 0.1 mm of pivot error and a unit vector difference below 0.0001 at each sample. This catches late motions that a fixed one-second check could miss. It cannot rule out interference between samples.

An indexed device must reach all four detents and return to position zero. The three-wheel check then selects and turns each dial, compares all three measured marker positions after every stop, and samples the 144-step release. It checks the sound request, the reset and a separate copy. The `Stops/` record in a prefab export includes marker positions and the largest discrepancy in metres. A ride must mount and move. Rides and continuous mechanisms get 61 drive steps of 16 ms. For those modes the test measures local movement and response to input. It does not check every possible steering angle or cycle. See `native/copy-movement.json` for the raw receipt. Older builds retain their original checks.

### Fit a rider

The latest ride templates sample the saddle top and pedal tread, leave room for the operator’s arms and choose an open side to step off. They reserve a conservative walking boundary around the parked vehicle, including any sidecar. A wider obstacle can block a boarding route.

With Lua and Node present, `inspection/clearance.json` measures the demonstration rider against the vehicle. It checks both gloves on the controls at 432 riding poses, samples 72 additional poses during the action cue and follows up to five boarding paths in 33 steps each. The starting approach and the return from a dismount must be open. The receipt lists excluded approaches. It distinguishes grip contact from vehicle cells embedded inside a limb on a 128-per-metre grid. Thin surface contacts, transitions between samples, other riders and uneven terrain need separate inspection.

### Compare material volumes

On editions with full engine counts, open **Inspect materials** and expand **Compare Studio volumes**. The first column estimates volume from occupied recipe cells. The second reports material measured in the reloaded engine copy. Both are in cubic centimetres. Use **Part** to narrow the table, or keep **All parts** for the sum across the separate bodies. Moving the measurement line or the slice changes only the drawing and layer readings.

The room reconstructs these numbers from the saved removal traces, checks them against the recorded totals and withholds inconsistent readings. Native packs include the corresponding JSON in `Measurements` for each eligible edition. That file uses cubic metres and records the grid density and occupied cell counts. It excludes server coordinates. Earlier bakes can predate the material check.

### Check a hollow part

On new bakes with suitable openings, go to **Inspect materials → Inside walls measured in Studio**. Choose a cut to isolate its part and move the section to the exact measuring line. The drawing shows the width in the recipe. A second reading gives the distance between native hits. A shaft, lid or other separate part can occupy that space in the assembled prop.

With Node available the inspector chooses up to 24 opposed wall pairs per prop. Each gap must come from a cut into solid material, span at least 40 mm and have at least 20 mm of the same material behind each face. The inspector avoids edges by checking eight nearby parallel lines. It casts two rays in Studio from the middle of the opening before operating the saved copy. Each ray must hit the selected part, find the expected material and reach its predicted position within two voxel widths (15.625 mm). Matching width alone could conceal a displaced cavity.

The raw readings stay in `native/walls.json`. A section audit repeats target selection and checks the saved observations. Native packs include the measured local sections in `Sections`. Empty results, absent Node and earlier bakes provide no wall evidence. The separate destructive sample now checks each part and material combination with enough solid depth, including repeated substrates in different parts.

### Save space on new drawings

Use `matterfactory run --family tidal --indexed-drawings` or `matterfactory import design.json --indexed-drawings` to try a smaller PNG palette on each new drawing. The renderer keeps the full dimensions. Each colour channel must stay within 2.25 levels of root mean square error and 32 levels at the worst pixel on the 0–255 scale. Drawings outside either limit stay RGB. The request and manifest record the option. The drawing palette has no effect on the recipe, volumetric samples, movement, Lua code or sound files. Studio screenshots keep their original pixels.

The compiler now writes JSON object fields in a fixed order. Reloading a workshop design from a queue therefore gives the same Lua text as compiling the original. The ordered lists of parts and brushes keep their exact sequence. For older packages the source check can also reconstruct the full recipe module in the archived field order. The original delivery checksums still apply.

## What comes out

Each successful compilation includes `recipe.zip`. Its `Use.md` is the integration guide for that exact edition. The package carries an editable design, a file manifest, install script, Lua brush construction, interaction, motion, sound, rig and replaceable demonstration player, plus a cue, click and mechanism loop. Sound effects are synthesized locally. No music, model weights, provider logs or account data are needed to open a recipe.

A server-checked `object.zip` carries a native `.aePrefab`, editable `.am` volumes, Lua, sounds and paired `.zma` metadata. Preserve the Montage-relative paths. In a clean matching project, insert the prefab and find the **MF Rig** script on its root. Wait for `rig:bind()`, send press and release via `rig:interact("use", down, playerX, playerZ)` and call `rig:drive(dt, throttle, steering, heading, boundary)` each server tick. The host supplies its own controls, camera, rider, ownership and permission checks. See [the operating guide](../matterfactory/briefs/Use.md) for all arguments.

A player-checked `play.zip` includes the separate demonstration scene. Start near the prop, move with WASD, turn with the mouse, use E, sound the cue with J, change views with O and reset with R. Hold E for a spring. For a ride, mount, use W to accelerate, A or D to steer and Space or S to brake. Stop before dismounting. On touch use the stick, drag to look and press the labelled actions. The demo has a single operator and a flat bounded track. Vehicles use kinematic motion. World collision, terrain following and multiplayer authority belong to the game integrating the prefab.

## How MatterBench guides the next job

`matterfactory workflow` prints the current recommendation, tested build, installed target and workflow digest. Add `--json` for the individual observations, other outcomes, votes, branch and content hashes. The factory reads local study records in [the evidence directory](../website/bench/data) or their packaged snapshot. Refresh those reviewed inputs to change the evidence. There is no network leaderboard or silent update of engine binaries.

Before each dispatch, the selector groups observations by model, harness, reasoning effort, engine build and revision. It ranks the number of comparable world briefs first, then the fraction of verified checks and build version. Missing checklists stay in the receipt. The guide comparison and the judges’ exterior and interior preferences are shown separately. The director uses the selected guide strategy, a versioned [object contract](../matterfactory/briefs/Contract.md), [creative direction](../matterfactory/briefs/Director.md) and [mobile and native requirements](../matterfactory/briefs/Requirements.md).

The recommendation is a heuristic. A model that completes three world briefs may still make weak interiors. The guide study and host builds can differ. The exact combined workflow has its own version and receives its own checks. A newly leading unrecognized model, harness, engine condition or changed digest stops new hosted launches until reviewed. The workshop continues to identify itself as procedural. Imported designs have separate provenance.

## Command line

```sh
matterfactory workflow
matterfactory run --family roadster
matterfactory run --family tidal --indexed-drawings
matterfactory run --count 3
matterfactory run --continuous
matterfactory list
matterfactory check-library
matterfactory check-library --replay
matterfactory check-library --replay --sections --extended --support
matterfactory show 1
matterfactory verify 1
matterfactory review 1 keep --note "Keep this wheel and saddle spacing."
matterfactory review 1 revise --palette Lagoon --cue horn
matterfactory import /path/to/design.json
matterfactory import /path/to/revision.json --parent 1
matterfactory bake-library --dry-run --limit 8
matterfactory gallery
matterfactory export ~/MatterFactory/First-collection.zip
matterfactory export ~/MatterFactory/Selected.zip --kept-only
matterfactory export ~/MatterFactory/Current.zip --latest-only
matterfactory export ~/MatterFactory/Recipes.zip --latest-only --compact
matterfactory export ~/MatterFactory/Objects.zip --prefabs
matterfactory export ~/MatterFactory/Approved.zip --prefabs --latest-only --kept-only
```

Use `--prefabs` for a single project tree containing the eligible native objects. Unpack it and open `index.html` for an illustrated list and the Lua integration calls. Copy the contents of `Montage` into a clean project on the matching build. Keep each `.zma` sidecar and folder path intact. Stop if anything would be overwritten. The exporter checks dependency identifiers and paths across the entire pack. `Recipes` holds the editable input designs. The host game supplies players, camera, inputs, ownership and world collisions. Demo scenes stay in their individual downloads.

The default export takes the strongest completed delivery of each distinct recipe, preferring a player check, then a server check, then the newest attempt at a given level. Add `--latest-only` to omit superseded editions. If a replacement is still awaiting its first successful bake, that design may be absent from a current-only prefab pack. A separate `--compact` export includes unbaked recipes.

Use `--compact` for a portable recipe shelf. Unpack it and open `index.html`. The 3D viewer still lets you turn, operate and slice each design. The small drawings come from the brush data. Large proof images, native prefabs, playable scenes and recordings stay in the full library. Each inner ZIP keeps the original installation Lua, design, sounds and guide byte for byte. Its smaller manifest gives the file hashes and the original archive hash. The integration guide describes the full edition, including the files available after a bake.

Use `check-library` to check the latest branch of each design against its delivery hashes, recorded controller steps, clearance and material reports. Contacts have a separate list because a bell striker or a moving belt can touch another part on purpose. The command reports missing observations, unconnected or thin parts and changed files. `--replay` exercises the trusted archived Lua controllers again without launching a model or Studio. Rider counts refer to the recorded fitting checks. The command leaves the originals untouched.

Add `--extended` for more samples between the regular poses. Rides combine wheel travel, pedal positions and steering angles. Selectors visit the four stops. Linked shafts are followed across a common period of up to 16 crank turns when possible. Longer cycles are sampled over a bounded interval and marked nonperiodic in the report. The output includes the input state for each peak contact and a check for motion below the floor. Treat those observations as leads for inspection. Loads, friction, flex and tooth forces require separate testing.

Continuous mode runs in the foreground and pauses at its review limit. By default the CLI allows eight more unreviewed designs than are already waiting. `--review-limit` sets an absolute queue limit. The room lets you select additional review slots for each session. A finite batch stops at the limit and releases its unused permission. A failed hosted attempt stops subsequent waves. An already authorized parallel group can finish. Missing dependencies and timeouts are retained.

The following operations require separate facilities. Read the workflow first. Replace the digest with the exact one you reviewed before authorizing a hosted batch. Use a fresh project or a separate owner-only library for experiments.

```sh
matterfactory brief "Make an original mechanical seed sorting machine with a transparent view through its open back."
matterfactory run --hosted-sessions 2 --workers 2 --policy REVIEWED_DIGEST
matterfactory bake-library --kept-only --limit 8
matterfactory bake-library --players --limit 3
matterfactory bake 1 --prefab-only
matterfactory bake 1
matterfactory play 3 --check
matterfactory play 3
```

The library bake command selects successful current recipes with no matching completed bake. Kept recipes go first, newest within each group. The latest decision about that recipe carries over when selecting a server-built copy for player checks. Passed recipes and designs marked for revision stay out of this batch. The default builds a prefab only. Use `--players` for full builds including player tests. A dry run lists the selected IDs and disk requirement. A failure ends the batch. No other jobs are queued and no model sessions are used. Single-item `bake` defaults to full checks.

- **Hosted creation** uses a signed-in ChatGPT subscription, the pinned Codex CLI, a verified SDK guide and a disposable project outside the repository. The CLI and SDK adapter paths are operator-specific. Each isolated creator gets only its instructions, kit and any one assigned revision. Only validated JSON crosses into compilation. The cap is 25 sessions per explicit batch and at most three simultaneous creators for recipe-only work. The workflow never launches an open-weight model.
- **Native baking** requires the private MatterBench M0 installation, its pinned network-isolated Docker Studio image and starter. Full player checks also need the matching official WASM player and Playwright Chromium. These components are optional and absent from a public clone. Full runs reserve more than 5 GB of free storage at startup. A server-only prefab bake requires more than 3 GB and cannot open a guest. One Studio session runs at a time.
- **Storage** defaults to `~/MatterFactory` with owner-only permissions. Supply `matterfactory --home /private/folder …` to choose another library. Its SQLite ledger records attempts and review history. `items/000001` is the first attempt. Do not edit an archived attempt. Import changes as a new recipe.
- **Portability** uses a new ZIP filename and includes one complete delivery per design, preferring a player-checked edition. Extract the whole ZIP and open `index.html`. The catalog lists relative media paths and the checksums cover the included files. Export omits private notes, queue, failed attempts, creator transcripts and the editor working directory. Review content and distribution rights separately before sharing.

## Verify the implementation

Combine `--sections` and `--extended` on `check-library` to revisit the peak pose of each moving pair with a shared measurement axis. The check intersects the exact spans of the transformed brush solids on lines at most 1/1,024 metre apart. The report retains the original grid contacts and identifies unsupported axes and exhausted sampling budgets. A positive overlap includes one world point in the assembly frame and the two brush numbers. Thin features and contacts between sampled poses can be missed.

Run `python -IB scripts/check_matterfactory.py` after installing Playwright’s headless Chromium. It creates three temporary recipes and checks the selection links, arrow navigation, cutaway and 3D controls at desktop and both phone sizes. These are browser checks of the review room.

Run `pytest -q tests/test_matterfactory.py` with the project environment active. Tests use synthetic creators and offline records. Lua and Node enable optional execution checks for the state machine, occupied material samples and drawing surfaces. Repository tests never require paid creation, personal credentials or a Studio session.
