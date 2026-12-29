"""Small line icons. Each is paired with an accessible text label."""

PATHS = {
    "unavailable": '<path d="M4 3l16 18M5 5L3 6v11l9 5 5-3m3-2 1-.5V6L12 2 9 3.5M3 6l9 5 1-.5m3-1.6L21 6m-9 5v11"/>',
    "model": '<rect x="5" y="5" width="14" height="14" rx="3"/><rect x="9" y="9" width="6" height="6" rx=".7"/><path d="M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3"/>',
    "harness": '<path d="m7 6-5 6 5 6m10-12 5 6-5 6m-3-15-4 18"/>',
    "platform": '<path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10"/>',
    "effort": '<path d="M3.3 18a10 10 0 1 1 17.4 0M12 14l5-6M5 10l1.5 1M9 6l.5 1.5M19 13h-1"/><circle cx="12" cy="14" r="1.5"/>',
    "instructions": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 12h8m-8 4h6"/>',
    "download": '<path d="M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
    "method": '<path d="M12 6C8.5 3.4 5 3.4 2 4.5v14C5 17 9 17.5 12 20c3-2.5 7-3 10-1.5v-14C19 3.4 15.5 3.4 12 6Zm0 0v14"/>',
    "expand": '<path d="M8.5 4H4v4.5M15.5 4H20v4.5m0 7V20h-4.5m-7 0H4v-4.5"/>',
    "play": '<path fill="currentColor" stroke="none" d="M5 4a1.5 1.5 0 0 1 2.26-1.3l13.5 8a1.5 1.5 0 0 1 0 2.6l-13.5 8A1.5 1.5 0 0 1 5 20Z"/>',
    "pause": '<path stroke-width="4" d="M7.5 5v14m9-14v14"/>',
    "reset": '<path d="M3.5 11a8.6 8.6 0 1 1 2.2 7M3.5 4.5V11H10"/>',
    "swap": '<path d="M4 8h16l-4-4M20 16H4l4 4"/>',
    "check": '<path d="m5 12 4 4L19 6"/>',
    "close": '<path d="m6 6 12 12M18 6 6 18"/>',
    "more": '<path d="m6 9 6 6 6-6"/>',
    "arrow": '<path d="M5 12h14m-6-6 6 6-6 6"/>',
    "next": '<path d="m9 6 6 6-6 6"/>',
    "lock": '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 5v2"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.1"/>',
    "copy": '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 5V3H4v12h1"/>',
    "front": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 4v16"/>',
    "profile": '<path d="m4 6 11-3 5 2v14l-5 2-11-3zM15 3v18"/>',
    "plot": '<path d="M2 13h5l3-9 4 16 3-10 2 3h3"/>',
    "scale": '<path d="M3 8h18v9H3zM7 8v4m5-4v3m5-3v4"/>',
}


def icon(key, size=18):
    return (
        f'<svg class="icon i-{key}" aria-hidden="true" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        f"{PATHS[key]}</svg>"
    )
