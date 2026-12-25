"""A photo Reel (the PhotoReel template): six photos and one voice file become a fast vertical video.

  <cutout python> -I photoreel.py prepare --photos faces/ --cut faces/cut/ --names talking,surprised,worried,smiling,pointing,laughing
                                          --freeze pointing --to <remotion project>/public/photoreel
  <speech python> -I photoreel.py build spec.json --assets <remotion project>/public/photoreel --out photoreel-props.json
                                          [--audio audio.m4a] [--voice voice.m4a] [--transcripts transcript]

"prepare" takes the photos and their cut-outs (cutout.py; same file names, in the order of --names) and makes the stickers: heads the
same size and in the same place, so changing expression doesn't jump, with the white outline drawn in. --freeze is the photo used for the
freeze: its wall is carried on upwards to fill a vertical picture.

"build" finds each scene's words in the voice, shortens the pauses, evens out the volume of each phrase (generated voices often start
quiet), and writes the props, the voice and the voice with soft sound effects. The captions show the script's own words.

spec.json:

  {"voice": "voice.mp3", "language": "es", "name": "SOFÍA", "handle": "@sofia", "accent": "#ff4f8b", "font": "fonts/Brand-Black.ttf",
   "scenes": [
     {"kind": "hook", "says": "Espera, este vídeo no lo he grabado.", "title": "¡ESPERA!", "until": "este", "cross": "no",
      "faces": ["surprised", {"face": "talking", "say": "este"}, {"face": "worried", "say": "no"}]},
     {"kind": "photos", "says": "Son solo seis fotos mías, y mi voz.", "voice": "mi voz"},
     {"kind": "freeze", "says": "Puedo congelarme y presentarme.", "after": "congelarme"},
     {"kind": "globe", "says": "Y hasta dar la vuelta al mundo.", "faces": ["smiling", {"face": "laughing", "say": "mundo"}]},
     {"kind": "chat", "says": "Todo esto lo he hecho escribiéndole a Claude.", "message": "Hazme un Reel con mis 6 fotos y mi voz",
      "reply": "¡Listo! ✓", "faces": ["talking", {"face": "smiling", "say": "Claude"}]},
     {"kind": "cta", "says": "Comenta SKILL, y te lo mando.", "lines": ["COMENTA", "SKILL", "y te lo mando"],
      "faces": ["pointing", {"face": "laughing", "say": "te lo"}]}]}

`says` is the script of the scene, in the order it is spoken; any of the kinds, in any order, more than once if you like. A `say`, `until`,
`cross`, `voice` or `after` is a word or phrase of that scene. "hook": `title` in huge letters until the word `until`, then an `icon`
(an emoji, or a product: see "pile"; a drawn camera when left out) crossed out at `cross` (`"cross": false`: not crossed out). "\\n" in
`title` starts a second line. "photos": every photo drops in, and the sound waves appear at `voice`.
"freeze": the picture stops after the word `after`, then `name` and `handle` slam in; three words or more after it are captioned. "globe": the presenter flies a small plane round a
turning globe (`"hold"`: seconds after the words, 2). "chat": the request typed, and the answer
(`"who"`: the name on the window, Claude). "cta": three lines, the middle one big, and a `handle` over them if you give it one.

With a paper doll (paperdoll.py, run after prepare with the same --to) there are more kinds; in their `faces`, "pose" picks the body:

     {"kind": "walk", "says": "...", "title": "optional", "at": "word", "faces": ["smiling", {"face": "talking", "pose": "point", "say": "word"}]},
     {"kind": "drive", "says": "...", "signs": [{"text": "SIN CORTAR", "say": "word"}, {"text": "SIN PROGRAMA", "say": "word"}],
      "brake": "word", "stop": "¡FRENA!", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "lift", "says": "...", "close": "word", "sign": "PLANTA -3", "shout": "¡AYUDA!", "faces": ["talking", {"face": "worried", "say": "word"}]},
     {"kind": "carpet", "says": "...", "title": "3K", "at": "word", "faces": ["smiling", {"face": "laughing", "say": "word"}]}

"walk": the doll walks in and then acts; `"follow": {"big": "SÍGUEME", "small": "y no te pierdas nada", "handle": "@sofia"}` ends the video
with that in letters after the last word (with `"hold": 2.5`). "drive": each sign is beside the car at its word (the first ones pass; about 0.8 s apart); at `brake` the car
stops, with `stop` in a burst. "lift": the doors close from the word `close`; `sign` is over them, `shout` comes from inside. "carpet": it walks
in, waves to the flashes, and `title` lands at `at`. `stop`, `sign`, `shout`, `brake` and the walk's `title` can be left out.

     {"kind": "tears", "says": "...", "cry": "word", "faces": ["talking", {"face": "worried", "say": "word"}]},
     {"kind": "pile", "says": "...", "start": "word", "items": ["SKILL", "¡YO!", "heart", "envelope"], "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "folders", "says": "...", "folders": [{"text": "GRABACIONES", "say": "word", "items": ["clip", "clip"]}, {"text": "EXPORTADOS", "say": "word",
      "items": ["reel"], "out": true}], "faces": ["talking", {"face": "smiling", "say": "word"}]},
     {"kind": "vanity", "says": "...", "points": [{"text": "ME GUSTA", "say": "word", "item": "cream", "mark": "yes"}, {"text": "NO ME GUSTA", "say": "word", "item": "serum", "mark": "no"}],
      "faces": ["talking", {"face": "smiling", "say": "word"}]},
     {"kind": "game", "says": "...", "obstacles": [{"text": "EL GUION", "say": "word"}, {"text": "LA LUZ", "say": "word"}], "title": "¡NIVEL SUPERADO!", "at": "word",
      "faces": ["smiling", {"face": "laughing", "say": "word"}]},
     {"kind": "change", "says": "...", "at": "word", "before": {"outfit": "work", "label": "EN LA REUNIÓN"}, "after": {"label": "EN CASA"},
      "faces": ["talking", {"face": "laughing", "say": "word"}]}

"tears": from `cry` it cries fountains, the water rises and it floats in a rubber ring. "pile": from `start`, messages, hearts and envelopes
fall on it up to the eyes; `items` can also be beauty products: "lipstick", "cream", "perfume", "serum", "polish", "spf", "mascara", "blush", "micellar" (water), "cotton" (pads), or video files, when they are
written like one ("final_v2.mp4"). With `sweep`, a big manual lands at that word and throws it all away (`book`: the word on its cover, SKILL).
"folders": two to four folders on a desk; at its word (`say`) each one opens and up to four `items` drop in: "clip" (a raw recording), "photo",
"logo", "reel" (a finished video), a product, or a short text; {"item": "logo", "say": "word"} waits for its word. With `"out": true` they jump out.
"vanity": it sits at a
dressing table with a lit mirror, and at each of the `points` one of those products jumps up with its text and a `mark` (yes, no or ask). "game": it jumps over each obstacle at its word (1 s or more apart) and wins a coin; `title` ends the level at `at`.
"change": it spins at `at` into the other clothes. An "outfit" is one added with `paperdoll.py --outfit`; without it, the first clothes. Any
doll scene takes "outfit".

     {"kind": "bed", "says": "...", "alarm": true, "title": "GRWM", "faces": ["surprised", {"face": "smiling", "say": "word"}]},
     {"kind": "bed", "says": "...", "off": "word", "follow": {"big": "¡SÍGUEME!", "handle": "@sofia"}, "hold": 3, "faces": ["smiling"]},
     {"kind": "walk", "says": "...", "place": "street", "shop": "SÚPER", "snow": true, "faces": ["smiling"]}

"bed": a bedroom. With `alarm` it pops up from under the duvet while the clock rings; with `off` it is night, and after that word the lamp goes
out, it slides down and a sleep mask covers its eyes (`"night": true`: night, with the lamp on). `follow` is written after the last word. The walk's `place`: "home" (a desk with a laptop) or
"street" (a shop with the name in `shop`). In any doll scene, {"face": "smiling", "say": "word", "look": "dress"} wears the face of another
outfit from that word, for example with its makeup.

Everyday life:

     {"kind": "shower", "outfit": "robe", "says": "...", "out": "word", "title": "PERSONA NUEVA", "faces": ["laughing", "smiling"]},
     {"kind": "call", "outfit": "work", "legs": "home", "says": "...", "open": "word", "title": "DE CINTURA PARA ABAJO", "faces": ["smiling"]},
     {"kind": "fitting", "says": "...", "title": "optional", "looks": [{"outfit": "work", "say": "word", "score": "6"}, {"outfit": "dress", "say": "word", "score": "10"}],
      "faces": ["worried", {"face": "laughing", "say": "word"}]},
     {"kind": "shop", "says": "...", "items": [{"item": "serum", "say": "word", "price": 24}, {"item": "cream", "say": "word", "price": 31}], "at": "word",
      "shout": "¡UPS!", "label": "TOTAL", "currency": "€", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "unboxing", "says": "...", "open": "word", "items": ["cream", {"item": "serum", "text": "SÉRUM", "say": "word"}], "title": "optional", "faces": ["surprised"]},
     {"kind": "split", "says": "...", "at": "word", "before": {"label": "ANTES"}, "after": {"look": "dress", "label": "DESPUÉS"}, "faces": ["smiling"]},
     {"kind": "coffee", "outfit": "home", "says": "...", "wake": "word", "title": "¡BUENOS DÍAS!", "faces": ["worried", {"face": "laughing", "say": "word"}]},
     {"kind": "treadmill", "outfit": "sport", "says": "...", "points": [{"text": "AGUA", "say": "word"}], "at": "word", "title": "¡HECHO!", "faces": ["smiling"]},
     {"kind": "dinner", "outfit": "dress", "says": "...", "bill": "word", "label": "LA CUENTA", "total": "87 €", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "sofa", "outfit": "home", "says": "...", "start": "22:00", "late": "word", "end": "02:00", "shout": "¡UY!", "faces": ["smiling"]}

"shower": it sings behind the curtain with foam in its hair, and at `out` the curtain opens on `outfit` (`before`: what it wears behind it).
"call": a video call; at `open` the picture leaves the screen and shows the desk, with the legs of the outfit `legs`. "fitting": two to six outfits, a
curtain that shuts and opens at each word, and a `score`. "shop": up to six products fall into the trolley and the total goes up; at `at` it stops, with
`shout`. "unboxing": up to six products fly out at `open`, or at their own word. "split": a line crosses a close-up at `at` and it ends half and half;
`before` and `after` take an `outfit`, a `look` or both. "coffee": the cup and a battery fill up until `wake`. "treadmill": up to four points get a tick at
their word; at `at` it stops. "dinner": the bill drops in at `bill`. "sofa": the clock runs from `start` to `end`, where it arrives at the word `late`.

The life of somebody who edits videos:

     {"kind": "timeline", "says": "...", "clips": ["HOLA", {"text": "EH...", "say": "word"}, "IDEA", {"text": "PAUSA", "say": "word"}, "FIN"], "long": "1:30", "short": "0:30",
      "faces": ["smiling"]},
     {"kind": "prompt", "says": "...", "message": "Quita las pausas y ponle subtítulos", "send": "word", "faces": ["talking", {"face": "laughing", "say": "word"}]},
     {"kind": "takes", "says": "...", "label": "TOMA", "takes": [{"number": 1, "say": "word"}, {"number": 27, "say": "word"}], "good": "word", "title": "¡LA BUENA!", "faces": ["worried"]},
     {"kind": "rendering", "says": "...", "label": "EXPORTANDO", "stuck": "word", "done": "word", "title": "¡LISTO!", "faces": ["smiling", {"face": "worried", "say": "word"}]},
     {"kind": "crash", "says": "...", "crash": "word", "message": "NO GUARDASTE", "back": "word", "title": "COPIA RECUPERADA", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "grade", "says": "...", "at": "word", "before": "ANTES", "after": "DESPUÉS", "text": "¡HOLA!", "faces": ["worried", {"face": "laughing", "say": "word"}]},
     {"kind": "greenscreen", "says": "...", "places": [{"place": "paris", "say": "word", "text": "PARÍS"}, {"place": "moon", "say": "word"}], "faces": ["smiling"]},
     {"kind": "nocamera", "says": "...", "away": "word", "title": "SIN GRABAR", "faces": ["smiling"]},
     {"kind": "client", "says": "...", "messages": [{"text": "un cambio pequeñito", "say": "word"}, {"text": "más grande", "say": "word"}], "files": ["final.mp4", "final_v2.mp4", "final_v3.mp4"],
      "faces": ["smiling", {"face": "worried", "say": "word"}]},
     {"kind": "viral", "says": "...", "start": 3, "end": 1000000, "label": "VISITAS", "at": "word", "faces": ["worried", {"face": "laughing", "say": "word"}]}

"timeline": it walks on three to six clips; the ones with "say" are cut out at their word, and the length goes from `long` to `short`. "prompt": the message
is typed until `send`, and then the clips go into a row (`who`: the name on the chat, "Claude" if you say nothing). "takes": up to six; without `good` it
ends on the last one. "rendering": the bar reaches 99 % at `stuck`; `done` ends it. "crash": the screen goes blue at `crash`; `back` brings the work back.
"grade": a switch at `at` turns a crooked grey video into an edited one, with `text` as its caption. "greenscreen": up to four places: paris, beach, moon,
city. "nocamera": the camera, the light and the microphone fly off at `away`; pictures of its faces and a voice stay. "client": up to four messages; `files`
is what the screen shows before the first and after each. "viral": the counter goes from `start` to `end` from the word `at`.

More beauty:

     {"kind": "facemask", "outfit": "robe", "says": "...", "ring": "word", "shout": "¡DING DONG!", "title": "MODO SPA", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "routine", "says": "...", "night": false, "steps": [{"item": "micellar", "text": "LIMPIAR", "say": "word"}, {"item": "spf", "text": "SPF", "say": "word"}], "faces": ["smiling"]},
     {"kind": "shield", "says": "...", "block": "word", "title": "SPF SIEMPRE", "faces": ["worried", {"face": "laughing", "say": "word"}]},
     {"kind": "balance", "says": "...", "left": {"item": "cream", "text": "CARA", "price": "60 €"}, "right": {"item": "cream", "text": "BARATA", "price": "9 €"}, "at": "word", "winner": "right",
      "title": "optional", "faces": ["worried", {"face": "surprised", "say": "word"}]},
     {"kind": "podium", "says": "...", "places": [{"item": "serum", "text": "SÉRUM", "say": "tercero"}, {"item": "cream", "text": "CREMA", "say": "segundo"}, {"item": "spf", "text": "SPF", "say": "primero"}],
      "title": "optional", "faces": ["smiling"]},
     {"kind": "magnifier", "says": "...", "item": "serum", "name": "SÉRUM", "points": [{"text": "VITAMINA C", "mark": "yes", "say": "word"}, {"text": "PERFUME", "mark": "no", "say": "word"}], "faces": ["talking"]},
     {"kind": "expired", "says": "...", "open": "word", "items": [{"item": "mascara", "text": "2019", "say": "word"}, {"item": "cream", "text": "2017", "say": "word"}], "title": "optional", "faces": ["surprised"]},
     {"kind": "suitcase", "says": "...", "items": ["cream", {"item": "serum", "say": "word"}], "close": "word", "burst": "word", "title": "¡BUM!", "faces": ["smiling"]},
     {"kind": "wheel", "says": "...", "options": [{"text": "NATURAL"}, {"text": "SUAVE", "look": "work"}, {"text": "GLAM", "look": "dress", "outfit": "dress"}], "stop": "word", "result": "GLAM", "faces": ["smiling"]},
     {"kind": "live", "says": "...", "label": "EN DIRECTO", "questions": [{"name": "Ana", "text": "¿Qué SPF usas?", "say": "word"}], "start": 12, "end": 340, "faces": ["smiling"]}

New Year's Eve:

     {"kind": "grapes", "outfit": "dress", "says": "...", "start": "word", "twelve": "word", "title": "¡FELIZ 2027!", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "newyear", "outfit": "dress", "says": "...", "at": "word", "old": 2026, "year": 2027, "title": "¡FELIZ AÑO!", "faces": ["smiling", {"face": "laughing", "say": "word"}]},
     {"kind": "resolutions", "says": "...", "title": "PROPÓSITOS", "points": [{"text": "SPF DIARIO", "say": "word"}, {"text": "GIMNASIO", "mark": "no", "say": "word"}], "faces": ["talking"]}

"facemask": without `ring` it stays calm to the end. "routine": two to five steps, one on the other; `night` changes the sun for the moon. "shield": the rays
bounce from `block`. "balance": `winner` goes down at `at`. "podium": third, second and first, in the order they are said. "magnifier": up to five points, with
`mark` yes, no or ask. "expired": up to four products go in the bin. "suitcase": up to eight; it jumps on the lid at `close` and `burst` (optional) blows it up.
"wheel": two to six options; `look` and `outfit` are what it wears once the wheel stops on `result`. "live": up to five questions. "grapes": a grape for each
of twelve strokes between `start` and `twelve`: leave 3 s or more. "newyear": the year turns over at `at`. "resolutions": up to five, `mark` as in "magnifier".

A cabin in the snow:

     {"kind": "cabin", "outfit": "winter", "says": "...", "name": "MI CABAÑA", "fall": "word", "title": "¡PLOF!", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "fireplace", "outfit": "home", "says": "...", "light": "word", "title": "MODO CABAÑA", "faces": ["worried", {"face": "smiling", "say": "word"}]},
     {"kind": "frozen", "outfit": "winter", "says": "...", "freeze": "word", "thaw": "word", "item": "cream", "title": "CREMA RICA", "faces": ["worried", {"face": "laughing", "say": "word"}]},
     {"kind": "snowman", "outfit": "winter", "says": "...", "parts": [{"what": "nose", "say": "word"}, {"what": "lips", "say": "word"}], "title": "¡GUAPA!", "faces": ["smiling"]},
     {"kind": "sled", "outfit": "winter", "says": "...", "crash": "word", "title": "¡PUM!", "faces": ["laughing", {"face": "surprised", "say": "word"}]},
     {"kind": "snowedin", "outfit": "home", "says": "...", "open": "word", "title": "HOY NO SALGO", "faces": ["smiling", {"face": "surprised", "say": "word"}]}

"cabin": at `fall` (optional) the snow on the roof comes down on it. "fireplace": cold and blue until `light`. "frozen": a block of ice from `freeze`; at `thaw`
(optional) the `item` breaks it. "snowman": `parts` are body, head, eyes, nose, lips, blush, arms, scarf and hat; a body and a head you don't name are there from
the start. "sled": without `crash` it goes on to the end. "snowedin": the door opens at `open` on a wall of snow.

Shopping for beauty (the name of the shop is yours to write):

     {"kind": "storefront", "says": "...", "name": "LA TIENDA", "open": "word", "title": "SOLO MIRO", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "swatches", "says": "...", "shades": [{"text": "ROJO", "color": "#c8102e", "say": "word"}, {"text": "NUDE", "color": "#c08070", "say": "word"}], "at": "word", "pick": "ROJO", "title": "¡ESTE!", "faces": ["smiling"]},
     {"kind": "perfumes", "says": "...", "sprays": ["word", "word", "word"], "title": "¡COF, COF!", "faces": ["smiling", {"face": "worried", "say": "word"}]},
     {"kind": "receipt", "says": "...", "name": "LA TIENDA", "items": [{"text": "LABIAL", "price": "25 €", "say": "word"}], "at": "word", "label": "TOTAL", "total": "25 €", "title": "optional", "faces": ["worried"]},
     {"kind": "bags", "says": "...", "bags": [{"text": "LABIAL", "say": "word"}, {"text": "SÉRUM", "say": "word"}], "title": "SOLO ERA UN LABIAL", "faces": ["laughing"]},
     {"kind": "soldout", "says": "...", "item": "lipstick", "label": "¡EL ÚLTIMO!", "gone": "word", "title": "AGOTADO", "faces": ["smiling", {"face": "surprised", "say": "word"}]}

"storefront": the doors open at `open` and the light pulls it in. "swatches": up to five shades on the arm; `at` and `pick` (optional) choose one, and `skin` is the
colour of the arm. "perfumes": two to five sprays. "receipt": up to six items, and the total at `at`. "bags": up to seven. "soldout": a hand takes it at `gone`.

From the shop's app to the shop, with colours on the doll's own lips, lids, cheeks and skin:

     {"kind": "shopapp", "says": "...", "name": "LA TIENDA", "items": [{"item": "lipstick", "text": "LABIAL", "price": "25 €", "say": "word"}], "order": "word", "button": "RECOGER EN TIENDA",
      "done": "¡PEDIDO HECHO!", "title": "optional", "faces": ["smiling"]},
     {"kind": "pickup", "says": "...", "name": "LA TIENDA", "number": "A-27", "wait": "PREPARANDO", "ready": "word", "label": "¡LISTO!", "title": "optional", "faces": ["worried", {"face": "laughing", "say": "word"}]},
     {"kind": "appshade", "says": "...", "name": "PRUÉBATELO", "shades": [{"text": "CORAL", "lips": "#e8604c", "say": "word"}], "title": "¡ME QUEDA GENIAL!", "faces": ["smiling"]},
     {"kind": "imagine", "says": "...", "name": "LA TIENDA", "shades": [{"text": "CORAL", "item": "lipstick", "price": "25 €", "lips": "#d9503f", "say": "word"}], "dream": "laughing", "title": "optional", "faces": ["smiling"]},
     {"kind": "mirror", "says": "...", "shades": [{"text": "CORAL", "lips": "#ff5a1f", "mark": "no", "say": "word"}, {"text": "AZUL", "lids": "#2f6bff", "mark": "no", "say": "word"}], "title": "¡HORROR!", "faces": ["worried"]},
     {"kind": "reality", "says": "...", "at": "word", "left": {"label": "EN LA APP", "lips": "#d9405f"}, "right": {"label": "EN MÍ", "lips": "#ff5a1f", "skin": "#e88a3c"}, "title": "optional", "faces": ["smiling", {"face": "worried", "say": "word"}]},
     {"kind": "wipe", "says": "...", "color": "#d81b52", "rubs": ["word", "word"], "title": "¡NO SALE!", "faces": ["worried"]},
     {"kind": "checkout", "says": "...", "name": "LA TIENDA", "price": "25 €", "pay": "word", "label": "¡MÍO!", "wears": {"lips": "#b4506a"}, "title": "optional", "follow": {"big": "¡SÍGUEME!", "handle": "@sofia"}, "hold": 3, "faces": ["smiling"]}

"shopapp": up to eight things go in the bag, and the button is pressed at `order`. "pickup": the bag comes over the counter at `ready`. "imagine": it sees each shade in the app and only
imagines it on, in a thought bubble (until the first one the phone is big, with the shop's `name`: say there which app it is) with the face `dream`. In "appshade", "imagine" and "mirror" (up to five) and "reality", a shade has one or more of `lips`, `lids`, `cheeks` and `skin` (the foundation), each a colour like "#c8102e"; in "mirror" also a `mark`: yes, no
or ask. "checkout": it pays at `pay` with the shade still on (`wears`), and `follow` (both optional) can end the video there. "wipe": the lipstick spreads with each of `rubs` (one to four). These need a doll made by a paperdoll.py of version 2.43 or later.

     {"kind": "helicopter", "outfit": "spy", "says": "...", "slip": "word", "shout": "¡AAAH!", "faces": ["talking", {"face": "surprised", "say": "word"}]},
     {"kind": "lasers", "outfit": "spy", "says": "...", "stop": "word", "title": "¡SHHH!", "faces": ["smiling", {"face": "worried", "say": "word"}]},
     {"kind": "countdown", "says": "...", "seconds": 59, "cut": "word", "wires": ["HOY", "MAÑANA"], "win": "¡PUBLICADO!",
      "faces": ["worried", {"face": "laughing", "say": "word"}]},
     {"kind": "mask", "says": "...", "pull": "word", "under": "laughing", "title": "¡SORPRESA!", "faces": ["talking"]},
     {"kind": "fuse", "says": "...", "title": "MISIÓN REEL", "at": "word", "faces": ["surprised", "worried", "smiling"]}

"helicopter": it hangs from a helicopter over a city; at `slip` one hand lets go, with `shout`, and it holds on again at `grab` (1.3 s later
when left out), with the sound of the rotor under the voice. The outfit needs the poses "hang" and "slip". "lasers": it comes down on a cable between laser beams and stops just above the
floor at `stop` (pose "star"; give another in `faces` if the outfit has none). "countdown": a timer runs from `seconds` and stops at 00:01
when the first of the two `wires` is cut, at `cut`; `win` is the word over it. "mask": the first face stretches off like rubber from `pull`
and the face `under` it appears. "fuse": a spark burns along a fuse under a glimpse of each face, and `title` explodes at `at`, with the hiss and a soft boom; it uses the
photos, so it needs no doll.
"hold" on any scene adds time after its words. Needs FFmpeg and numpy (prepare: numpy, scipy and Pillow, the cutout environment).
"""
import argparse
import difflib
import json
import re
import subprocess
import sys
import unicodedata
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EDITOR = HERE.parents[1] / "video-editor" / "scripts"      # the skill next to this one, in the same plugin: shared tools
if not EDITOR.is_dir():
    sys.exit("The video-editor skill isn't next to photo-reels: install both with the plugin (video-editor@malenaaza).")
