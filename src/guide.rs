//! The scene designer's cheat sheet: printed by `pixoo scene guide` and sent
//! to MCP clients as server instructions, so a person and a model read the
//! same rules.

pub const SCENE_GUIDE: &str = r##"PIXOO SCENES (pixoo-scene/v1) — the panel is 64×64 LEDs; x grows right, y grows down, (0,0) top-left.
A scene is JSON: {"schema":"pixoo-scene/v1","background":"#101018" | {"gradient":["#top","#bottom"]},
 "frames":1-60 (default 16 if anything moves, else 1),"speed_ms":20-10000 (default 100),
 "layers":[…drawn in order, bottom first…],"finish":{"palette":"cozy"} (optional whole-scene colour pass),
 "device_text":[…panel-drawn live items…]}
Layer types (every layer: "x","y","w","h" box — w/h default to the rest of the panel; "opacity" 0-1; "blend" normal|add|multiply|screen):
- image: {"type":"image","src":path|URL|data-URI (picture, GIF or video),"style":photo|pixel|retro|cartoon,"fit":cover|contain|stretch,
  "focus":[0.5,0.3] crop anchor,"colors":2-256 or 0,"palette":retro16|handheld|cozy|frost|mono|neon,"dither":none|ordered|diffuse,
  "saturation","contrast","brightness" (1=same),"outline":0-1,"rate":playback speed,"start":video seconds}
- text: {"type":"text","text":"…","font":small(5×7, ~10 chars/line)|tiny(3×5 caps, ~15 chars),"scale":1-8,"color","outline","shadow",
  "align":left|center|right (within w),"wrap":true,"scroll":true (marquee across the box over the loop)}
  Placeholders: {time} {time12} {ampm} {hh} {mm} {date}=Dec 7 {date_iso} {weekday}=Sun {weekday_long} {day} {month} {month_long} {year};
  feeds and templates add their own ({title} {artist} {value}…). A scene with a time placeholder is "live": it is redrawn each minute
  while the daemon runs it as the ambient scene; otherwise it is frozen at send time.
- effect: {"type":"effect","effect":fire|embers|snow|rain|confetti|stars|lights|flicker|equalizer|plasma|matrix, box, "colors":[…],
  "count","intensity" 0-1,"speed" whole cycles per loop,"seed"; lights: "from":[x,y],"to":[x,y],"sag"; flicker: "radius" for a round glow}
  Effects loop seamlessly. flicker/embers default to blend add (light).
- rect {"color","fill":true} · line {"from":[x,y],"to":[x,y],"color"} · circle {"x","y" centre,"r","color","fill"}
- pattern: {"type":"pattern","pattern":bricks|planks|stripes|checker|dots,"colors":[main,accent],"cell":px}
- sprite: {"type":"sprite","x","y","rows":["..rr..",".rrrr."],"legend":{"r":"#c0282d"},"scale":1} — '.' or ' ' is transparent.
  "to":[x,y] moves it there evenly over the loop (start off-panel, e.g. x -10 to 66, for a runner);
  "poses":[[rows…],…] alternate drawings shown in turn, one per frame (a walk cycle).
- "music_layers": [layers…] at the scene's top level are drawn on top only while music plays:
  a music feed in mode `ambient` adds them to the ambient scene (the fireplace has notes beside the date).
  `pixoo preview SRC --music` shows them.
device_text items (drawn by the panel itself; they stay current with no computer on, so prefer them for clocks):
 {"kind":clock (11:05)|clock_seconds|year|day|month (12)|month_name (DEC)|month_day (DEC-7)|date (7-DEC-2026)|weekday (MON)|weekday_long (MONDAY)
 |temperature|high|low|weather (Cloudy)|text,"x","y","w","h","color","align","text",
 "font": 2 small (default) | 4 small thin | 18 small compact | 22 large bold ~11px (clocks) | 32 tall thin ~10px | 52 medium ~9px — other ids draw nothing}.
 Leave "h" out: it defaults to the font's height, and a shorter box clips or hides the text.
 Previews approximate them with the built-in font.
Upload cost: each 64×64 frame takes ~1.4 s to reach the panel. Frames built from 2×2 or 4×4 blocks go up at 32/16 px (~2-30× faster).
 Keep animations to 8-20 frames; a still picture is one frame.
Colours: #rgb, #rrggbb, or names (white black red green blue yellow orange purple pink cyan gold warm cream gray navy night brown pine crimson).
Workflow: start from a template (fireplace, clock, snowfall, now-playing, now-playing-gif, notification, status, or one of the
 built-in designs such as autumn or tropical-beach and its art version tropical-beach-art: `pixoo scene templates`), preview it
(a PNG contact sheet with a coordinate grid shows placement), adjust coordinates, then show it. Showing runs a check that
refuses a thing floating 1-4 px above the ground under it, text cut off, painted over or under 2:1 contrast, and the
panel's clock touching a drawing; preview lists the same findings. Keep text inside 64 px:
small font scale 1 ≈ 6 px per character; scale 2 doubles it; a 5-character clock at scale 2 is ~50 px wide."##;
