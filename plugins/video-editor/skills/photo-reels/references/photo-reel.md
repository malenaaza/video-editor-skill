# A photo Reel: six pictures and a voice

Read this when the user wants a fast, funny Reel of themselves without filming, from a few pictures and one voice recording: "make a
Reel with my 6 photos and my voice". It is about 20 seconds: a hook in huge letters, the pictures dropping in, a freeze with their name, a
flight round a turning globe, a chat request and a call to action, and, if they like, themselves as a paper doll in a car, a lift, a video
game and more (step 4). For a longer talk-over Reel with a sticker for each idea, use
`references/cutout-presenter.md`.

## 1. The pictures

Six pictures of the user with different expressions, head and shoulders, the same clothes and light, a plain wall behind: talking, surprised,
worried, smiling, pointing at the camera, laughing. Only the user, or a person who agreed. Three to nine work.

Photos they take are best. If they only have one or two photos, they can make the rest in an image generator such as Google Flow, with
those photos as the reference: **one expression at a time**, 6 to 8 images in total. This prompt was used in Google Flow for a real Reel;
give it to them ready to paste, once per expression:

> Same woman as the reference photos, same face, hair and skin texture. Head and shoulders, facing the camera, plain light grey background,
> soft even light. Expression: [talking with open mouth]. Natural skin with visible pores, no filter.

The expressions: talking with open mouth / surprised, eyebrows up / worried / big smile / pointing at the camera / laughing. Change "woman"
to fit the person. If the clothes change from one image to another, name them in the prompt ("wearing a dark green sweater"). Check every
face against a real photo, and leave out any that doesn't clearly look like them. **Ask how the pictures were made** and remember it for
the script and the AI label (step 6).

Put the pictures in `faces/`, numbered in the order of the names below. If the generator returned one sheet with several faces, split it
first (the first line; `2x3` is 2 columns and 3 rows, so a wide sheet of six is `3x2`). Cut them out without trimming, so both files keep the same size:

```
<cutout python> -I <editor>/scripts/cutout.py sheet.jpg --split 2x3 --split-only --out faces/
<cutout python> -I <editor>/scripts/cutout.py faces/*.png --out cut/
```

**Offer a touch-up before cutting them out,** every time: "Shall I soften fine lines and skin texture a little: light, medium, or leave them?"
(if `my-setup.md` says what they chose before, propose that). Show them the before and after, and save the answer there:

```
<face python> -I <skill>/scripts/softface.py faces/*.png --out soft/ --level light
```

It never changes the shape of the face, and moles, eyes, brows, lips and teeth stay. Then use `soft/` in place of `faces/` in the cutting line above and in `prepare`.
Photos with a transparent background work too, so it can also be done after cutting out.

Then make the stickers. Heads come out the same size and in the same place, so a change of expression doesn't jump:

```
<cutout python> -I <skill>/scripts/photoreel.py prepare --photos faces/ --cut cut/ --names talking,surprised,worried,smiling,pointing,laughing --to remotion/public/photoreel
```

Look at `photoreel-check.png` with the user: the hair, the hands, bits of wall. Keep all of this in the project folder, never in a repository.

## 2. The script and the voice

Six short lines, one per scene, 35 to 45 words in all. Write them with the user in their language, about their own subject, and get them
approved before any voice is made. The kinds of scene can go in another order, repeat or be left out:

| Scene | The line | Example |
|---|---|---|
| `hook` | One word that stops people, then a claim | Wait. I didn't film this video. For a question, the picture stays without a cross: `"cross": false` |
| `photos` | What it is made of | It's just six pictures of me, and my voice. |
| `freeze` | Something, a pause, the name | I can freeze... and introduce myself. |
| `globe` | Something big | I can even fly around the world. |
| `chat` | How it was made | And I made it by typing to Claude. |
| `cta` | One thing to do | Comment SKILL, and I'll send it to you. |