sys.path[:0] = [str(HERE), str(EDITOR)]

sys.stdout.reconfigure(encoding="utf-8")

W, H = 1080, 1920
CANVAS, HEAD, HAIR = (1160, 1240), 620, 60       # the sticker's canvas, the width of the head on it, and where the hair starts
RATE = 48000
HOLD = {"hook": 0.3, "photos": 0.4, "freeze": 1.0, "globe": 2.1, "chat": 0.4, "cta": 1.3, "walk": 0.5, "drive": 1.1, "lift": 1.9, "carpet": 1.4, "tears": 1.7, "pile": 1.0, "vanity": 0.9, "folders": 1.0, "game": 1.3,
        "change": 0.9, "bed": 0.6, "shower": 1.0, "call": 1.4, "fitting": 0.9, "shop": 1.2, "unboxing": 1.3, "split": 1.4,
        "coffee": 1.0, "treadmill": 0.9, "dinner": 1.4, "sofa": 1.2, "timeline": 1.2, "prompt": 1.6, "takes": 1.2, "rendering": 1.3, "crash": 1.3, "grade": 1.4,
        "greenscreen": 1.0, "nocamera": 1.6, "client": 1.1, "viral": 1.6, "facemask": 1.2, "routine": 1.1, "shield": 1.4, "balance": 1.5, "podium": 1.5,
        "magnifier": 1.1, "expired": 1.4, "suitcase": 1.4, "wheel": 1.6, "live": 1.1, "grapes": 2.2, "newyear": 2.2, "resolutions": 1.1,
        "cabin": 1.5, "fireplace": 1.5, "frozen": 1.4, "snowman": 1.4, "sled": 1.5, "snowedin": 1.5, "storefront": 1.9, "swatches": 1.2, "perfumes": 1.5, "receipt": 1.6,
        "bags": 1.5, "soldout": 1.6, "shopapp": 1.3, "pickup": 1.5, "appshade": 1.4, "imagine": 1.4, "mirror": 1.7, "reality": 1.6, "wipe": 1.6, "checkout": 1.7, "helicopter": 1.6, "lasers": 1.4, "mask": 1.3, "countdown": 1.4, "fuse": 1.0}
