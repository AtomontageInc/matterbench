# MatterLibrary community service

The Worker checks publication status before serving the gallery records, media, recipe catalogs, downloads, community requests or read-only Git. One SQLite-backed Durable Object holds account sessions, ratings, comments, fork ownership, admin changes, edit history and pending purchase receipts. No model or native editor runs here.

## Reviewed public releases

Prepare the ordinary [Library export](../../docs/MATTERFACTORY.md#build-matterlibrary) and pass a reviewed JSON file to `--publications`. Key it by the current numeric asset ID as a string. Each value has exactly seven fields.

| Field | Meaning |
| --- | --- |
| `maker`, `publisher` | Virtual Matter handles without @ |
| `origin` | Original workshop event ID, a number |
| `title` | Exact public title |
| `publishedAt`, `sourceAt` | UTC publication timestamps, whole seconds and trailing Z |
| `sha256` | Digest of the exact source ZIP |

The manifest stays outside the public directory. The builder requires coverage of the entire release and a matching digest for every item. Reviewed catalog IDs run from 1 through 1,000,000. Account remixes start at 1,000,001. Existing IDs and approved archives are immutable. Retain the root release when introducing a new edition. A missing or replaced package disables dependent remixes until its exact source is restored.

Each reviewed release gets a Git bundle, a record of measured changes, and five allowlisted Git files under `/git/ID.git/`. These are a single ref, HEAD, the pack list, one pack and its index. All content is exported from a fresh repository that never held unreleased data. No repository configuration, user identity files, workbench, credentials, hooks, reflogs or server-side write route ship with the clone. The smart HTTP responder advertises just the approved release and returns its existing complete pack. A normal clone requires two Worker requests. It never accepts a push or runs a server-side Git process. The static files provide compatibility for clients that request plain HTTP discovery.

## Account and content boundaries

* The public archive uses an explicit, reviewed maker and publisher. The maker linked under a listing filters the collection. Models and production tools are recorded separately.
* Sign-in uses the Virtual Matter device flow. A fresh approved identity and the platform’s current account profile are required. The session cookie is HTTP-only, secure and same-site. Maker sessions expire after an hour. Admin sessions last at most 15 minutes and are capped at the lifetime reported by the identity provider. The Worker stores a digest of its random token. It never saves Virtual Matter access or refresh tokens.
* Every browser mutation requires same-origin JSON. Public readers can view reviews and attribution. A maker can set one 0–5 rating per asset or clear it. Comments are plain text. Authors and verified moderators can remove comments.
* A maker may create a revocable comment-only key lasting up to 24 hours. An agent uses the key as a bearer token without cookies. Never send an agent the maker session. Feedback is rate-limited per account and marked with the maker handle and agent label.
* A maker confirms public fork attribution before copying. The reservation pins the direct parent revision, maker, root release and settings. The title, edits and source remain private until publication. Public diffs on first publication compare against the fork point. A public diff that touches a closed or paid edition exposes field names only, even after the maker reopens it. The owner sees individual draft changes. The history view follows the full family. Git follows eligible releases on the selected branch and includes the two root releases. Earlier drafts, protected parent sources and sibling branches stay out of the bundle. To avoid silently rewriting history, an oversized export fails explicitly at more than 1,024 eligible revisions or 8 MiB of compressed additional objects. The timeline and current ZIP remain available under the usual access rules.
* Published free and optional-tip remixes have a read-only `/git/ID.git` remote. Both reference discovery and pack delivery request anonymous access, even if a Git client supplies credentials. The Worker rechecks which revisions are public before reusing a generated bundle. Closing or gating a recipe disables its public Git remote. Its owner still has the authenticated Git download. Local edits and pushes to a maker’s personal repository stay outside the Library.
* Editing uses bounded settings from the approved original. Source previews and measurements refer to the original until a new bake is checked. No uploaded scripts are executed. Remix generation rebuilds Lua and metadata from the verified ZIP. An owner may keep a local checkout or push it to a host they choose. Prior downloads cannot be recalled.
* Credit offers require a further device approval by the same buyer. A server-held one-use checkout code identifies fixed terms to the platform. Only the platform commits balances and returns receipts. Receipt recovery can finish a paid copy after an interrupted request. Keep the buyer, seller, raw codes, session cookies and ledger details out of the public tree.

## Library administration

Sign in with a Virtual Matter account whose verified profile has `is_admin === true`. The gallery shows **Select** and **Trash** beside the account name. Select cards, extend a range with Shift, or select all matches across pages. Search and maker filters preserve the selection and show any count outside the filter. Review the exact list before applying a tag, removing a tag, or deleting assets. Trash supports search and bulk restore.

* Only the authenticated browser session can call `/community/admin` and its child routes. Agent keys are limited to comments. A fresh non-admin sign-in for a subject revokes its earlier privileged sessions.
* The preview binds the action to the exact IDs, versions, tag and dependent publications. The server verifies the session again, checks for intervening changes and commits the selection in one SQLite transaction. Repeating the same request ID returns the previous result. The action and per-asset change records retain the editor and time.
* Deletion removes public access, including prior events, any exclusive media, both catalog versions, downloads and Git. Restoring a parent restores access to dependent editions unless those were independently removed. Ratings and comments survive. Private drafts are excluded from admin selection. Past downloads and external clones remain with their recipients.
* Listing changes preserve the verified maker, publisher and publication dates. Changes to a title, suggested density or existing source text also publish a new ZIP and Git commit. The editor accepts one existing Lua, Markdown, prefab or texture descriptor per revision, up to 512 KiB. It never executes that code. Inspect and test the source separately. The original measurements and screenshots still describe the initial bake.
* Each reviewed root includes an internal `released/ID.json` map of Git objects. The Worker uses that map to reuse original binary assets. The release builder creates it from the verified Git tree. This path is excluded from public routes. Keep the exact original ZIP and Git bundle when redeploying. Protect the original storage namespace and the worker-first rule during rollback too. A static-only rollback would republish hidden assets.
* A published account remix retains its maker and financial terms when an admin edits the allowed settings. Previously created remixes stay pinned to their source release. Use Git to build from a corrected root until the account remix builder supports that edition.

## Build and verification

Run the following commands in this directory with Node 22.13 or later.

```sh
npm ci --ignore-scripts
npm test
```

The tests use disposable SQLite data and simulated identities and balances. The Python suite checks Git cloning and source equivalence without a network service beyond loopback.

For deployment, point the existing Library Worker at `index.mjs`, bind the checked static release as `ASSETS`, set `assets.run_worker_first` to `true` for the whole site, and bind the SQLite class `LibraryCommunity` as `COMMUNITY`. Preserve the existing namespace and migration chain across releases. Keep deployment credentials and customer records outside the repository.

`REMIXES=enabled` allows account forks and edits. `CREDIT_GRANTS=enabled` allows paid checkouts only with the matching reviewed platform endpoints. Both switches default to off. Access to the approved public root downloads is independent of those switches. The public catalog and clone URLs must never include a maker's protected source.

## Curated originals

A native release names its maker and publisher in the package and reviewed publication manifest. The Worker reads the complete v2 catalog. A verified maker sees their originals in the account panel. On first authenticated access the Library binds that canonical handle to the verified Virtual Matter subject. The association persists independently of short-lived sessions. Public responses omit the subject identifier. A replacement account with a reused handle cannot inherit the originals.

The original curated release is immutable. An admin can publish a correction on top of it. Replacing binary models, media or sound requires a reviewed release. Native kits remain public downloads with account forks closed. Their binaries and per-project metadata need different editing support from a recipe with a small settings table. The switches for source remixes and credit grants have no effect on that restriction.
