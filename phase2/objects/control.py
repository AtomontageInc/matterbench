"""Rerun the authored, unscored examples with an offline browser."""

from pathlib import Path
import tempfile
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import observe
from briefs import GATE

CHANGED = [
    ["west", "box", "#38404a", -1.5, 0.5, 0, 0.14, 1, 0.14],
    ["east", "box", "#38404a", 1.5, 0.5, 0, 0.14, 1, 0.14],
    ["bar", "box", "#ed3535", 0, 0.83, 0.13, 3.2, 0.18, 0.12],
    ["beacon", "sphere", "#ff9900", 0, 1.02, 0.13, 0.1],
]
BOLLARD = [
    ["base", "cylinder", "#353b43", 0, 0.05, 0, 0.30, 0.30, 0.10],
    ["shaft", "cylinder", "#f3c21b", 0, 0.50, 0, 0.12, 0.12, 0.80],
    ["trim", "cylinder", "#efefef", 0, 0.48, 0, 0.122, 0.122, 0.09],
    ["cap", "cylinder", "#202731", 0, 0.95, 0, 0.15, 0.15, 0.10],
] + [
    [f"bolt{i}", "cylinder", "#cbd0d7", x, 0.115, z, 0.021, 0.021, 0.03]
    for i, (x, z) in enumerate(((-0.14, -0.14), (0.14, -0.14), (-0.14, 0.14), (0.14, 0.14)))
]
BENCH = (
    [
        [f"leg{i}", "box", "#27303e", x, 0.22, z, 0.07, 0.44, 0.07]
        for i, (x, z) in enumerate(((-0.74, -0.17), (0.74, -0.17), (-0.74, 0.17), (0.74, 0.17)))
    ]
    + [
        [f"board{i}", "box", "#b86f42", 0, 0.47, z, 1.8, 0.06, 0.15]
        for i, z in enumerate((-0.175, 0, 0.175))
    ]
    + [
        ["back", "box", "#b1724a", 0, 0.90, -0.21, 1.8, 0.2, 0.04],
        ["post1", "box", "#353d43", -0.75, 0.65, -0.25, 0.04, 0.45, 0.05],
        ["post2", "box", "#353d43", 0.75, 0.65, -0.25, 0.04, 0.45, 0.05],
        ["left", "box", "#353d43", -0.8, 0.70, 0, 0.055, 0.05, 0.46],
        ["right", "box", "#353d43", 0.8, 0.70, 0, 0.055, 0.05, 0.46],
    ]
)
PHOTO = [
    ["base", "box", "#ff6204", 0, 0.016, 0, 0.68, 0.032, 0.68],
    ["tube", "cylinder", "#ff6204", 0, 0.506, 0, 0.084, 0.257, 0.948],
    ["rim", "ring", "#ff6308", 0, 0.98, 0, 0.067, 0.02],
]


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        try:
            for i, (family, parts, desired) in enumerate(
                [
                    ("changes", GATE, "unchanged"),
                    ("changes", CHANGED, "applied"),
                    ("object", BOLLARD, True),
                    ("iteration", BENCH, True),
                    ("photo", PHOTO, True),
                ]
            ):
                folder = Path(tmp) / str(i)
                folder.mkdir()
                result = observe.inspect(browser, folder, family, 3 if family == "iteration" else 1, parts)
                print(family, result, flush=True)
                if family == "photo":
                    print(observe.read(folder / "silhouette.json"), flush=True)
                assert all(result["controls"].values())
                assert set(result["checks"].values()) == {desired}
        finally:
            browser.close()


if __name__ == "__main__":
    main()