KINDS = tuple(HOLD)
THINGS = ("clip", "photo", "logo", "reel")                                            # for the folders, drawn there too
PLACES = ("home", "street")                                                            # for the walk, drawn there too
BACKDROPS = ("paris", "beach", "moon", "city")                                          # for the green screen, drawn there too
SNOWMAN = ("body", "head", "eyes", "nose", "lips", "blush", "arms", "scarf", "hat")
PRODUCTS = ("lipstick", "cream", "perfume", "serum", "polish", "spf", "mascara", "blush", "micellar", "cotton")                       # drawn in PhotoReel.tsx
DOLL = {"walk": "stand", "drive": "stand", "lift": "stand", "carpet": "wave", "tears": "stand", "pile": "stand", "vanity": "stand", "folders": "stand", "game": "stand",
        "change": "stand", "bed": "stand", "shower": "stand", "call": "stand", "fitting": "stand", "shop": "stand", "unboxing": "stand", "split": "stand",
        "coffee": "stand", "treadmill": "stand", "dinner": "stand", "sofa": "stand", "timeline": "stand", "prompt": "stand", "takes": "stand", "rendering": "stand",
        "crash": "stand", "grade": "stand", "greenscreen": "stand", "nocamera": "stand", "client": "stand", "viral": "stand", "facemask": "stand", "routine": "stand",
        "shield": "stand", "balance": "stand", "podium": "stand", "magnifier": "stand", "expired": "stand", "suitcase": "stand", "wheel": "stand", "live": "stand", "grapes": "stand",
        "newyear": "stand", "resolutions": "stand", "cabin": "stand", "fireplace": "stand", "frozen": "stand", "snowman": "stand", "sled": "stand", "snowedin": "stand",
        "storefront": "stand", "swatches": "stand", "perfumes": "stand", "receipt": "stand", "bags": "stand", "soldout": "stand", "shopapp": "stand", "pickup": "stand", "appshade": "stand", "imagine": "stand",
        "mirror": "stand", "reality": "stand", "wipe": "stand", "checkout": "stand", "helicopter": "hang", "lasers": "star", "mask": "stand", "countdown": "stand"}      # the scenes of the paper doll, and their usual pose


# ---- the photos -----------------------------------------------------------------------------------------------------

def sticker(img, line, shadow, drop):
    """The cut-out with a white outline and a soft shadow drawn in (drawing them on every frame makes the render slow)."""
    from PIL import Image
    from scipy import ndimage as nd
    a = np.asarray(img, np.float32)
    alpha = a[..., 3] / 255
    far = nd.distance_transform_edt(alpha < 0.5)
    edge = np.maximum(np.clip(line + 0.5 - far, 0, 1), alpha)
    dark = nd.shift(nd.gaussian_filter(edge, shadow), drop, order=1) * 0.32
    whole = edge + dark * (1 - edge)
    rgb = (a[..., :3] * alpha[..., None] + 255 * (1 - alpha[..., None])) * edge[..., None]
    rgb += np.float32([30, 15, 50]) * (dark * (1 - edge))[..., None]
    out = np.dstack([rgb / np.maximum(whole, 1e-4)[..., None], whole * 255])
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def head_of(cut, name):
    from orbit import measure_head
    head = measure_head(np.asarray(cut.getchannel("A")) > 127)
    if head is None:
        sys.exit(f"{name}: the cut-out is empty.")
    return head


def on_canvas(cut, name):
    """The cut-out placed so that every head has the same size and place."""
    from PIL import Image
    x0, y0, x1, _ = head_of(cut, name)
    scale = HEAD / (x1 - x0)
    needed = (CANVAS[1] - HAIR) / (cut.height - y0)                 # the body has to reach the bottom of the picture
    if needed > scale:
        if needed > 1.35 * scale:
            print(f"WARN {name}: it shows little below the chin, so the head is drawn larger than the others; a photo that "
                  "shows the shoulders works better.")
        scale = needed
    big = cut.resize((round(cut.width * scale), round(cut.height * scale)), Image.LANCZOS)
    page = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    page.paste(big, (round(CANVAS[0] / 2 - (x0 + x1) / 2 * scale), round(HAIR - y0 * scale)))
    return page


def freeze_scene(photo, cut, name):
    """(full picture, cut-out, where the hair starts): the photo as a vertical frame, with its wall carried on upwards."""
    from PIL import Image
    from scipy import ndimage as nd
    k = W / photo.width
    size = (W, round(photo.height * k))
    photo, cut = photo.resize(size, Image.LANCZOS), cut.resize(size, Image.LANCZOS)
    hair = head_of(cut, name)[1]
    top = max(H - size[1], round(660 - hair))                       # room over the head for the name
    page, person = Image.new("RGB", (W, H)), Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if top > 0:
        a = np.asarray(photo, np.float32)
        band = a[6:30]
        if band.std(axis=0).mean() > 14 or np.abs(np.diff(nd.gaussian_filter1d(band.mean(axis=0), 8, axis=0), axis=0)).max() > 4:
            print(f"WARN {name}: the wall behind isn't plain at the top, so its continuation may show: look at the freeze.")
        row = nd.gaussian_filter1d(band.mean(axis=0), 120, axis=0, mode="nearest")
        wall = np.repeat(row[None], H, 0) + np.random.default_rng(1).normal(0, 1.2, (H, W, 1))
        blend = np.clip((np.arange(H) - top - 6) / 60, 0, 1)[:, None, None]
        under = np.zeros((H, W, 3), np.float32)
        rows = min(H - top, size[1])
        under[top:top + rows] = a[:rows]
        page = Image.fromarray((wall * (1 - blend) + under * blend).clip(0, 255).astype(np.uint8))
    else:
        page.paste(photo, (0, top))
    person.paste(cut, (0, top))
    return page, person, hair + top


def prepare(a):
    from PIL import Image, ImageFilter
    kinds = (".png", ".jpg", ".jpeg", ".webp")
    order = lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p.stem)]
    photos = sorted((p for p in Path(a.photos).iterdir() if p.suffix.lower() in kinds), key=order)
    names = [n.strip() for n in a.names.split(",") if n.strip()]
    if len(names) != len(photos) or len(set(names)) != len(names):
        sys.exit(f"{len(photos)} photos in {a.photos} and {len(names)} names: give one different name per photo, in order: "
                 + ", ".join(p.name for p in photos))
    if not all(re.fullmatch(r"[\w-]+", n) for n in names):
        sys.exit("A name can have only letters, numbers, - and _.")
    if not 3 <= len(names) <= 9:
        sys.exit("Use 3 to 9 photos; six look best.")
    freeze = a.freeze or ("pointing" if "pointing" in names else names[0])
    if freeze not in names:
        sys.exit(f'--freeze "{freeze}" is not one of the names.')
    out = Path(a.to)
    out.mkdir(parents=True, exist_ok=True)
    for photo, name in zip(photos, names):
        source = Path(a.cut) / (photo.stem + ".png")
        if not source.exists():
            sys.exit(f"No cut-out for {photo.name}: {source} (make it with cutout.py).")
        full, cut = Image.open(photo).convert("RGB"), Image.open(source).convert("RGBA")
        if full.size != cut.size:
            sys.exit(f"{source} is not the same size as {photo.name}: cut it out again without trimming it.")
        # the outermost pixels often keep a line of the sheet's gutter
        trim = (3, 3, full.width - 3, full.height - 3)
        full, cut = full.crop(trim), cut.crop(trim)
        sticker(on_canvas(cut, name), 9, 11, (14, 0)).save(out / f"{name}.png")
        small = full.copy()
        small.thumbnail((640, 900), Image.LANCZOS)
        small.save(out / f"{name}-photo.jpg", quality=93)
        if name == freeze:
            page, person, hair = freeze_scene(full, cut, name)
            page.save(out / "freeze.jpg", quality=94)
            page.convert("L").filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 0.55).convert("RGB").save(out / "freeze-dark.jpg", quality=92)
            sticker(person, 8, 16, (14, 22)).save(out / "freeze-cut.png")
    (out / "photos.json").write_text(json.dumps({"names": names, "freeze": freeze, "hair": round(hair)}), "utf-8")
    sheet = Image.new("RGB", (290 * len(names), 310), "#f6aac4")
    for i, n in enumerate(names):
        s = Image.open(out / f"{n}.png").resize((290, 310), Image.LANCZOS)
        sheet.paste(s, (290 * i, 0), s)
    sheet.save("photoreel-check.png")
    print(f"Wrote {len(names)} stickers to {out} and photoreel-check.png: look at the hair and the edges with the user.")


# ---- the words ------------------------------------------------------------------------------------------------------

def bare(text):
    text = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", text)


def align(script, heard):
    """A (start, end) for every word of the script, from the words heard [(word, start, end)]; and what didn't match."""
    a, b = [bare(w) for w in script], [bare(w) for w, _, _ in heard]
    times, odd = [None] * len(a), []
    match = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if match.ratio() < 0.5:
        sys.exit("The voice doesn't say the script in the spec. Heard: " + " ".join(w for w, _, _ in heard))
    for op, i0, i1, j0, j1 in match.get_opcodes():
        if op == "equal":
            for i, j in zip(range(i0, i1), range(j0, j1)):
                times[i] = (heard[j][1], heard[j][2])
        elif op == "replace":                                       # heard differently ("6" for "seis"): share the time out
            s, e = heard[j0][1], heard[j1 - 1][2]
            size = [max(1, len(w)) for w in a[i0:i1]]
            at = np.concatenate([[0], np.cumsum(size)]) / sum(size) * (e - s) + s
            for n, i in enumerate(range(i0, i1)):
                times[i] = (float(at[n]), float(at[n + 1]))
            odd.append(f'"{" ".join(script[i0:i1])}" was heard as "{" ".join(w for w, _, _ in heard[j0:j1])}"')
        elif op == "delete":
            odd.append(f'"{" ".join(script[i0:i1])}" isn\'t heard')
        else:
            odd.append(f'"{" ".join(w for w, _, _ in heard[j0:j1])}" is said but isn\'t in the script')
    for i, t in enumerate(times):
        if t is None:
            near = times[i - 1][1] if i else heard[0][1]
            times[i] = (near, near)
    return times, odd


def moment(words, phrase, where, end=False):
    """When a phrase of the scene is said. `words` are [word, start, end]."""
    want = [bare(w) for w in phrase.split() if bare(w)]
    have = [bare(w[0]) for w in words]
    for i in range(len(have) - len(want) + 1):
        if want and have[i:i + len(want)] == want:
            return words[i + len(want) - 1][2] if end else words[i][1]
    sys.exit(f'{where}: "{phrase}" is not in its words: {" ".join(w[0] for w in words)}')


# ---- the voice ------------------------------------------------------------------------------------------------------