- **It must be true.** Pictures made with AI are "six pictures of me" or "six AI pictures of me", not "six photos I took". Say "comment and I'll
  send it" only if they will.
- **One voice file** with the whole script: recorded on their phone, or generated with their own voice (`references/voice.md`). Paste the
  script with an empty line between the lines, so there is a pause to cut on. The pauses and the volume of each phrase are evened out for you.

## 3. Build

1. Write `spec.json` (the format is at the top of `scripts/photoreel.py`): `says` is each line as it is spoken; `accent` and `font` (a heavy
   one, in `remotion/public/fonts/`) come from the brand in `my-setup.md`.
2. `<speech python> -I <skill>/scripts/photoreel.py build spec.json --assets remotion/public/photoreel` writes `photoreel-props.json`,
   `audio.m4a` (voice and soft sound effects) and `voice.m4a`. A `WARN` names words that were heard differently: check them. The captions show the
   script's spelling, so brand names are right.
3. Once per Remotion project: `npm i d3-geo topojson-client world-atlas` (the globe; ask first), copy `scripts/remotion/PhotoReel.tsx`
   and `<editor>/scripts/remotion/brandFont.ts` into `src/`, and register `PhotoReelComposition` in `src/Root.tsx`.
4. **Show stills first**, one or two per scene: `npx remotion still src/index.ts PhotoReel still.png --frame=N --props=photoreel-props.json`.
   Check that no text touches the face and that accents and capitals are right.
5. Render, then join the sound:

```
npx remotion render src/index.ts PhotoReel out/reel.mp4 --props=photoreel-props.json --codec=h264 --crf=14
ffmpeg -i out/reel.mp4 -i audio.m4a -filter_complex "[0:v]format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]" -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 16 -c:a copy -movflags +faststart reel.mp4
```

## 4. The paper doll (optional)

The user's real face, big, on a small drawn body: it walks in, drives a car, gets shut in a lift, walks a red carpet. It is plainly a
cartoon, which is the joke. It needs a picture of a body **without a head**.

**If they have no body picture, give them the prompt below in the same answer,** ready to copy, with the clothes filled in, and say where to
paste it: Google Flow (https://labs.google/fx/tools/flow), which has free daily credits. Never only say that the body is missing, and don't
offer to make it with a paid generator or a connector that spends credits (Higgsfield, Kling...) unless they ask for it. The same goes
for other outfits and for the expressions of step 1.

This prompt was used in Google Flow, **without** the user's photos as the reference; change the clothes to something they would wear, but keep a high collar or a hood, which hides the join:

> Paper doll body illustration, headless, no head and no neck skin, just the top of a high collar. Slim stylised woman's body with small
> hands and small feet, smooth semi-realistic digital painting, soft shading. Outfit: [green hoodie, light blue wide-leg jeans, white
> sneakers]. One sheet with 6 full-body poses of exactly the same body and outfit, well separated, in 2 rows of 3: 1 standing with arms at the
> sides, 2 waving with one hand, 3 pointing up with one finger, 4 walking to the right with a long step, 5 walking to the right with legs
> passing each other, 6 hands on hips. Plain light grey background, no text, no shadows.

**Offer all the outfits at the start.** A wide wardrobe means a choice for every script, so on the first doll give the whole list below in one
answer: each prompt complete, in its own block, with the clothes already filled in to the user's taste. They make the ones they like (the
first is enough to begin), and each one becomes an `--outfit`. The everyday sheet comes first: for all the others, tell them to attach it as
the reference, so the drawing stays the same. For the first one, use the prompt above.

> Same headless paper doll body and same illustration style as the reference image, with a new outfit: [OUTFIT]. No head and no neck skin, just
> the top of a high collar. One sheet with 6 full-body poses of exactly the same body and outfit, well separated, in 2 rows of 3: 1 standing
> with arms at the sides, 2 waving with one hand, 3 pointing up with one finger, 4 walking to the right with a long step, 5 walking to the
> right with legs passing each other, 6 hands on hips. Plain [BACKGROUND] background, no text, no shadows.

