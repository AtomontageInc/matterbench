# Additional Aldersee screenshots from request seven

The first export collected images in the main review folders and individual files named in the checks. It missed 21 images in nested player folders. The input logs already contained their SHA-256 digests.

The five additional two-player screenshots are in [player one](hunt/player-1) and [player two](hunt/player-2). The other 16 cover the one-phone test in [portrait](pass-portrait-b/player-1) and [landscape](pass-landscape-b/player-1). They came from the original observations. We added no inputs, selected no replacement frames and kept the [recorded review](../../results/e05/07/three/result.json) unchanged.

Run `python3 -I phase2/audit_twins.py` from the repository root. It compares all 21 files with the original event logs. It also checks the event logs against the hashes in the scored review. A missing file, a changed log or a frame already included in the original review stops the check.