def read_voice(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-af", "highpass=f=80", "-ar", str(RATE), "-ac", "1", "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        sys.exit(f"Can't read the voice {path}.")
    return np.frombuffer(r.stdout, np.float32).copy()


def pauses(voice):
    """(first sound, last sound, the silences of 0.14 s or more between them), in seconds, from the volume every 10 ms."""
    step = RATE // 100
    m = len(voice) // step
    rms = np.sqrt((voice[:m * step].reshape(m, step) ** 2).mean(axis=1)) if m else np.zeros(1)
    loud = rms > 0.02 * rms.max()
    edges = np.flatnonzero(np.diff(np.concatenate([[0], loud.astype(int), [0]])))
    runs = [[a, b] for a, b in zip(edges[::2], edges[1::2])]
    joined = []
    for a, b in runs:
        if joined and a - joined[-1][1] < 14:                       # a shorter gap is a consonant, not a pause
            joined[-1][1] = b
        else:
            joined.append([a, b])
    # a breath or a click on its own is not speech
    spoken = [(a / 100, b / 100) for a, b in joined if b - a >= 6 and rms[a:b].max() > 0.05 * rms.max()]
    if not spoken:
        return 0.0, len(voice) / RATE, []
    return spoken[0][0], spoken[-1][1], [(a[1], b[0]) for a, b in zip(spoken, spoken[1:])]


def snap(script, times, voice):
    """Moves the words' times to where the voice really starts and stops. A transcriber can put a word half a second late, or
    stretch it over the pause after it, and cutting there would take the start of the word away."""
    first, last, gaps = pauses(voice)
    n = len(times)
    # which pause is after which word: in order, each near its place, and better after a comma or a full stop
    cost = np.full((len(gaps) + 1, n), np.inf)                      # cost[g][w]: g pauses used up, the last one after a word < w
    cost[0] = 0
    back = {}
    for g, (a, b) in enumerate(gaps, 1):
        skip = 0.35 + (b - a)
        for w in range(n):
            best = (cost[g - 1][w] + skip, None)
            if w and best[0] > cost[g][w - 1]:
                best = (cost[g][w - 1], "left")
            if w:
                end, start = times[w - 1][1], times[w][0]
                far = max(0.0, a - max(end, start), min(end, start) - b) + 0.3 * abs((a + b) / 2 - (end + start) / 2)
                here = cost[g - 1][w - 1] + far + (0 if re.search(r"[.,;:!?…]$", script[w - 1]) else 0.15)
                if here < best[0]:
                    best = (here, "pause")
            cost[g][w], back[g, w] = best
    found, g, w = {}, len(gaps), n - 1
    while g and w >= 0:
        how = back[g, w]
        if how == "left":
            w -= 1
        elif how == "pause":
            found[w - 1] = gaps[g - 1]
            g, w = g - 1, w - 1
        else:
            g -= 1
    out, i, begin = [], 0, first
    for stop in sorted(found) + [n - 1]:
        finish = found[stop][0] if stop in found else last
        part = [(min(max(s, begin), finish), min(max(e, begin), finish)) for s, e in times[i:stop + 1]]
        part[0], part[-1] = (begin, part[0][1]), (part[-1][0], finish)
        if len(part) == 1:
            part = [(begin, finish)]
        if any(e - s < 0.05 for s, e in part):                      # squeezed: share the time out by length
            size = [max(1, len(bare(x))) for x in script[i:stop + 1]]
            at = np.concatenate([[0], np.cumsum(size)]) / sum(size) * (finish - begin) + begin
            part = [(float(a), float(b)) for a, b in zip(at, at[1:])]
        out += part
        i, begin = stop + 1, found[stop][1] if stop in found else last
    return out


def even(piece):
    """The phrase at the common volume, with its ends faded."""
    m = len(piece) // 480
    if m:
        rms = np.sqrt((piece[:m * 480].reshape(m, 480) ** 2).mean(axis=1))
        loud = rms[rms > 0.12 * rms.max()]
        if len(loud):
            piece = piece * min(10 ** (16 / 20), 10 ** (-17.5 / 20) / float(np.sqrt((loud ** 2).mean())))
    fade = min(len(piece) // 3, RATE // 50)
    if fade:
        piece = piece.copy()
        piece[:fade] *= np.linspace(0, 1, fade)
        piece[-fade:] *= np.linspace(1, 0, fade)
    return piece


def arrange(voice, scenes, times):
    """Places every phrase: (new voice, per scene its words with new times and its start and end)."""
    flat = [t for scene in times for t in scene]
    length = len(voice) / RATE
    parts, t, done, n = [], 0.12, [], 0
    for scene, words, spoken in zip(scenes, (s["words"] for s in scenes), times):
        start = t - 0.12
        placed, i = [], 0
        stop = None
        if scene["kind"] == "freeze":
            rows = [[w, s, e] for w, (s, e) in zip(words, spoken)]
            at = moment(rows, scene.get("after") or " ".join(words[:len(words) // 2]), "freeze", end=True)
            stop = max(k for k, (_, e) in enumerate(spoken) if e <= at + 1e-6)
        while i < len(words):
            j = i
            while j + 1 < len(words) and spoken[j + 1][0] - spoken[j][1] <= 0.3 and j != stop:
                j += 1
            before = flat[n + i - 1][1] if n + i else 0.0
            after = flat[n + j + 1][0] if n + j + 1 < len(flat) else length
            s = max(0.0, spoken[i][0] - min(0.1, max(0.0, (spoken[i][0] - before) / 2)))
            e = min(length, spoken[j][1] + min(0.25, max(0.0, (after - spoken[j][1]) / 2 if j < len(words) - 1 or after < length else 0.25)))
            parts.append((t, voice[int(s * RATE):int(e * RATE)]))
            for k in range(i, j + 1):
                placed.append([words[k], round(spoken[k][0] - s + t, 3), round(spoken[k][1] - s + t, 3)])
            t += e - s
            if j < len(words) - 1:
                gap = spoken[j + 1][0] - spoken[j][1]
                t += 0.55 if j == stop else min(0.12, gap / 3)
            i = j + 1
        n += len(words)
        t += float(scene.get("hold", HOLD[scene["kind"]]))
        done.append({"words": placed, "from": round(start, 3), "to": round(t, 3)})
        t += 0.12
    for a, b in zip(done, done[1:]):
        a["to"] = b["from"]
    out = np.zeros(int(done[-1]["to"] * RATE) + 1, np.float32)
    for at, piece in parts:
        piece = even(piece)
        i = int(at * RATE)
        piece = piece[:len(out) - i]
        out[i:i + len(piece)] += piece
    return out, done


# ---- the scenes -----------------------------------------------------------------------------------------------------

def faces_of(scene, words, names, where, start):
    faces = []
    for f in scene.get("faces") or [names[0]]:
        f = {"face": f} if isinstance(f, str) else f
        if f.get("face") not in names:
            sys.exit(f'{where}: there is no photo called "{f.get("face")}" (there are: {", ".join(names)}).')
        at = start if "say" not in f else moment(words, f["say"], where) + float(f.get("offset", 0))
        faces.append({"face": f["face"], "at": round(at, 3)})
        if scene["kind"] in DOLL:
            faces[-1]["pose"] = f.get("pose") or DOLL[scene["kind"]]
            if f.get("look"):
                faces[-1]["look"] = f["look"]
    return sorted(faces, key=lambda f: f["at"])


def scene_props(scene, placed, assets, spec, where):
    """What the template needs for one scene, and its sound effects [(name, time, volume)]."""
    names, words, a, b, kind = assets["names"], placed["words"], placed["from"], placed["to"], scene["kind"]
    out = {"kind": kind, "from": a, "to": b, "words": words}
    sfx = [("whoosh-soft", a, 0.4)] if a else []
    said = lambda key, default: moment(words, scene[key], where) if scene.get(key) else default
    need = lambda key: scene.get(key) or sys.exit(f'{where}: it needs "{key}".')
    doll = assets.get("doll")
    if kind in DOLL:
        if not doll:
            sys.exit(f"{where}: this scene needs the paper doll: run paperdoll.py first, with the same --to folder.")
        names = doll["faces"]
    if kind not in ("photos", "freeze"):
        out["faces"] = faces_of(scene, words, names, where, a)
    if kind in DOLL:
        def wearing(name):
            if name and name not in doll.get("outfits", {}):
                sys.exit(f'{where}: the doll has no outfit called "{name}": add it with paperdoll.py --outfit {name}.')
            return doll["outfits"][name] if name else doll

        if kind in ("change", "split"):
            worn = [(scene.get(q) or {}).get("outfit", "") for q in ("before", "after")]
        elif kind == "fitting":
            worn = [q.get("outfit", "") for q in need("looks")]
        elif kind == "wheel":
            worn = [scene.get("outfit", "")] + [q.get("outfit", "") for q in need("options") if q.get("outfit")]
        else:
            worn = [scene.get("outfit", "")] + ([scene.get("before", "")] if kind == "shower" else [scene.get("legs", "")] if kind == "call" else [])
        for name in worn:
            for f in out["faces"]:
                if f["pose"] not in wearing(name)["poses"]:
                    sys.exit(f'{where}: the doll has no pose called "{f["pose"]}" (there are: {", ".join(wearing(name)["poses"])}).')
        for f in out["faces"]:
            if "look" in f and not wearing(f["look"]).get("ownFaces"):
                sys.exit(f'{where}: "look" is an outfit with faces of its own (paperdoll.py --own-faces); "{f["look"]}" has none.')
        out["outfit"] = worn[0]
    def dropped(most):
        """The products of the scene, each a name or {"item", "say", ...}: [(product, when or None, as asked)]."""
        listed = [{"item": q} if isinstance(q, str) else q for q in need("items")]
        if len(listed) > most:
            sys.exit(f"{where}: there is room for {most} products.")
        for q in listed:
            if q.get("item") not in PRODUCTS:
                sys.exit(f'{where}: "item" is one of {", ".join(PRODUCTS)}.')
        return [(q["item"], moment(words, q["say"], where) if q.get("say") else None, q) for q in listed]

    def in_order(key, most, least=1):
        """A list whose things each have their word: every word is looked for after the one before, so the same one can be said twice."""
        listed, times = need(key), []
        if not least <= len(listed) <= most:
            sys.exit(f'{where}: "{key}" takes {least} to {most}.')
        for q in ({"say": x} if isinstance(x, str) and key in ("sprays", "rubs") else x for x in listed):
            if not isinstance(q, dict) or not q.get("say"):
                sys.exit(f'{where}: each of "{key}" needs its word, "say".')
            times.append(round(moment([w for w in words if not times or w[1] > times[-1]], q["say"], where), 3))
        return list(zip(listed, times))

    def product(q):
        if q.get("item") not in PRODUCTS:
            sys.exit(f'{where}: "item" is one of {", ".join(PRODUCTS)}.')
        return q["item"]

    def colour(value):
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            sys.exit(f'{where}: a colour is written like "#c8102e".')
        return value

    def shade(q):
        """The colours to put on the doll's face, and the one to show in the dot."""
        if not doll.get("paint"):
            sys.exit(f'{where}: this doll was made before colours could be tried on: make it again with paperdoll.py, all its outfits.')
        found = {part: colour(q[part]) for part in ("lips", "lids", "cheeks", "skin") if q.get(part)}
        if not found:
            sys.exit(f'{where}: each shade needs a colour for "lips", "lids", "cheeks" or "skin".')
        return {**found, "dot": next(found[part] for part in ("skin", "lids", "lips", "cheeks") if part in found)}

    def marked(q):
        if q.get("mark", "yes") not in ("yes", "no", "ask"):
            sys.exit(f'{where}: "mark" is yes, no or ask.')
        return q.get("mark", "yes")

    def room_after(at, seconds, what):
        if b - at < seconds:
            print(f'WARN {where}: only {b - at:.1f} s are left after {what}: raise "hold".')

    def ask_to_follow(wait):
        asked = {"big": scene["follow"]} if isinstance(scene["follow"], str) else scene["follow"]
        at = round(words[-1][2] + wait, 3)
        out["follow"] = {"big": asked["big"], "small": asked.get("small", ""), "handle": asked.get("handle", ""), "at": at}
        if b - at < 1.8:
            print(f'WARN {where}: "{asked["big"]}" is there for only {b - at:.1f} s: raise "hold" so it can be read.')
        sfx.extend([("pop", at + 0.04, 0.45), ("sparkle", at + 0.15, 0.3)])

    if kind == "hook":
        out["title"] = need("title")
        out["until"] = round(said("until", min(b, words[0][2] + 0.1)), 3)
        out["cross"] = None if scene.get("cross") is False else round(said("cross", out["until"] + 0.5), 3)
        out["icon"] = scene.get("icon", "")
        sfx = [("whoosh", a + 0.12, 0.35), ("pop", out["until"], 0.35)]
        sfx += [("whoosh-soft", out["cross"] + 0.12, 0.45)] if out["cross"] is not None else []
    elif kind == "photos":
        voice_at = said("voice", None)
        room = max(0.6, (voice_at or b) - a - 0.5)
        step = min(0.2, room / len(names))
        out["drops"] = [{"photo": n, "at": round(a + 0.12 + i * step, 3)} for i, n in enumerate(names)]
        out["wave"] = voice_at
        sfx += [("pop-soft", d["at"] + 0.21, 0.38) for d in out["drops"]] + ([("pop-soft", voice_at, 0.4)] if voice_at else [])
    elif kind == "freeze":
        need("after")
        out["freeze"] = round(moment(words, scene["after"], where, end=True) + 0.04, 3)
        later = [w[1] for w in words if w[1] >= out["freeze"]]
        out["label"] = round((later[0] if later else out["freeze"] + 0.5) - 0.03, 3)
        out["name"], out["handle"] = scene.get("name", spec.get("name", "")), scene.get("handle", spec.get("handle", ""))
        if not out["name"]:
            sys.exit(f'{where}: it needs the "name" to show.')
        out["hair"] = assets["hair"]
        sfx += [("shutter", out["freeze"], 0.75), ("whoosh", out["label"] + 0.08, 0.4), ("pop", out["label"] + 0.45, 0.35),
                ("whoosh-soft", b - 0.15, 0.4)]
    elif kind == "globe":
        if b - a < 3:
            print(f"WARN {where}: {b - a:.1f} s is short for a turn round the globe: raise \"hold\".")
        sfx += [("whoosh-soft", words[-1][2] + 0.7, 0.35)]
    elif kind == "chat":
        out["message"], out["reply"] = need("message"), scene.get("reply", "")
        out["who"] = scene.get("who", "Claude")
        if len(out["message"]) > 60:
            print(f"WARN {where}: the message has {len(out['message'])} characters; over 60 it doesn't fit in two lines.")
        out["replyAt"] = round(max(a + 0.35 + 0.03 * len(out["message"]), words[-1][1]), 3)
        sfx += [("pop-soft", a + 0.08, 0.4)] + ([("pop", out["replyAt"] + 0.04, 0.4)] if out["reply"] else [])
    elif kind in ("walk", "carpet"):
        out["stop"] = round(min(a + 1.15, a + 0.6 * (b - a)), 3)            # it has walked in
        out["title"] = need("title") if kind == "carpet" else scene.get("title", "")
        if kind == "walk" and scene.get("place"):
            if scene["place"] not in PLACES:
                sys.exit(f'{where}: "place" is one of {", ".join(PLACES)}.')
            out["place"], out["shop"], out["snow"] = scene["place"], scene.get("shop", ""), bool(scene.get("snow"))
            if len(out["shop"]) > 8:
                print(f'WARN {where}: "{out["shop"]}" is long for the shop\'s sign: 8 characters or fewer read best.')
        out["titleAt"] = round(max(said("at", out["stop"]), a + 0.2), 3)
        sfx += [("pop", out["titleAt"] + 0.04, 0.42)] if out["title"] else []
        if scene.get("follow") and kind == "walk":
            ask_to_follow(0.1)
        if kind == "carpet":
            sfx += [("shutter", out["stop"] + i * 0.62, 0.3) for i in range(int(max(0, b - out["stop"] - 0.2) / 0.62) + 1)]
            sfx += [("sparkle", out["titleAt"] + 0.1, 0.3)]
    elif kind == "drive":
        signs = scene.get("signs") or []
        out["brake"] = round(said("brake", b), 3) if scene.get("brake") else None
        out["stop"] = scene.get("stop", "")
        if out["stop"] and out["brake"] is None:
            sys.exit(f'{where}: "stop" is shown when the car brakes: say when with "brake".')
        end, out["signs"] = out["brake"] or b, []
        for i, sign in enumerate(signs):
            sign = {"text": sign} if isinstance(sign, str) else sign
            at = moment(words, sign["say"], where) if sign.get("say") else a + (end - a) * (i + 1) / (len(signs) + 1)
            out["signs"].append({"text": sign["text"], "at": round(at, 3)})
        for one, two in zip(out["signs"], out["signs"][1:]):
            if two["at"] - one["at"] < 0.78:
                print(f'WARN {where}: the signs "{one["text"]}" and "{two["text"]}" are {two["at"] - one["at"]:.1f} s apart and would touch: leave '
                      "0.8 s or more between their words, or use one.")
        near = [g["text"] for g in out["signs"] if out["stop"] and -0.95 < g["at"] - out["brake"] < 0.9]
        if near:
            print(f'WARN {where}: the sign "{near[0]}" is still there when the car brakes, under "{out["stop"]}": give it an earlier word, '
                  'or leave "stop" out.')
        sfx = [(f"car:{max(0.3, end - a):.2f}", a, 0.2)]            # the engine, until it brakes
        if out["brake"] is not None:
            sfx += [("screech:0.55", out["brake"], 0.22)] + ([("pop", out["brake"] + 0.12, 0.4)] if out["stop"] else [])
    elif kind == "lift":
        out["close"] = round(moment(words, need("close"), where), 3)
        out["sign"], out["shout"] = scene.get("sign", ""), scene.get("shout", "")
        if b - out["close"] < 1.6:
            print(f'WARN {where}: only {b - out["close"]:.1f} s are left after the doors start to close: raise "hold".')
        shut = out["close"] + 0.85                                  # as in PhotoReel.tsx: the doors slide, meet, and shake
        sfx += [("ding:1.00", max(a, out["close"] - 0.2), 0.16), ("doors:0.85", out["close"], 0.4)]
        sfx += [(f"descent:{b - shut:.2f}", shut, 0.24)] if b - shut >= 0.5 else []
        sfx += [("pop", out["close"] + 1.04, 0.4)] if out["shout"] else []
    elif kind == "tears":
        out["cry"] = round(moment(words, need("cry"), where), 3)
        if b - out["cry"] < 2.2:
            print(f'WARN {where}: only {b - out["cry"]:.1f} s are left for the water to rise: raise "hold".')
        if not all(f["face"] in doll.get("eyes", {}) for f in out["faces"]):
            sys.exit(f"{where}: this doll was made before the tears existed: run paperdoll.py again.")
        out["ring"] = round(out["cry"] + 0.62 * (b - 0.35 - out["cry"]), 3)
        sfx += [("whoosh-soft", out["cry"], 0.4), ("pop", out["ring"], 0.4)]
    elif kind == "pile":
        out["start"] = round(said("start", a + 0.3), 3)
        out["items"] = scene.get("items") or ["heart", "envelope"]
        out["sweep"] = round(said("sweep", 0), 3) if scene.get("sweep") else None
        out["book"] = scene.get("book", "SKILL")
        end = b if out["sweep"] is None else out["sweep"] + 0.6
        if end - out["start"] < 1.8:
            print(f'WARN {where}: only {end - out["start"]:.1f} s are left for everything to fall: raise "hold" or use an earlier word.')
        long = [i for i in out["items"] if len(i) > (24 if re.search(r"\.\w{2,4}$", i) else 14)]
        if long:
            print(f'WARN {where}: "{long[0]}" is long for a falling message: 14 characters or fewer read best.')
        sfx += [("pop-soft", out["start"] + 0.35 + i * (b - out["start"] - 0.9) / 6, 0.32) for i in range(6)]
        if out["sweep"] is not None:
            if b - out["sweep"] < 1:
                print(f'WARN {where}: the manual is seen for less than a second: raise "hold" or use an earlier word for "sweep".')
            sfx += [("whoosh", out["sweep"] + 0.08, 0.5), ("sparkle", out["sweep"] + 0.4, 0.3)]
    elif kind == "folders":
        listed = need("folders")
        if not 2 <= len(listed) <= 4:
            sys.exit(f"{where}: two to four folders.")
        out["folders"], times = [], []
        for d in listed:                    # each word is looked for after the one before: "three folders. One... Three..."
            times.append(round(moment([w for w in words if not times or w[1] > times[-1]], d["say"], where), 3))
            out["folders"].append({"text": d["text"], "at": times[-1], "out": bool(d.get("out"))})
        for d, asked, end in zip(out["folders"], listed, times[1:] + [b]):
            things = asked.get("items") or (["reel"] if d["out"] else ["clip", "photo"])
            if len(things) > 4:
                sys.exit(f'{where}: the folder "{d["text"]}" has room for four things.')
            if end - d["at"] < 1.2:
                print(f'WARN {where}: the folder "{d["text"]}" is open for only {end - d["at"]:.1f} s: 1.2 s or more reads best.')
            step = min(0.55, max(0.12, (end - d["at"] - 1.0) / len(things)))
            d["until"] = end
            d["items"] = [{"what": w, "at": round(moment([q for q in words if d["at"] <= q[1] < end], w["say"], where) if isinstance(w, dict) and w.get("say") else d["at"] + 0.45 + i * step, 3)}
                          for i, w in enumerate(things)]
            for q in d["items"]:
                q["what"] = q["what"]["item"] if isinstance(q["what"], dict) else q["what"]
            sfx += [("whoosh-soft", d["at"], 0.35)] + [("pop" if d["out"] else "pop-soft", q["at"] + (0.05 if d["out"] else 0.4), 0.36) for q in d["items"]]
        sfx += [("pop-soft", a + 0.4 + i * 0.2, 0.34) for i in range(len(listed))]
    elif kind == "vanity":
        out["points"] = []
        for i, p in enumerate(need("points")):
            p = {"text": p} if isinstance(p, str) else p
            at = moment(words, p["say"], where) if p.get("say") else a + (b - a) * (i + 1) / (len(scene["points"]) + 1)
            item, mark = p.get("item", PRODUCTS[i % len(PRODUCTS)]), p.get("mark", "yes")
            if item not in PRODUCTS or mark not in ("yes", "no", "ask"):
                sys.exit(f'{where}: "item" is one of {", ".join(PRODUCTS)}, and "mark" is yes, no or ask.')
            out["points"].append({"text": p["text"], "at": round(at, 3), "item": item, "mark": mark})
        sfx += [("pop", p["at"] + 0.04, 0.42) for p in out["points"]]
    elif kind == "game":
        obstacles = need("obstacles")
        out["title"], out["win"] = need("title"), round(moment(words, need("at"), where), 3)
        out["obstacles"] = [{"text": o["text"], "at": round(moment(words, o["say"], where), 3)} for o in obstacles]
        marks = [("the start", a + 0.15)] + [(f'"{o["text"]}"', o["at"]) for o in out["obstacles"]] + [("the end of the level", out["win"] + 0.2)]
        for (one, s), (two, e) in zip(marks, marks[1:]):
            if e - s < (0.5 if s == marks[0][1] else 0.98):
                print(f"WARN {where}: {one} and {two} are {e - s:.1f} s apart, too close for a jump: leave 1 s or more, or use fewer.")
        sfx += [("pop", o["at"], 0.4) for o in out["obstacles"]] + [("sparkle", out["win"] + 0.1, 0.45), ("pop", out["win"] + 0.12, 0.35)]
    elif kind == "change":
        out["change"] = round(moment(words, need("at"), where), 3)
        out["before"], out["after"] = ({"outfit": worn[i], "label": (scene.get(q) or {}).get("label", "")} for i, q in enumerate(("before", "after")))
        if worn[0] == worn[1]:
            sys.exit(f'{where}: "before" and "after" need different outfits.')
        sfx += [("whoosh", out["change"] - 0.1, 0.45), ("sparkle", out["change"] + 0.25, 0.4)]
    elif kind == "bed":
        out["title"], out["alarm"] = scene.get("title", ""), bool(scene.get("alarm"))
        out["night"] = bool(scene.get("night") or scene.get("off"))
        out["off"] = round(moment(words, scene["off"], where, end=True) + 0.15, 3) if scene.get("off") else None
        if out["off"] is not None and b - out["off"] < 1.2:
            print(f'WARN {where}: only {b - out["off"]:.1f} s are left after the light goes out: raise "hold".')
        sfx += ([("ding:1.00", a + 0.05, 0.2)] if out["alarm"] else []) + ([("pop-soft", out["off"], 0.5)] if out["off"] is not None else [])
        if scene.get("follow"):
            ask_to_follow(0.65)                                      # after the caption of the last words
    elif kind == "shower":
        out["out"], out["title"], out["before"] = round(moment(words, need("out"), where), 3), scene.get("title", ""), worn[1]
        if out["out"] - a < 0.8:
            print(f'WARN {where}: only {out["out"] - a:.1f} s of shower: use a later word for "out".')
        room_after(out["out"], 1.0, "the curtain opens")
        sfx += [(f"water:{max(0.4, out['out'] - a):.2f}", a, 0.16), ("whoosh", out["out"], 0.45), ("sparkle", out["out"] + 0.25, 0.4)]
    elif kind == "call":
        out["open"], out["title"], out["legs"] = round(moment(words, need("open"), where), 3), scene.get("title", ""), worn[1]
        if worn[0] == worn[1]:
            sys.exit(f'{where}: "outfit" and "legs" need different outfits.')
        if "hips" not in wearing(worn[0])["poses"]:
            sys.exit(f'{where}: the outfit for the call needs the pose "hips" (the arms stay over the desk).')
        room_after(out["open"], 1.5, "the picture leaves the screen")
        sfx += [("pop-soft", a + 0.1, 0.4), ("whoosh", out["open"], 0.45), ("pop", out["open"] + 0.44, 0.42)]
    elif kind == "fitting":
        looks = need("looks")
        if not 2 <= len(looks) <= 6:
            sys.exit(f"{where}: two to six outfits.")
        out["title"], out["looks"] = scene.get("title", ""), []
        for q in looks:                     # each word is looked for after the one before
            later = [w for w in words if not out["looks"] or w[1] > out["looks"][-1]["at"]]
            out["looks"].append({"outfit": q.get("outfit", ""), "at": round(moment(later, q["say"], where), 3), "score": str(q.get("score", ""))})
        for one, two in zip(out["looks"], out["looks"][1:]):
            if two["at"] - one["at"] < 0.9:
                print(f'WARN {where}: two outfits are {two["at"] - one["at"]:.1f} s apart: leave 0.9 s or more, or use fewer.')
        sfx += [("whoosh-soft", max(a, q["at"] - 0.3), 0.4) for q in out["looks"]] + [("pop", q["at"] + 0.24, 0.4) for q in out["looks"] if q["score"]]
        sfx += [("sparkle", out["looks"][-1]["at"] + 0.2, 0.4)]
    elif kind == "shop":
        found = dropped(6)
        out["at"] = round(moment(words, scene["at"], where), 3) if scene.get("at") else None
        out["shout"], out["label"], out["currency"] = scene.get("shout", ""), scene.get("label", "TOTAL"), scene.get("currency", "€")
        out["before"], out["comma"] = bool(scene.get("currencyFirst")), spec.get("language", "es") != "en"
        if out["shout"] and out["at"] is None:
            sys.exit(f'{where}: "shout" is shown when the trolley stops: say when with "at".')
        end = out["at"] or b
        out["items"] = [{"item": item, "at": round(at if at is not None else a + 0.3 + i * max(0.2, (end - a - 0.9) / len(found)), 3), "price": q.get("price", 0)}
                        for i, (item, at, q) in enumerate(found)]
        sfx += [("pop-soft", q["at"] + 0.36, 0.42) for q in out["items"]] + ([("ding:1.00", out["at"], 0.16), ("pop", out["at"] + 0.08, 0.4)] if out["at"] is not None else [])
    elif kind == "unboxing":
        out["open"], out["title"] = round(moment(words, need("open"), where), 3), scene.get("title", "")
        out["items"] = [{"item": item, "at": round(max(out["open"] + 0.08, at if at is not None else out["open"] + 0.08 + i * 0.13), 3), "text": q.get("text", "")}
                        for i, (item, at, q) in enumerate(dropped(6))]
        room_after(out["items"][-1]["at"], 1.2, "the last product comes out")
        sfx += [("whoosh", out["open"], 0.45), ("sparkle", out["open"] + 0.15, 0.35)] + [("pop-soft", q["at"] + 0.1, 0.36) for q in out["items"]]
    elif kind == "split":
        out["at"] = round(moment(words, need("at"), where), 3)
        for q, name in zip(("before", "after"), worn):
            asked = scene.get(q) or {}
            if asked.get("look") and not wearing(asked["look"]).get("ownFaces"):
                sys.exit(f'{where}: "look" is an outfit with faces of its own (paperdoll.py --own-faces); "{asked["look"]}" has none.')
            out[q] = {"outfit": name, "look": asked.get("look", ""), "label": asked.get("label", "")}
        if [out["before"][q] for q in ("outfit", "look")] == [out["after"][q] for q in ("outfit", "look")]:
            sys.exit(f'{where}: "before" and "after" need a different "outfit" or "look".')
        room_after(out["at"], 2.3, "the line starts to cross")
        sfx += [("whoosh", out["at"] + 0.1, 0.45), ("sparkle", out["at"] + 0.4, 0.4), ("whoosh-soft", out["at"] + 1.3, 0.35)]
    elif kind == "coffee":
        out["wake"], out["title"] = round(moment(words, need("wake"), where), 3), scene.get("title", "")
        if out["wake"] - a < 1:
            print(f'WARN {where}: only {out["wake"] - a:.1f} s for the cup to fill: use a later word for "wake".')
        sfx += [(f"water:{max(0.4, out['wake'] - a - 0.4):.2f}", a + 0.35, 0.09), ("ding:1.00", out["wake"], 0.16), ("sparkle", out["wake"] + 0.1, 0.35)]
    elif kind == "treadmill":
        points = [{"text": p} if isinstance(p, str) else p for p in need("points")]
        if len(points) > 4:
            sys.exit(f"{where}: up to four points.")
        out["at"], out["title"], out["comma"] = round(moment(words, scene["at"], where), 3) if scene.get("at") else None, scene.get("title", ""), spec.get("language", "es") != "en"
        out["points"] = [{"text": p["text"], "at": round(moment(words, p["say"], where) if p.get("say") else a + (b - a) * (i + 1) / (len(points) + 1), 3)} for i, p in enumerate(points)]
        sfx += [("pop", p["at"] + 0.04, 0.42) for p in out["points"]] + ([("sparkle", out["at"] + 0.1, 0.4)] if out["at"] is not None else [])
    elif kind == "dinner":
        out["bill"], out["total"] = round(moment(words, need("bill"), where), 3), need("total")
        out["label"], out["title"] = scene.get("label", ""), scene.get("title", "")
        room_after(out["bill"], 1.6, "the bill arrives")
        sfx += [("whoosh", out["bill"], 0.45), ("pop", out["bill"] + 0.48, 0.42)]
    elif kind == "sofa":
        out["late"], out["shout"] = round(moment(words, need("late"), where), 3), scene.get("shout", "")
        clock = []
        for key, usual in (("start", "22:00"), ("end", "02:00")):
            hour = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", scene.get(key, usual))
            if not hour:
                sys.exit(f'{where}: "{key}" is a time, for example "22:00".')
            clock.append(int(hour[1]) * 60 + int(hour[2]))
        out["start"], out["end"] = clock[0], clock[1] + (1440 if clock[1] <= clock[0] else 0)        # past midnight
        room_after(out["late"], 1.1, "the clock stops")
        sfx += [(f"ticking:{max(0.5, out['late'] - a - 0.4):.2f}", a + 0.4, 0.2), ("ding:1.00", out["late"], 0.16)] + ([("pop", out["late"] + 0.28, 0.4)] if out["shout"] else [])
    elif kind == "timeline":
        clips, last = [], -1.0
        for q in need("clips"):
            q = {"text": q} if isinstance(q, str) else q
            at = round(moment([w for w in words if w[1] > last], q["say"], where), 3) if q.get("say") else None
            last = last if at is None else at
            clips.append({"text": q["text"], "at": at})
        cuts = [q["at"] for q in clips if q["at"] is not None]
        if not 3 <= len(clips) <= 6 or not cuts or len(cuts) == len(clips):
            sys.exit(f'{where}: three to six clips, some with "say" (they are cut out at that word) and some without.')
        out["clips"] = clips
        for key, usual in (("long", "1:30"), ("short", "0:30")):
            length = re.fullmatch(r"(\d+):([0-5]\d)", scene.get(key, usual))
            if not length:
                sys.exit(f'{where}: "{key}" is a length, for example "{usual}".')
            out[key] = int(length[1]) * 60 + int(length[2])
        room_after(cuts[-1], 1.1, "the last cut")
        sfx += [("shutter", at, 0.5) for at in cuts] + [("whoosh-soft", at + 0.2, 0.35) for at in cuts] + [("sparkle", cuts[-1] + 0.6, 0.4)]
    elif kind == "prompt":
        out["message"], out["send"], out["who"] = need("message"), round(moment(words, need("send"), where), 3), scene.get("who", "Claude")
        if len(out["message"]) > 60:
            sys.exit(f"{where}: the message has {len(out['message'])} characters: 60 at most, or it doesn't fit.")
        room_after(out["send"], 1.6, "the message is sent")
        sfx += [("pop", out["send"], 0.45), ("whoosh", out["send"] + 0.2, 0.4)] + [("pop-soft", out["send"] + 0.55 + i * 0.07, 0.26) for i in range(6)] + [("sparkle", out["send"] + 0.95, 0.4)]
    elif kind == "takes":
        out["takes"] = [{"number": str(q.get("number", i + 1)), "at": at} for i, (q, at) in enumerate(in_order("takes", 6))]
        out["good"], out["label"], out["title"] = round(moment(words, scene["good"], where), 3) if scene.get("good") else None, scene.get("label", "TAKE"), scene.get("title", "")
        if out["title"] and out["good"] is None:
            sys.exit(f'{where}: "title" is shown on the good take: say when with "good".')
        sfx += [("shutter", q["at"], 0.6) for q in out["takes"]] + ([("whoosh", out["good"], 0.4), ("sparkle", out["good"] + 0.1, 0.4)] if out["good"] is not None else [])
    elif kind == "rendering":
        out["stuck"], out["done"] = round(moment(words, need("stuck"), where), 3), round(moment(words, scene["done"], where), 3) if scene.get("done") else None
        out["label"], out["title"] = need("label"), scene.get("title", "")
        if out["done"] is not None and out["done"] <= out["stuck"]:
            sys.exit(f'{where}: "done" comes after "stuck".')
        end = out["done"] or b
        if end - out["stuck"] < 1.2:
            print(f'WARN {where}: only {end - out["stuck"]:.1f} s at 99 %: the cobwebs need 1.2 s or more.')
        sfx += [(f"ticking:{max(0.5, end - out['stuck'] - 0.2):.2f}", out["stuck"] + 0.2, 0.16)] + ([("ding:1.00", out["done"], 0.16), ("sparkle", out["done"] + 0.1, 0.4)] if out["done"] is not None else [])
    elif kind == "crash":
        out["crash"], out["message"] = round(moment(words, need("crash"), where), 3), need("message")
        out["back"], out["title"] = round(moment(words, scene["back"], where), 3) if scene.get("back") else None, scene.get("title", "")
        if out["back"] is not None and (out["back"] <= out["crash"] or not out["title"]):
            sys.exit(f'{where}: "back" comes after "crash" and needs a "title".')
        sfx += [("shutter", out["crash"], 0.6), ("descent:0.90", out["crash"] + 0.05, 0.2)] + ([("ding:1.00", out["back"], 0.16), ("sparkle", out["back"] + 0.1, 0.4)] if out["back"] is not None else [])
    elif kind == "grade":
        out["at"], out["text"] = round(moment(words, need("at"), where), 3), scene.get("text", "")
        out["before"], out["after"] = scene.get("before", ""), scene.get("after", "")
        room_after(out["at"], 1.4, "the switch")
        sfx += [("pop", out["at"], 0.45), ("whoosh", out["at"] + 0.05, 0.4), ("sparkle", out["at"] + 0.25, 0.4)] + ([("pop-soft", out["at"] + 0.4, 0.4)] if out["text"] else [])
    elif kind == "greenscreen":
        out["places"] = []
        for q, at in in_order("places", 4):
            if q.get("place") not in BACKDROPS:
                sys.exit(f'{where}: "place" is one of {", ".join(BACKDROPS)}.')
            out["places"].append({"place": q["place"], "at": at, "text": q.get("text", "")})
        sfx += [("whoosh", q["at"], 0.42) for q in out["places"]] + [("pop-soft", q["at"] + 0.16, 0.36) for q in out["places"] if q["text"]]
    elif kind == "nocamera":
        out["away"], out["title"] = round(moment(words, need("away"), where), 3), scene.get("title", "")
        room_after(out["away"], 1.8, "the gear flies off")
        sfx += [("whoosh", out["away"] + 0.1 + i * 0.12, 0.35) for i in range(3)] + [("pop-soft", out["away"] + 0.59 + i * 0.12, 0.38) for i in range(4)] + [("pop", out["away"] + 1.09, 0.4)]
    elif kind == "client":
        out["messages"] = [{"text": q["text"], "at": at} for q, at in in_order("messages", 4)]
        out["files"] = scene.get("files") or ["final.mp4"] + [f"final_v{i + 2}.mp4" for i in range(len(out["messages"]))]
        sfx += [("pop", q["at"] + 0.02, 0.45) for q in out["messages"]]
    elif kind == "viral":
        out["at"], out["label"], out["comma"] = round(moment(words, need("at"), where), 3), scene.get("label", ""), spec.get("language", "es") != "en"
        out["start"], out["end"] = scene.get("start", 3), need("end")
        if not (isinstance(out["start"], int) and isinstance(out["end"], int) and 0 <= out["start"] < out["end"]):
            sys.exit(f'{where}: "start" and "end" are whole numbers, and the end is higher.')
        room_after(out["at"], 1.5, "the counter starts")
        sfx += [("whoosh", out["at"], 0.42), ("sparkle", out["at"] + 0.1, 0.38)] + [("pop-soft", out["at"] + 0.2 + i * 0.2, 0.26) for i in range(int(max(0, b - 0.8 - out["at"]) / 0.2))] + [("ding:1.00", max(out["at"] + 0.8, b - 0.5), 0.16)]
    elif kind == "facemask":
        out["ring"], out["shout"], out["title"] = round(moment(words, scene["ring"], where), 3) if scene.get("ring") else None, scene.get("shout", ""), scene.get("title", "")
        if out["shout"] and out["ring"] is None:
            sys.exit(f'{where}: "shout" is shown when the bell rings: say when with "ring".')
        sfx += [("ding:1.00", out["ring"], 0.2), ("ding:1.00", out["ring"] + 0.35, 0.16), ("pop", out["ring"] + 0.1, 0.4)] if out["ring"] is not None else []
    elif kind == "routine":
        out["steps"] = [{"item": product(q), "text": q.get("text", ""), "at": at} for q, at in in_order("steps", 5, 2)]
        out["night"] = bool(scene.get("night"))
        sfx += [("pop", q["at"] + 0.1, 0.42) for q in out["steps"]] + [("sparkle", out["steps"][-1]["at"] + 0.3, 0.38)]
    elif kind == "shield":
        out["block"], out["title"] = round(moment(words, need("block"), where), 3), scene.get("title", "")
        room_after(out["block"], 1.2, "the shield appears")
        sfx += [("whoosh", out["block"], 0.42), ("sparkle", out["block"] + 0.1, 0.4)]
    elif kind == "balance":
        out["at"], out["winner"], out["title"] = round(moment(words, need("at"), where), 3), scene.get("winner"), scene.get("title", "")
        if out["winner"] not in ("left", "right"):
            sys.exit(f'{where}: "winner" is left or right.')
        for q in ("left", "right"):
            asked = need(q)
            out[q] = {"item": product(asked), "text": asked.get("text", ""), "price": str(asked.get("price", ""))}
        room_after(out["at"], 1.3, "one wins")
        sfx += [("whoosh-soft", out["at"], 0.4), ("pop", out["at"] + 0.28, 0.42), ("sparkle", out["at"] + 0.3, 0.4)]
    elif kind == "podium":
        out["places"], out["title"] = [{"item": product(q), "text": q.get("text", ""), "at": at} for q, at in in_order("places", 3, 3)], scene.get("title", "")
        room_after(out["places"][2]["at"], 1.4, "the winner")
        sfx += [("pop", q["at"] + 0.18, 0.42) for q in out["places"]] + [("sparkle", out["places"][2]["at"] + 0.1, 0.45), ("ding:1.00", out["places"][2]["at"] + 0.1, 0.16)]
    elif kind == "magnifier":
        out["item"], out["name"], out["title"] = product(scene), scene.get("name", ""), scene.get("title", "")
        out["points"] = [{"text": q["text"], "mark": marked(q), "at": at} for q, at in in_order("points", 5)]
        sfx += [("pop", q["at"] + 0.06, 0.42) for q in out["points"]] + [("whoosh-soft", max(a, q["at"] - 0.3), 0.26) for q in out["points"]]
    elif kind == "expired":
        out["open"], out["title"] = round(moment(words, need("open"), where), 3), scene.get("title", "")
        out["items"] = [{"item": product(q), "text": str(q.get("text", "")), "at": max(at, round(out["open"] + 0.25, 3))} for q, at in in_order("items", 4)]
        ends = [q["at"] for q in out["items"][1:]] + [b - 0.5]
        for q, end in zip(out["items"], ends):
            if end - q["at"] < 0.85:
                print(f'WARN {where}: "{q["item"]}" is seen for only {end - q["at"]:.1f} s before it goes in the bin: leave 0.85 s or more.')
        sfx += [("doors:0.30", out["open"], 0.25)] + [("whoosh-soft", q["at"], 0.36) for q in out["items"]] + [("pop", end - 0.12, 0.42) for end in ends]
    elif kind == "suitcase":
        out["close"], out["burst"] = round(moment(words, need("close"), where), 3), round(moment(words, scene["burst"], where), 3) if scene.get("burst") else None
        out["title"] = scene.get("title", "")
        if out["burst"] is not None and out["burst"] <= out["close"]:
            sys.exit(f'{where}: "burst" comes after "close".')
        found = dropped(8)
        out["items"] = [{"item": item, "at": round(at if at is not None else a + 0.2 + i * max(0.12, (out["close"] - a - 1.0) / len(found)), 3)} for i, (item, at, _) in enumerate(found)]
        end = out["burst"] or b
        sfx += [("pop-soft", q["at"] + 0.34, 0.38) for q in out["items"]] + [("pop", at, 0.36) for at in (out["close"] + i * 0.393 for i in range(int((end - out["close"]) / 0.393) + 1)) if at < end - 0.1]
        sfx += [("whoosh", out["burst"], 0.5), ("sparkle", out["burst"] + 0.1, 0.4)] if out["burst"] is not None else []
    elif kind == "wheel":
        options = need("options")
        if not 2 <= len(options) <= 6:
            sys.exit(f"{where}: two to six options.")
        names_ = [q["text"] for q in options]
        if need("result") not in names_:
            sys.exit(f'{where}: "result" is the text of one option: {", ".join(names_)}.')
        for q in options:
            if q.get("look") and not wearing(q["look"]).get("ownFaces"):
                sys.exit(f'{where}: "look" is an outfit with faces of its own (paperdoll.py --own-faces); "{q["look"]}" has none.')
        out["options"] = [{"text": q["text"], "look": q.get("look", ""), "outfit": q.get("outfit", "")} for q in options]
        out["result"], out["stop"] = names_.index(scene["result"]), round(moment(words, need("stop"), where), 3)
        room_after(out["stop"], 1.4, "the wheel stops")
        sfx += [(f"ticking:{max(0.5, out['stop'] - a - 0.2):.2f}", a + 0.2, 0.22), ("ding:1.00", out["stop"], 0.18), ("sparkle", out["stop"] + 0.1, 0.4), ("pop", out["stop"] + 0.29, 0.4)]
    elif kind == "live":
        out["label"], out["comma"] = scene.get("label", "LIVE"), spec.get("language", "es") != "en"
        out["questions"] = [{"name": q.get("name", "?"), "text": q["text"], "at": at} for q, at in in_order("questions", 5)]
        out["start"], out["end"] = scene.get("start", 12), scene.get("end", 340)
        sfx += [("pop-soft", q["at"] + 0.03, 0.42) for q in out["questions"]]
    elif kind == "grapes":
        out["start"], out["twelve"], out["title"] = round(moment(words, need("start"), where), 3), round(moment(words, need("twelve"), where), 3), scene.get("title", "")
        beat = (out["twelve"] - out["start"]) / 11
        if beat <= 0:
            sys.exit(f'{where}: "twelve" comes after "start".')
        if beat < 0.27:
            print(f'WARN {where}: twelve strokes in {beat * 11:.1f} s: leave 3 s or more, or the grapes are a blur.')
        room_after(out["twelve"], 1.6, "the last stroke")
        sfx += [(f"chime:{min(2.5, max(1.0, beat * 3.5)):.2f}", out["start"] + i * beat, 0.24) for i in range(11)]
        sfx += [(f"chime:{min(2.5, b - out['twelve']):.2f}", out["twelve"], 0.32), (f"fireworks:{b - out['twelve'] - 0.12:.2f}", out["twelve"] + 0.12, 0.34), ("sparkle", out["twelve"] + 0.2, 0.36)]
    elif kind == "newyear":
        out["at"], out["title"] = round(moment(words, need("at"), where), 3), scene.get("title", "")
        out["year"] = need("year")
        out["old"] = scene.get("old") or int(out["year"]) - 1
        room_after(out["at"], 1.8, "the year changes")
        sfx += [(f"chime:{min(2.5, b - out['at']):.2f}", out["at"], 0.3), (f"fireworks:{b - out['at'] - 0.05:.2f}", out["at"] + 0.05, 0.34), ("ding:1.00", out["at"] + 0.4, 0.2), ("sparkle", out["at"] + 0.45, 0.42), ("pop", out["at"] + 0.54, 0.36)]
    elif kind == "resolutions":
        out["title"], found = need("title"), in_order("points", 5)
        out["points"] = [{"text": q["text"], "mark": marked(q), "at": at, "until": round(min(at + 0.75, found[i + 1][1] - 0.15 if i + 1 < len(found) else b), 3)} for i, (q, at) in enumerate(found)]
        sfx += [("pop", q["until"] + 0.03, 0.42) for q in out["points"]]
    elif kind == "cabin":
        out["fall"], out["title"], out["name"] = round(moment(words, scene["fall"], where), 3) if scene.get("fall") else None, scene.get("title", ""), scene.get("name", "")
        sfx += [(f"wind:{b - a:.2f}", a, 0.1)]
        if out["fall"] is not None:
            room_after(out["fall"], 1.2, "the snow falls")
            sfx += [("whoosh-soft", out["fall"] - 0.15, 0.4), ("thump:0.60", out["fall"], 0.4)]
    elif kind == "fireplace":
        out["light"], out["title"] = round(moment(words, need("light"), where), 3), scene.get("title", "")
        room_after(out["light"], 1.2, "the fire is lit")
        sfx += [("whoosh-soft", out["light"], 0.4), (f"fire:{b - out['light']:.2f}", out["light"], 0.2)] + ([(f"wind:{out['light'] - a:.2f}", a, 0.09)] if out["light"] - a > 0.3 else [])
    elif kind == "frozen":
        out["freeze"], out["thaw"], out["title"] = round(moment(words, need("freeze"), where), 3), round(moment(words, scene["thaw"], where), 3) if scene.get("thaw") else None, scene.get("title", "")
        sfx += [(f"wind:{(out['thaw'] or b) - a:.2f}", a, 0.12), ("ding:1.00", out["freeze"] + 0.15, 0.1), ("sparkle", out["freeze"] + 0.1, 0.35)]
        if out["thaw"] is not None:
            if out["thaw"] < out["freeze"] + 0.4:
                sys.exit(f'{where}: "thaw" comes after "freeze".')
            out["item"] = product(scene)
            room_after(out["thaw"], 1.1, "the ice breaks")
            sfx += [("thump:0.60", out["thaw"], 0.3), ("sparkle", out["thaw"] + 0.1, 0.42)]
    elif kind == "snowman":
        found = in_order("parts", 9)
        named = [q.get("what") for q, _ in found]
        if set(named) - set(SNOWMAN) or len(set(named)) < len(named):
            sys.exit(f'{where}: "what" is one of {", ".join(SNOWMAN)}, once each.')
        out["parts"], out["title"] = [{"what": q["what"], "at": at} for q, at in found], scene.get("title", "")
        for first, rest in (("body", ("head", "arms", "scarf")), ("head", ("eyes", "nose", "lips", "blush", "hat", "scarf"))):
            early = [q for q in rest if first in named and q in named[:named.index(first)]]
            if early:
                sys.exit(f'{where}: the {first} of the snowman comes before the {early[0]}.')
        if "body" in named and "head" not in named:
            sys.exit(f'{where}: with a "body" in `parts`, name the "head" too.')
        sfx += [("thump:0.60" if q["what"] in ("body", "head") else "pop", q["at"] + 0.24, 0.34 if q["what"] in ("body", "head") else 0.42) for q in out["parts"]] + [("sparkle", out["parts"][-1]["at"] + 0.3, 0.4)]
    elif kind == "sled":
        out["crash"], out["title"] = round(moment(words, scene["crash"], where), 3) if scene.get("crash") else None, scene.get("title", "")
        sfx += [(f"wind:{max(0.3, (out['crash'] or b) - a):.2f}", a, 0.24)]
        if out["crash"] is not None:
            room_after(out["crash"], 1.3, "the crash")
            sfx += [("thump:0.60", out["crash"], 0.5), ("pop", out["crash"] + 0.18, 0.36)]
    elif kind == "snowedin":
        out["open"], out["title"] = round(moment(words, need("open"), where), 3), scene.get("title", "")
        room_after(out["open"], 1.3, "the door opens")
        sfx += [("doors:0.30", out["open"], 0.22), ("thump:0.60", out["open"] + 0.25, 0.4)]
    elif kind == "storefront":
        out["name"], out["open"], out["title"] = need("name"), round(moment(words, need("open"), where), 3), scene.get("title", "")
        room_after(out["open"], 1.7, "the doors open")
        sfx += [("whoosh-soft", out["open"], 0.36), ("ding:1.00", out["open"] + 0.1, 0.14), ("whoosh", out["open"] + 0.4, 0.4), ("sparkle", out["open"] + 0.95, 0.42)]
    elif kind == "swatches":
        out["shades"] = [{"text": q.get("text", ""), "color": q.get("color", ""), "at": at} for q, at in in_order("shades", 5)]
        out["skin"], out["title"] = scene.get("skin", "#e9b58f"), scene.get("title", "")
        for colour in [out["skin"]] + [q["color"] for q in out["shades"]]:
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
                sys.exit(f'{where}: a "color" is written like "#c8102e".')
        out["at"], out["pick"] = None, 0
        if scene.get("at"):
            names_ = [q["text"] for q in out["shades"]]
            if scene.get("pick") not in names_:
                sys.exit(f'{where}: "pick" is the text of one shade: {", ".join(names_)}.')
            out["at"], out["pick"] = round(moment(words, scene["at"], where), 3), names_.index(scene["pick"])
            sfx += [("sparkle", out["at"], 0.42), ("pop", out["at"] + 0.05, 0.36)]
        elif out["title"]:
            sys.exit(f'{where}: "title" is shown when a shade is chosen: say when with "at".')
        sfx += [("whoosh-soft", q["at"] + 0.1, 0.34) for q in out["shades"]]
    elif kind == "perfumes":
        out["sprays"], out["title"] = [at for _, at in in_order("sprays", 5, 2)], scene.get("title", "")
        room_after(out["sprays"][-1], 1.0, "the last spray")
        sfx += [("whoosh-soft", at + 0.05, 0.42) for at in out["sprays"]]
    elif kind == "receipt":
        out["items"] = [{"text": q.get("text", ""), "price": str(q.get("price", "")), "at": at} for q, at in in_order("items", 6)]
        out["at"], out["total"], out["label"], out["name"], out["title"] = round(moment(words, need("at"), where), 3), str(need("total")), scene.get("label", "TOTAL"), scene.get("name", ""), scene.get("title", "")
        if out["at"] <= out["items"][-1]["at"]:
            sys.exit(f'{where}: the total ("at") comes after the last item.')
        room_after(out["at"], 1.2, "the total")
        sfx += [("pop-soft", q["at"] + 0.05, 0.42) for q in out["items"]] + [("cash", out["at"] + 0.15, 0.36)]
    elif kind == "bags":
        out["bags"], out["title"] = [{"text": q.get("text", ""), "at": at} for q, at in in_order("bags", 7)], scene.get("title", "")
        sfx += [("thump:0.60", q["at"] + 0.28, 0.32) for q in out["bags"]] + [("sparkle", out["bags"][-1]["at"] + 0.35, 0.4)]
    elif kind == "soldout":
        out["item"], out["gone"], out["title"], out["label"] = product(scene), round(moment(words, need("gone"), where), 3), need("title"), scene.get("label", "")
        room_after(out["gone"], 1.3, "it is taken")
        sfx += [("sparkle", a + 0.2, 0.3), ("whoosh", out["gone"] + 0.2, 0.45), ("thump:0.60", out["gone"] + 0.45, 0.36)]
    elif kind == "shopapp":
        out["items"] = [{"item": product(q), "text": q.get("text", ""), "price": str(q.get("price", "")), "at": at} for q, at in in_order("items", 8)]
        out["order"], out["name"], out["button"], out["done"], out["title"] = round(moment(words, need("order"), where), 3), need("name"), need("button"), need("done"), scene.get("title", "")
        if out["order"] <= out["items"][-1]["at"]:
            sys.exit(f'{where}: "order" comes after the last thing.')
        room_after(out["order"], 1.0, "the order is placed")
        sfx += [("pop-soft", q["at"] + 0.04, 0.42) for q in out["items"]] + [("pop", out["order"], 0.42), ("sparkle", out["order"] + 0.1, 0.42)]
    elif kind == "pickup":
        out["ready"], out["number"], out["name"] = round(moment(words, need("ready"), where), 3), str(need("number")), need("name")
        out["wait"], out["label"], out["title"] = need("wait"), need("label"), scene.get("title", "")
        room_after(out["ready"], 1.2, "the order is ready")
        sfx += [("ding:1.00", out["ready"], 0.2), ("whoosh-soft", out["ready"] + 0.25, 0.4), ("sparkle", out["ready"] + 0.45, 0.4)]
    elif kind in ("appshade", "imagine", "mirror"):
        out["shades"] = [{**shade(q), "text": q.get("text", ""), "at": at, **({"mark": marked(q)} if kind == "mirror" else {})} for q, at in in_order("shades", 5)]
        out["title"], out["name"] = scene.get("title", ""), scene.get("name", "")
        room_after(out["shades"][-1]["at"], 1.2, "the last shade")
        if kind == "imagine":
            for q, given in zip(out["shades"], scene["shades"]):
                q["item"], q["price"] = product({"item": "lipstick", **given}), str(given.get("price", ""))
            out["dream"] = scene.get("dream", out["faces"][0]["face"])
            if out["dream"] not in doll["faces"]:
                sys.exit(f'{where}: "dream" is one of the doll\'s faces: {", ".join(doll["faces"])}.')
        if kind != "mirror":
            sfx += [("pop-soft", q["at"] + 0.03, 0.42) for q in out["shades"]] + [("sparkle", q["at"] + 0.12, 0.34) for q in out["shades"]]
        else:
            sfx += [("whoosh-soft", q["at"] + 0.05, 0.34) for q in out["shades"]] + [({"yes": "sparkle", "no": "thump:0.60", "ask": "pop-soft"}[q["mark"]], q["at"] + 0.4, 0.4) for q in out["shades"]]
    elif kind == "reality":
        out["at"], out["title"] = round(moment(words, need("at"), where), 3), scene.get("title", "")
        for side in ("left", "right"):
            out[side] = {**shade(need(side)), "label": scene[side].get("label", "")}
        room_after(out["at"], 1.4, "both are seen")
        sfx += [("sparkle", a + 0.25, 0.32), ("whoosh", out["at"] + 0.15, 0.42), ("thump:0.60", out["at"] + 0.35, 0.42)]
    elif kind == "wipe":
        out["color"], out["rubs"], out["title"] = shade({"lips": need("color")})["lips"], [at for _, at in in_order("rubs", 4)], scene.get("title", "")
        room_after(out["rubs"][-1], 1.3, "the last rub")
        sfx += [("whoosh-soft", at + d, 0.36) for at in out["rubs"] for d in (0.08, 0.3)] + [("thump:0.60", out["rubs"][-1] + 0.62, 0.36)]
    elif kind == "checkout":
        out["pay"], out["price"], out["name"] = round(moment(words, need("pay"), where), 3), str(need("price")), need("name")
        out["label"], out["title"], out["wears"] = need("label"), scene.get("title", ""), shade(scene["wears"]) if scene.get("wears") else None
        room_after(out["pay"], 1.2, "it pays")
        sfx += [("cash", out["pay"], 0.4), ("pop", out["pay"] + 0.52, 0.42), ("sparkle", out["pay"] + 0.6, 0.4)]
        if scene.get("follow"):
            ask_to_follow(0.65)
    elif kind == "helicopter":
        grips = wearing(worn[0]).get("grips", {})
        if len(grips.get("hang", [])) != 2 or (scene.get("slip") and not grips.get("slip")):
            sys.exit(f'{where}: this outfit has no "hang" pose with both hands up' + (' and "slip" pose with one' if scene.get("slip") else "")
                     + ": see the action outfit in photo-reel.md, and run paperdoll.py again.")
        for f in out["faces"]:
            f["pose"] = "hang"
        out["slip"] = round(moment(words, scene["slip"], where), 3) if scene.get("slip") else None
        out["shout"] = scene.get("shout", "")
        if out["shout"] and out["slip"] is None:
            sys.exit(f'{where}: "shout" is shown when a hand slips: say when with "slip".')
        sfx = [(f"helicopter:{b - a:.2f}", a, 0.26)]                # the rotor, under the whole scene
        if out["slip"] is not None:
            out["grab"] = round(said("grab", min(out["slip"] + 1.3, b - 0.4)), 3)
            if out["grab"] - out["slip"] < 0.7:
                print(f'WARN {where}: the hand holds on again after {out["grab"] - out["slip"]:.1f} s: leave 0.7 s or more, or raise "hold".')
            sfx += [("whoosh", out["slip"], 0.45), ("pop", out["grab"], 0.4)] + ([("pop", out["slip"] + 0.14, 0.35)] if out["shout"] else [])
    elif kind == "lasers":
        out["stop"] = round(moment(words, need("stop"), where), 3)
        out["title"] = scene.get("title", "")
        if out["stop"] - a < 0.9:
            print(f'WARN {where}: only {out["stop"] - a:.1f} s to come down between the lasers: use a later word for "stop".')
        sfx = [(f"lasers:{b - a:.2f}", a, 0.13), ("whoosh-soft", a + 0.3, 0.35), ("pop-soft", out["stop"], 0.5)] + ([("pop", out["stop"] + 0.4, 0.35)] if out["title"] else [])
    elif kind == "mask":
        out["pull"], out["under"] = round(moment(words, need("pull"), where), 3), need("under")
        if out["under"] not in names:
            sys.exit(f'{where}: there is no face called "{out["under"]}" (there are: {", ".join(names)}).')
        out["title"] = scene.get("title", "")
        if b - out["pull"] < 1.5:
            print(f'WARN {where}: only {b - out["pull"]:.1f} s are left after the mask starts to come off: raise "hold".')
        sfx += [("rubber:0.42", out["pull"], 0.4), ("whoosh", out["pull"] + 0.6, 0.3), ("sparkle", out["pull"] + 0.6, 0.4)] + ([("pop", out["pull"] + 0.75, 0.35)] if out["title"] else [])
    elif kind == "countdown":
        out["cut"] = round(moment(words, need("cut"), where), 3)
        out["wires"], out["seconds"], out["win"] = scene.get("wires") or ["", ""], int(scene.get("seconds", 10)), scene.get("win", "")
        if len(out["wires"]) != 2:
            sys.exit(f'{where}: "wires" are two labels: the one that is cut, and the other.')
        if not 2 <= out["seconds"] <= 59:
            sys.exit(f'{where}: "seconds" goes from 2 to 59.')
        ticks = max(0.3, out["cut"] - a - 0.1)
        sfx += [(f"ticking:{ticks:.2f}", a + 0.1, 0.3), ("shutter", out["cut"], 0.45), ("sparkle", out["cut"] + 0.35, 0.4)]
    elif kind == "fuse":
        out["title"], out["at"] = need("title"), round(moment(words, need("at"), where), 3)
        if out["at"] - a < 0.8:
            print(f'WARN {where}: the fuse burns for only {out["at"] - a:.1f} s: use a later word for "at".')
        burns = max(0.3, out["at"] - a)
        sfx = [(f"fuse:{burns:.2f}", a, 0.36), ("sparkle", a + burns + 0.25, 0.25)]
    elif kind == "cta":
        lines = need("lines")
        if len(lines) != 3:
            sys.exit(f'{where}: "lines" are three: a small one, the big word, and a small one.')
        size = [len([w for w in l.split() if bare(w)]) for l in lines]
        shown = []
        for i, line in enumerate(lines):                            # each line with its words, or shared out over the scene
            want = [bare(w) for w in line.split() if bare(w)]
            have = [bare(w[0]) for w in words]
            hit = next((k for k in range(len(have)) if want and have[k:k + len(want)] == want), None)
            at = words[hit][1] if hit is not None else words[min(len(words) - 1, sum(size[:i]))][1]
            shown.append({"text": line, "at": round(max(at, shown[-1]["at"] + 0.1 if shown else a), 3)})
        out["lines"], out["handle"] = shown, scene.get("handle", "")
        sfx += [("pop", shown[1]["at"] + 0.04, 0.45), ("sparkle", shown[2]["at"] + 0.05, 0.4)]
    return out, sfx


def build(a):
    from stickerreel import mix, words_of
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    work = Path(a.work).resolve()
    try:
        assets = json.loads((Path(a.assets) / "photos.json").read_text(encoding="utf-8"))
    except OSError:
        sys.exit(f'No photos.json in {a.assets}: run "photoreel.py prepare" first.')
    doll = Path(a.assets) / "doll.json"
    assets["doll"] = json.loads(doll.read_text(encoding="utf-8")) if doll.is_file() else None
    scenes = spec.get("scenes") or sys.exit('The spec has no "scenes".')
    for i, s in enumerate(scenes, 1):
        if s.get("kind") not in KINDS:
            sys.exit(f'Scene {i}: "kind" is one of {", ".join(KINDS)}.')
        s["words"] = [w for w in s.get("says", "").split() if bare(w)]
        if not s["words"]:
            sys.exit(f'Scene {i}: "says" is what the voice says in it.')
    voice_file = work / spec.get("voice", "voice.mp3")
    if not voice_file.is_file():
        sys.exit(f"No voice file: {voice_file}")
    tdir = Path(a.transcripts)
    tdir.mkdir(parents=True, exist_ok=True)
    heard = [w for w in words_of(voice_file, work, tdir, spec.get("language")) if bare(w[0])]
    if not heard:
        sys.exit("No words were heard in the voice file.")
    times, odd = align([w for s in scenes for w in s["words"]], heard)
    for line in odd:
        print(f"WARN {line}: listen to that part.")
    voice = read_voice(voice_file)
    times = snap([w for s in scenes for w in s["words"]], times, voice)
    per_scene, n = [], 0
    for s in scenes:
        per_scene.append(times[n:n + len(s["words"])])
        n += len(s["words"])
    voice, placed = arrange(voice, scenes, per_scene)
    props, sfx = [], []
    for i, (s, p) in enumerate(zip(scenes, placed), 1):
        out, sounds = scene_props(s, p, assets, spec, f"Scene {i} ({s['kind']})")
        props.append(out)
        sfx += sounds
    total = placed[-1]["to"]
    data = {"scenes": props, "total": total, "accent": spec.get("accent", "#ff4f8b"), "gold": spec.get("second", "#ffc83d"),
            "ink": spec.get("ink", "#1f1a3d"), "fontFile": spec.get("font", ""), "folder": a.folder, "doll": assets["doll"]}
    Path(a.out).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    placed_wav = Path(a.voice).with_suffix(".placed.wav")
    with wave.open(str(placed_wav), "wb") as z:
        z.setnchannels(1)
        z.setsampwidth(2)
        z.setframerate(RATE)
        z.writeframes((voice.clip(-1, 1) * 32767).astype("<i2").tobytes())
    mix([(placed_wav, 0.0, total)], [] if a.no_effects else sfx, total, a.voice, "" if a.no_effects else a.audio, work)
    placed_wav.unlink()
    print(f"{len(props)} scenes, {total:.2f} s" + ("." if a.no_effects else f", {len(sfx)} soft sound effects (more than the usual one or "
          "two in 10 seconds: say so)."))
    for p in props:
        print(f"  {p['from']:5.2f}-{p['to']:5.2f}  {p['kind']:7} {' '.join(w[0] for w in p['words'])}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--photos", required=True, help="the folder with the photos")
    p.add_argument("--cut", required=True, help="the folder with their cut-outs")
    p.add_argument("--names", required=True, help="a name for each photo, in order, with commas")
    p.add_argument("--freeze", help="the photo for the freeze (pointing, or the first)")
    p.add_argument("--to", required=True, help="a folder inside the Remotion project's public folder")
    b = sub.add_parser("build")
    b.add_argument("spec")
    b.add_argument("--assets", required=True, help="the folder that prepare wrote")
    b.add_argument("--folder", default="photoreel", help="that folder's path inside public")
    b.add_argument("--out", default="photoreel-props.json")
    b.add_argument("--audio", default="audio.m4a", help="voice and sound effects")
    b.add_argument("--voice", default="voice.m4a", help="the voice alone")
    b.add_argument("--no-effects", action="store_true", help="only the voice")
    b.add_argument("--transcripts", default="transcript")
    b.add_argument("--work", default=".", help="the folder the voice file is relative to")
    a = ap.parse_args()
    prepare(a) if a.cmd == "prepare" else build(a)


if __name__ == "__main__":
    main()