| `--outfit` | [OUTFIT] | [BACKGROUND] | Good for |
|---|---|---|---|
| (the first) | green hoodie, light blue wide-leg jeans, white sneakers | light green | everyday, tutorials |
| `work` | dark green turtleneck, cream wide-leg trousers, gold belt, black heels | light blue | advice, business |
| `dress` | elegant black high-neck dress, long sleeves, thin black belt with a gold buckle, black heels | light grey | red carpet, launches |
| `spy` | the action prompt, with its own poses (Action scenes, below) | light green | helicopter, lasers, countdown |
| `home` | cosy pink pyjamas with a high collar, fluffy white slippers | light green | "me at home", tired, Sunday |
| `sport` | zipped-up burgundy track jacket with a high collar, black leggings, white trainers | light green | challenges, the video game |
| `winter` | camel wool coat, thick red scarf wrapped high round the neck, black trousers, brown boots | light grey | winter, travel, Christmas |
| `beauty` | white high-collar spa tunic, white trousers, white clogs | light blue | the dressing table, products |
| `chef` | white chef's jacket with a high collar, striped apron, black trousers, black clogs | light blue | recipes, "the recipe for..." |
| `detective` | beige trench coat with the collar up, black trousers, black boots | light green | mysteries, "I found out..." |
| `party` | gold sequin high-neck top, black wide-leg trousers, black heels | light blue | New Year, celebrations |

With white shoes or cream clothes, ask for a
plain light green or light blue background. After `prepare` (step 1), with the same `--to`:

```
<face python> -I <skill>/scripts/paperdoll.py bodies.jpg --faces cut/ --names talking,surprised,worried,smiling,pointing,laughing --skip pointing --to remotion/public/photoreel
```

`--skip` leaves out a face with a hand over the hair. Look at `paperdoll-check.png` with the user: the hair, the hands, the join under the chin
(`--chin` moves the head down over the collar, `--head` sizes it) and the last pose, `step`, which is put together for the walk.
The head stays straight, except in `point` and `slip` (hanging by one arm), where it leans away from the raised arm so the hair doesn't cover it.

| Scene | The line | What happens |
|---|---|---|
| `walk` | Hello, or a point to explain | It walks in, then waves, points or puts its hands on its hips on the words you choose. As the last scene, `follow` (`big`, `small`, `handle`) asks people to follow in letters, after the last word: give it `"hold": 2.5`. `place` puts it at `home` (a desk with a laptop) or in the `street`, with a shop whose name is in `shop` (8 characters or fewer), and `"snow": true` |
| `drive` | Two or three short points, then "until..." | Each point passes on a road sign at its word; the car brakes with a screech, and a word in a burst |
| `lift` | Something there is no way out of | The doors close on a worried face with a ding and a thud; a shout and knocks come from inside |
| `carpet` | News, a launch, a number reached | It walks the red carpet and waves to the flashes, with the title over it |
| `tears` | Something that went wrong, told as a joke | It cries fountains from the `cry` word, the water rises and it floats in a rubber ring |
| `pile` | "And suddenly, 300 comments" | Short messages (14 characters or fewer), `heart` and `envelope` fall on it from the `start` word, up to the eyes; or beauty products with no brand: `lipstick`, `cream`, `perfume`, `serum`, `polish`, `spf`, `mascara`, `blush`, `micellar`, `cotton`; or video files (`final_v2.mp4`). With `sweep`, a big manual lands at that word and throws it all away (`book`: the word on the cover) |
| `vanity` | An opinion on products, or two to four short points about beauty | It sits at a dressing table with a lit mirror; at each word a product jumps up with its text and a tick, a cross or a question mark |
| `folders` | How you organise something: two to four places and what goes in each | Folders land on a desk in front of it; at its word each one opens and up to four things drop in (`clip`, `photo`, `logo`, `reel`, a product or a short text), each on its own word if you give one; with `"out": true` they jump out |
| `game` | Two to four steps or tips | It jumps over each one at its word and wins a coin; `title` ends the level at the `at` word |
| `change` | "Me at work, me at home" | It spins at the `at` word into the other clothes, each with its label |
| `bed` | The start or the end of a day, a "get ready with me" | With `alarm`, it pops up from under the duvet while the clock rings, with a `title` if you like. With `off`, it is night: after that word the lamp goes out, it slides down and a sleep mask covers its eyes; `follow` (`big`, `handle`) asks people to follow, with `"hold": 3`. Wear `home` pyjamas, not the towel (the mask goes where the eyes of the doll's own faces are) |

The words need room: 1 s or more between the obstacles of `game`, and about 2 s after the `cry` word (raise `hold`, the seconds a scene stays
after the voice, if the script says there is too little).

**Other clothes.** For each other body sheet from the list above, run the same command with it and a name:
`paperdoll.py bodies-work.jpg ... --outfit work`, with the same faces and `--to`. Then write `"outfit": "work"` in any doll scene, or inside
`before` or `after` in `change`. Without it, the doll wears the first clothes.

**Makeup for the dressier outfits.** When there is a dress, a work suit, a party outfit or a smart coat, offer it: `soft` (rose lips, a little blush, a fine
eyeliner, mascara), which suits `work`, or `glam` (red lips, smoky eyes, a wing, long lashes), which suits `dress` and `party`. Show the before and after first. It is
drawn on the cut-outs, after the touch-up, and `--own-faces` keeps it on that outfit only, so the doll stays natural in the others:

```
<face python> -I <skill>/scripts/softface.py cut/*.png --out cut-glam/ --level none --makeup glam
<face python> -I <skill>/scripts/paperdoll.py bodies-dress.jpg --faces cut-glam/ ... --outfit dress --own-faces
```

**Makeup going on.** In any doll scene, `{"face": "smiling", "say": "mascara", "look": "dress"}` wears the made-up face of another outfit from that word, so the natural face turns
into the made-up one at the dressing table. The outfit needs its own faces (`--own-faces`).

**A day in outfits** ("get ready with me"): `bed` with the alarm in `home` · `change` into `robe` · `vanity` with skincare · `change` into the day's clothes · `walk` at `home` ·
`vanity` with makeup and `look` · `walk` in the `street` · `carpet` as the joke · `vanity` taking it off · `bed` with `off`. About 38 s. Ask what they really do in a day and which
products they really use, and change the scenes to match.

**A towel on the head, a hat.** An outfit whose hair changes needs only one photo of the user, looking straight: with one cut-out and one name, `--own-faces` uses it for
every expression of that outfit. Give two prompts: the body (`robe`: thick white fluffy bathrobe closed high at the neck, belt, white slippers, on light blue) and an edit of
their own photo (same face, skin and light; all the hair inside a white towel turban, ears visible, the whole towel in the picture). Check that it is still their face. A tall
towel leaves the picture: lower `--head` until the warning goes (about 0.285). Clothes and the wall must be off the cut-out before `paperdoll.py`, and the towel whole on both sides, with no bits of neck
beside the chin. When the inside of an open collar comes out grey, paint it in the colour of the drawn hands.

### Everyday life

Ten scenes that work with any outfit. The words you give (`out`, `open`, `at`...) are said in the scene, and the joke happens on them. Every text on
screen comes from the spec, so write it in the user's language. An example of each is at the top of `scripts/photoreel.py`.

| Scene | Good for | What happens |
|---|---|---|
| `shower` | The start of a day, "a new person" | It sings behind the curtain with foam in its hair; at `out` the curtain opens and it stands there in `outfit` (`robe`). `title` if you like |
| `call` | Working from home | A video call; at `open` the picture leaves the screen and shows the desk, with the legs of another outfit (`legs`). `outfit` needs the pose `hips` |
| `fitting` | Choosing clothes, giving marks | The curtain shuts and opens on another outfit at each word, two to six of them, with a `score` in a circle. Leave 0.9 s or more between them |
| `shop` | "I only went in for one thing" | Up to six products fall into the trolley at their words and the total goes up by each `price`; at `at` it stops, with a `shout`. `currency` is "€" if you say nothing; `"currencyFirst": true` writes $20 |
| `unboxing` | A delivery, new products | The box shakes, bursts open at `open`, and up to six products fly out round the face, each with its `text` and at its own word if you give one |
| `split` | Before and after: makeup, a new look | A close-up; at `at` a line crosses it, and it ends half and half. `before` and `after` take a `label` and an `outfit`, a `look` (the made-up face of another outfit) or both |
| `coffee` | "I'm nobody before coffee" | The cup and a battery fill up while it nods off; at `wake` it wakes with a hop |
| `treadmill` | Two to four tips | It runs, and each of the `points` gets its tick on a board at its word; at `at` it stops, with a `title` |
| `dinner` | A bill, a price, a surprise | Dinner by candlelight; at `bill` the bill drops in with `label` and `total` |
| `sofa` | "Five more minutes" | On the sofa with the phone, the clock runs from `start` to `end` and arrives at the word `late`, with a `shout` |

Prices, products and results are said as the user's own: use the ones they give, and don't invent a before and after that isn't true for a product.

### The life of a video editor

Ten scenes for accounts about editing, AI tools or making content. As before, the words are said in the scene and every text comes from the spec.

| Scene | Good for | What happens |
|---|---|---|
| `timeline` | "It cuts the pauses for me" | It walks on three to six `clips`; those with `say` are cut out by scissors at that word, the rest close up and the length goes from `long` to `short` |
| `prompt` | Showing that you just ask for it | `message` (60 characters at most) is typed until `send`, and then six clips that were all over the place go into a row |
| `takes` | "I got it at the first try" | The clapperboard snaps at each word with the `number` you give; at `good` it falls away and `title` appears |
| `rendering` | Waiting | The bar stops at 99 % at `stuck`, night falls, cobwebs grow and a spider comes down; `done` (optional) ends it |
| `crash` | "And I hadn't saved" | The screen goes blue at `crash` with `message`; at `back` (optional) it turns green with `title` |
| `grade` | What editing does | A crooked grey picture; at `at` a switch gives it colour, a zoom and `text` as a caption. `before` and `after` are the labels of the switch |
| `greenscreen` | AI backgrounds, travelling without moving | A green cloth, and then `paris`, `beach`, `moon` or `city` at each word, with a `text` if you like |
| `nocamera` | "I didn't film this" | The camera, the light and the microphone fly off at `away`; pictures of its faces and a voice stay |
| `client` | Jokes for other editors | Up to four `messages` arrive, the coffees pile up and the name of the file grows (`files`, or `final_v2.mp4` and so on) |
| `viral` | Results, the end of a story | The counter shows `start`, and at `at` it runs up to `end` between hearts |

The numbers of `viral` and the lengths of `timeline` are read as true: use the user's real ones, or make it plain that it is a joke or a dream.

### More beauty

| Scene | Good for | What happens |
|---|---|---|
| `facemask` | A quiet moment, or its end | A sheet mask and cucumber; at `ring` (optional) the slices fly off and `shout` appears |
| `routine` | The order of the products | Two to five `steps`, one on top of the other at each word; `night` changes the sun for the moon |
| `shield` | Sun cream, protection | The sun shoots rays, and from `block` they bounce off |
| `balance` | Dear or cheap, this or that | `left` and `right` with a `text` and a `price`; at `at` the `winner` goes down with a crown |
| `podium` | Favourites, a top three | `places` in the order they are said: third, second, first |
| `magnifier` | Reading a label, what to look for | A glass goes down up to five `points` and gives each a tick, a cross or a question mark |
| `expired` | Clearing out | The drawer opens at `open`, and up to four `items` come out with their date (`text`) and go in the bin. Leave 0.85 s or more for each |
| `suitcase` | Trips, minis, "just the basics" | Up to eight `items`; it jumps on the lid at `close`, and at `burst` (optional) everything flies out |
| `wheel` | A choice, three looks | It stops on `result` at `stop`. `look` gives the face of an outfit with its own makeup, `outfit` changes the clothes |
| `live` | Questions from followers | Up to five `questions` with a `name`, hearts, and the people watching from `start` to `end` |

Prices, ingredients and favourites are read as true: ask the user for the real ones and never make them up. Do not say what an ingredient does to the
skin unless the user does. In `live`, use made-up names, not those of real followers, and real numbers or an obvious joke.

### New Year's Eve

| Scene | Good for | What happens |
|---|---|---|
| `grapes` | The Spanish tradition | A stroke, a number and a grape, twelve times between the words `start` and `twelve`; then fireworks and `title`. Leave 3 s or more |
| `newyear` | Any country | The digits turn from `old` to `year` at `at`, two glasses meet and the fireworks start |
| `resolutions` | Humour, goals | Up to five `points` are written on a pad; `mark` yes, no (crossed out) or ask |

Offer the dressiest outfit with its makeup for the first two. If there is none, give a prompt for a party outfit straight away (see the list of outfits).

### A cabin in the snow

| Scene | Good for | What happens |
|---|---|---|
| `cabin` | Arriving, holidays | It stands by the cabin (`name` is on the sign); at `fall` (optional) the snow on the roof buries it up to the neck |
| `fireplace` | Getting cosy | A cold blue room with a window on the snow, until `light` |
| `frozen` | Skin in winter, creams | It shivers, a block of ice closes at `freeze`, and at `thaw` (optional) the `item` breaks it |
| `snowman` | Makeup jokes | `parts` drop into place at their words: eyes, nose, lips, blush, arms, scarf, hat, and also body and head |
| `sled` | Things going too fast | Down the hill, and at `crash` (optional) head first into the snow |
| `snowedin` | "I'm not going out today" | The door opens at `open` on a wall of snow |

Offer a coat for the scenes outside and pyjamas or a tracksuit for those inside.

### At the beauty shop

| Scene | Good for | What happens |
|---|---|---|
| `storefront` | The start of a shopping story | The doors open at `open` and the light pulls it in |
| `swatches` | Comparing lipsticks | Up to five `shades` with their `color` are painted on an arm (`skin` is its colour); `pick` wins at `at` |
| `perfumes` | "One more" | A cloud that grows with each of `sprays` |
| `receipt` | What it all cost | Up to six `items` with a `price`, and the `total` at `at` |
| `bags` | Hauls | Up to seven `bags` land around it |
| `soldout` | The one you wanted | At `gone` somebody's hand takes the last `item`, and `title` stays on the shelf |

### From the app to the shop

| Scene | Good for | What happens |
|---|---|---|
| `shopapp` | Wish lists, ordering | Up to eight `items` go in the bag at their words, and `button` is pressed at `order` |
| `pickup` | Click and collect | The `number` waits on the screen until `ready`, and the bag comes over the counter |
| `appshade` | Virtual try-on | Up to five `shades` on its face in a phone, all of them flattering |
| `imagine` | Falling for a colour nobody has tried | It starts with the shop's app big on the screen (`name`); it sees each of `shades` there, and in a thought bubble it looks wonderful. Use it instead of `appshade` when the user doesn't try colours on in the app |
| `mirror` | Real try-on | The same in the shop's mirror, with a `mark` for each |
| `reality` | "What I ordered, what I got" | `left` alone, and from `at` also `right`, side by side |
| `wipe` | Long-lasting lipstick, regrets | The `color` spreads with each of `rubs` |
| `checkout` | The happy end | It pays at `pay` with the good shade still on (`wears`), the bag comes out, and `follow` ends the video |

A story that works: `imagine` → `mirror` (all "no") → `reality` → `wipe` → `mirror` again with one unexpected shade (twice with the same `text`: "ask", and then "yes" at its word) → `checkout`.

A shade has `lips`, `lids`, `cheeks` and `skin` (foundation), one or more. For a flattering one take colours near the natural ones (lips `#c9304f`,
cheeks `#f08bab`); for a disaster, loud ones (lips `#ff6a13`, lids `#2563ff`, skin `#e8812f`). The joke is the colour or the lighting, never the person's
features. With `mark` "no" on a real product, the user must have tried it: otherwise leave its name out. If photoreel.py says that the doll was made
before colours could be tried on, make it again with paperdoll.py, the first clothes and then each outfit, with the same pictures and names.

The name of the shop is written in plain letters: never copy a brand's logo or its stores. The prices, the shades and their names must be real, and add
up to the total. If the shop or a brand paid for the video or gave the products, the user has to say so (Instagram's paid partnership label).

### Action scenes, like in a spy film

| Scene | The line | What happens |
|---|---|---|
| `fuse` | The opening: "Your mission today..." | A spark burns along a fuse under quick glimpses of the faces, and `title` explodes at the `at` word, with a hiss and a soft boom. It uses the photos, so it works without a doll |
| `helicopter` | Something you hold on for | It hangs from a helicopter over a city; at the `slip` word a hand lets go, with a `shout`, and it holds on again. The rotor sounds quietly under the voice |
| `lasers` | Something done without being noticed | It comes down on a cable between laser beams and stops just above the floor at the `stop` word |
| `countdown` | A deadline, or a choice between two things | The timer runs down, and at the `cut` word the scissors cut the first of the two `wires`: 00:01 |
| `mask` | "Who did it? ...", an answer nobody expects | At the `pull` word its face stretches off like a rubber mask, with another of the user's own faces under it |

`helicopter` needs an outfit with the poses `hang` and `slip`, and `lasers` looks best with `star`. This prompt was used in Google Flow with
the first body sheet as the reference; it often takes two or three tries, so ask for a few and use the one with loose legs and closed hands:

> Same headless paper doll body and same illustration style as the reference image, with a new outfit: fitted black tactical jacket with a
> high collar, black trousers, black gloves, black boots, a thin black harness with a silver buckle. No head and no neck skin, just the top
> of the collar. One sheet with 6 full-body poses of exactly the same body and outfit, seen from the front, well separated, in 2 rows of 3:
> 1 standing with arms at the sides, 2 hanging from above with both arms stretched straight up in a very wide V, hands closed as if gripping
> a bar, legs dangling, 3 hanging from one hand, that arm stretched up and far out to the side, the other arm loose, legs kicking, 4 floating
> like a star, arms and legs spread wide, 5 running to the right with a very long step, 6 crouching with one knee on the floor and one hand
> touching the floor. Do not draw any bar, rope or background objects. Plain light green background, no text, no shadows.

Add it with `--outfit spy --poses stand,hang,slip,star,run,crouch`. The arms of `hang` and `slip` are made longer, so the hands show above
the hair. Make it a spy film of their own: no film's name, logo or music. The countdown is a timer with wires, not a bomb: keep it a joke.

Use one or two in a Reel. Take only the idea from another creator's video, never their jokes, set or exact scenes. The flashes on the
carpet are small and soft on purpose (strong full-screen flashing can hurt people with photosensitive epilepsy): don't make them stronger.

## 5. Check

As for every export: `<editor>/scripts/checkexport.py`, frames of every scene, and a new transcription of the finished file. If a word is heard differently
there but not in the voice alone, a sound effect covers it: move the scene's `hold`, or use `--no-effects`. Say that you haven't heard it.

## 6. Before posting

- **The AI label** of the platform, when the voice or the pictures were made with AI.
- No music is added. They can put a trending sound very low in the app.
- The freeze line after the pause has no captions, because the name takes their place.
