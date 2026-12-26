// A fast vertical Reel made from a few photos of the presenter and one voice file, with several kinds of scene: a hook in huge
// letters, the photos dropping in, a freeze with the name, a flight round a turning globe, a chat request and a call to action.
// More are for the paper doll of paperdoll.py (the real face on a small drawn body), for a beauty channel: walking in, a red carpet
// with camera flashes, crying until it floats, a pile of products or messages falling on it, a dressing table, a change of clothes, and
// in bed at the start or the end of the day.
// Every text, colour and time comes from props written by `photoreel.py build`, so this file only draws: never edit it for one
// video. 1080x1920 at 30 fps; the top 205 px and the bottom 320 px have no text, for the apps' own buttons.
//
// It needs three small packages for the globe (free licences): npm i d3-geo topojson-client world-atlas
// Copy it with brandFont.ts into the Remotion project's src folder and register it in src/Root.tsx:
//   import { PhotoReelComposition } from "./PhotoReel";
//   ... <PhotoReelComposition />
// Render (silent; mix the audio afterwards, references/photo-reel.md):
//   npx remotion render src/index.ts PhotoReel out/reel.mp4 --props=photoreel-props.json --codec=h264 --crf=14
import React from "react";
import { AbsoluteFill, Composition, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
// @ts-ignore (these packages have no types of their own)
import { geoGraticule10, geoOrthographic, geoPath } from "d3-geo";
// @ts-ignore
import { feature } from "topojson-client";
// @ts-ignore
import land from "world-atlas/land-110m.json";
import { useBrandFont } from "./brandFont";

type Word = [string, number, number];
type Face = { face: string; at: number; pose?: string; look?: string };
type Clothes = { hands: string[]; walk: string[]; tilts?: Record<string, number>; ownFaces?: boolean };
type DollInfo = Clothes & { size: number[]; neck: number[]; foot: number; eyes?: Record<string, number[][]>; outfits?: Record<string, Clothes> };
export type PhotoScene = { kind: string; from: number; to: number; words: Word[]; faces?: Face[]; [k: string]: any };
export type PhotoReelProps = {
  scenes: PhotoScene[]; total: number; folder: string; accent: string; gold: string; ink: string; fontFile?: string; doll?: DollInfo | null;
};
type Look = { accent: string; gold: string; ink: string; src: (n: string) => string; font: React.CSSProperties; doll?: DollInfo | null };
type SceneProps = { s: PhotoScene; t: number; k: Look };

const NIGHT = "#1b1030";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const pop = (t: number, at: number, damping = 11, stiffness = 170) =>
  t < at ? 0 : spring({ frame: (t - at) * 30, fps: 30, config: { damping, stiffness, mass: 0.7 } });
const ramp = (t: number, a: number, b: number, easing = Easing.inOut(Easing.cubic)) => interpolate(t, [a, b], [0, 1], { ...clamp, easing });
const tint = (color: string, part: number) => `color-mix(in srgb, ${color} ${part}%, white)`;
const EDGE = "drop-shadow(5px 0 0 #fff) drop-shadow(-5px 0 0 #fff) drop-shadow(0 5px 0 #fff) drop-shadow(0 -5px 0 #fff) drop-shadow(0 14px 14px rgba(30,15,50,.3))";
// the size at which a line fits (heavy fonts: a capital is about 0.76 of the size wide, a small letter 0.62)
const fit = (text: string, width: number, max: number) =>
  Math.min(max, width / Math.max(0.1, Array.from(text).reduce((n, c) => n + (c === " " ? 0.4 : /[a-z.,;:!¡'|ñáéíóú]/.test(c) ? 0.62 : 0.76), 0)));
// one size for texts that are seen together: the one at which the longest fits
const fitAll = (texts: string[], width: number, max: number) => Math.min(...texts.map((q) => fit(q, width, max)));
const speaking = (words: Word[], t: number) => words.some(([, a, b]) => t >= a - 0.03 && t <= b + 0.06);

const Big: React.FC<{ k: Look; size: number; color?: string; edge?: string; children: React.ReactNode }> = ({ k, size, color, edge = "#fff", children }) => (
  <div style={{ ...k.font, fontSize: size, lineHeight: 1, color: color ?? k.ink, letterSpacing: -size * 0.02, wordSpacing: "0.14em", whiteSpace: "nowrap", WebkitTextStroke: `${size * 0.16}px ${edge}`, paintOrder: "stroke fill" as any }}>{children}</div>
);
const Row: React.FC<{ top: number; move?: string; children: React.ReactNode }> = ({ top, move, children }) => (
  <div style={{ position: "absolute", top, left: 0, width: "100%", display: "flex", justifyContent: "center", transform: move }}>{children}</div>
);
const Rays: React.FC<{ a: string; b: string; t: number }> = ({ a, b, t }) => (
  <AbsoluteFill style={{ background: `repeating-conic-gradient(from ${t * 7}deg at 540px 1250px, ${a} 0 10deg, ${b} 10deg 20deg)` }} />
);

// The presenter: a small squash on each new expression, and movement only while the voice is heard. `hair` is where the hair starts.
const Presenter: React.FC<SceneProps & { hair: number; still?: boolean }> = ({ s, t, k, hair, still }) => {
  const faces = s.faces ?? [];
  const now = [...faces].reverse().find((f) => t >= f.at) ?? faces[0];
  if (!now) return null;
  const since = t - now.at, squash = since >= 0 && since < 0.35 ? Math.sin((since / 0.35) * Math.PI) * 0.045 : 0;
  const talk = speaking(s.words, t) ? 1 : 0, enter = still ? 1 : pop(t, s.from - 0.05, 12, 130);
  return (
    <Img src={k.src(now.face + ".png")} style={{
      position: "absolute", left: -40, top: hair - 60, width: 1160, maxWidth: "none", transformOrigin: "50% 90%",
      transform: `translateY(${(1 - enter) * 1100}px) rotate(${Math.sin(t * 2.1) * 1.3 + talk * Math.sin(t * 11) * 0.7}deg) scale(${1 + squash}, ${1 - squash + talk * Math.abs(Math.sin(t * 9)) * 0.018})`,
    }} />
  );
};

const Captions: React.FC<{ words: Word[]; t: number; k: Look; top: number; size?: number; dark?: boolean }> = ({ words, t, k, top, size = 84, dark }) => {
  const lines: Word[][] = [];
  let line: Word[] = [];
  words.forEach((w) => {
    if (line.length && (line.length >= 4 || [...line, w].map((q) => q[0]).join(" ").length > 19)) { lines.push(line); line = []; }
    line.push(w);
    if (/[,.;:!?…]$/.test(w[0])) { lines.push(line); line = []; }
  });
  if (line.length) lines.push(line);
  const i = lines.findIndex((l, j) => t >= l[0][1] - 0.05 && t < Math.min(lines[j + 1]?.[0][1] ?? Infinity, l[l.length - 1][2] + 0.65) - 0.05);
  if (i < 0) return null;
  const shown = lines[i].map(([w]) => w.replace(/[.,;:…]+$/, ""));
  const px = fit(shown.join(" "), 900, size);          // Instagram cuts about 55 px from each side on a tall phone
  return (
    <Row top={top} move={`scale(${0.86 + 0.14 * pop(t, lines[i][0][1] - 0.05, 13, 240)})`}>
      <div style={{ display: "flex", gap: px * 0.26 }}>
        {lines[i].map(([, at], n) => (
          <Big key={n} k={k} size={px} color={t >= at - 0.03 ? (dark ? k.gold : k.accent) : dark ? "#fff" : k.ink} edge={dark ? NIGHT : "#fff"}>{shown[n]}</Big>
        ))}
      </div>
    </Row>
  );
};

const Camera: React.FC = () => (
  <svg width="430" height="330" viewBox="0 0 430 330">
    <rect x="110" y="8" width="190" height="80" rx="20" fill="#1f1a3d" /><rect x="10" y="56" width="410" height="264" rx="46" fill="#3a3270" />
    <rect x="10" y="110" width="410" height="60" fill="#4d4391" /><circle cx="215" cy="192" r="104" fill="#fff" /><circle cx="215" cy="192" r="84" fill="#1f1a3d" />
    <circle cx="215" cy="192" r="52" fill="#6f8bff" /><circle cx="190" cy="166" r="17" fill="#fff" /><circle cx="368" cy="92" r="15" fill="#ff5b5b" />
  </svg>
);

const Hook: React.FC<SceneProps> = ({ s, t, k }) => {
  const u = t - s.from, shake = u < 0.5 ? Math.sin(u * 70) * 14 * (1 - u / 0.5) : 0;
  const strokes = [[20, 10, 410, 320, 0], [410, 10, 20, 320, 0.16]];
  return (
    <AbsoluteFill>
      <Rays t={t} a={tint(k.accent, 28)} b={tint(k.accent, 16)} />
      <AbsoluteFill style={{ transform: `translateX(${shake}px)` }}>
        {t < s.until ? (
          <Row top={s.title.includes("\n") ? 330 : 400} move={`scale(${1.5 - 0.5 * ramp(u, 0, 0.16)}) rotate(-5deg)`}><div style={{ display: "flex", flexDirection: "column", alignItems: "center", lineHeight: 1 }}>{(s.title as string).split("\n").map((l, i, all) => <Big key={i} k={k} size={Math.min(...all.map((q) => fit(q, 900, 200)))} color={k.accent}>{l}</Big>)}</div></Row>
        ) : (
          <div style={{ position: "absolute", left: 325, top: 265, width: 430, height: 330, transform: `scale(${pop(t, s.until)}) rotate(-6deg)`, filter: EDGE }}>
            {PRODUCTS[s.icon] ? <div style={{ display: "flex", justifyContent: "center", margin: "-65px -100px" }}><Product what={s.icon} k={k} n={1} high={460} /></div> : s.icon ? <div style={{ fontSize: 270, lineHeight: "330px", textAlign: "center" }}>{s.icon}</div> : <Camera />}
            <svg width="430" height="330" style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
              {s.cross !== null && strokes.map(([a, b, c, d, wait], i) => {
                const g = ramp(t, s.cross + wait, s.cross + wait + 0.2);
                return g > 0 && <line key={i} x1={a} y1={b} x2={a + (c - a) * g} y2={b + (d - b) * g} stroke="#ff3355" strokeWidth="40" strokeLinecap="round" />;
              })}
            </svg>
          </div>
        )}
        <Presenter s={s} t={t} k={k} hair={835} still={s.from === 0} />
        {t >= s.until - 0.05 && <Captions words={s.words.filter((w) => w[1] >= s.until - 0.05)} t={t} k={k} top={690} />}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Photos: React.FC<SceneProps> = ({ s, t, k }) => {
  const n = s.drops.length, cols = n === 4 ? 2 : 3, rows = Math.ceil(n / cols), pitch = rows > 2 ? 335 : 510, w = cols === 2 ? 380 : 310;
  const high = rows > 2 ? 225 : 336, first = 225 + (rows === 1 ? 250 : 0), loud = speaking(s.words, t) ? 1 : 0.35;
  return (
    <AbsoluteFill style={{ backgroundColor: "#d7c8f5", backgroundImage: "linear-gradient(rgba(255,255,255,.4) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.4) 2px,transparent 2px)", backgroundSize: "72px 72px", backgroundPosition: `${t * 20}px ${t * 20}px` }}>
      {s.drops.map((d: { photo: string; at: number }, i: number) => {
        const g = ramp(t, d.at, d.at + 0.24, Easing.out(Easing.back(1.3))), row = Math.floor(i / cols), inRow = Math.min(cols, n - row * cols), col = i % cols;
        const dance = s.wave && t > s.wave ? -10 * Math.sin((t - s.wave) * 9 + i) : 0;
        return g > 0 && (
          <div key={i} style={{ position: "absolute", left: 540 + (col - (inRow - 1) / 2) * (w + 18) - w / 2, top: first + row * pitch + [20, -15, 25, 5][i % 4], width: w, boxSizing: "border-box", background: "#fff", padding: "14px 14px 54px", borderRadius: 8, boxShadow: `0 ${10 + 60 * (1 - g)}px ${22 + 50 * Math.max(0, 1 - g)}px rgba(40,20,80,.3)`, opacity: Math.min(1, g * 3), transform: `translateY(${dance}px) scale(${2.4 - 1.4 * g}) rotate(${[-7, 4, 8, 5, -5, -8, 6, -4, 5][i % 9] + (1 - g) * 28}deg)` }}>
            <Img src={k.src(d.photo + "-photo.jpg")} style={{ width: "100%", height: high, objectFit: "cover", objectPosition: "50% 30%", display: "block" }} />
            <div style={{ ...k.font, position: "absolute", bottom: 4, right: 18, fontSize: 34, color: k.accent }}>{i + 1}</div>
          </div>
        );
      })}
      <Captions words={s.words} t={t} k={k} top={1240} size={92} />
      {s.wave && t >= s.wave && (
        <div style={{ position: "absolute", left: 140, width: 800, top: 1380, height: 180, background: "#fff", borderRadius: 90, boxShadow: "0 16px 30px rgba(40,20,80,.25)", display: "flex", alignItems: "center", justifyContent: "center", gap: 11, transform: `scale(${pop(t, s.wave)})` }}>
          {Array.from({ length: 32 }, (_, i) => (
            <div key={i} style={{ width: 11, borderRadius: 8, background: i % 3 ? k.accent : k.ink, height: 16 + 135 * loud * Math.abs(Math.sin(i * 1.7 + t * 13) * Math.cos(i * 0.6 - t * 5)) * Math.sin(((i + 1) / 33) * Math.PI) }} />
          ))}
        </div>
      )}
    </AbsoluteFill>
  );
};

const Freeze: React.FC<SceneProps> = ({ s, t, k }) => {
  const F = s.freeze, out = s.to - 0.28, on = t >= F, back = ramp(t, out, s.to), dark = on ? ramp(t, F, F + 0.25) * (1 - back) : 0;
  const lift = on ? pop(t, F, 10, 150) * (1 - back) : 0, u = Math.min(t, F) - s.from, drift = on ? (t - F) * 0.012 : 0;
  const sway = `scale(${1.02 + u * 0.035}) rotate(${Math.sin(u * 5) * 0.9}deg) translateX(${Math.sin(u * 4) * 9}px)`;
  const later = s.words.filter((w) => w[1] >= F), long = later.length > 2;        // a whole phrase after the freeze: it is captioned too
  const size = fit(s.name, 900, long ? 168 : 214), top = Math.max(236, s.hair - (long ? 260 : 170) - size - (s.handle ? 100 : 0));
  return (
    <AbsoluteFill style={{ background: "#3a2a4c", overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `${sway} scale(${1 + drift * 2.4})`, transformOrigin: "50% 80%" }}>
        <Img src={k.src("freeze.jpg")} style={{ width: 1080 }} />
        <AbsoluteFill style={{ opacity: dark }}>
          <Img src={k.src("freeze-dark.jpg")} style={{ width: 1080, transform: "scale(1.05)" }} />
          <AbsoluteFill style={{ background: `linear-gradient(${k.accent},#5b2bd6)`, mixBlendMode: "soft-light", opacity: 0.9 }} />
          <AbsoluteFill style={{ background: "repeating-linear-gradient(115deg,rgba(255,255,255,.07) 0 46px,transparent 46px 130px)", backgroundPosition: `${(t - F) * 90}px 0` }} />
        </AbsoluteFill>
      </AbsoluteFill>
      {on && <Img src={k.src("freeze-cut.png")} style={{ position: "absolute", width: 1080, left: 0, top: 0, opacity: 1 - ramp(t, s.to - 0.08, s.to), transformOrigin: "50% 100%", transform: `${sway} scale(${1 + lift * 0.05 + drift})` }} />}
      {!on && <Captions words={s.words.filter((w) => w[1] < F)} t={t} k={k} top={s.hair - 260} size={92} />}
      {t >= s.label && (
        <div style={{ position: "absolute", top, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", transform: `translateX(${(pop(t, s.label, 12, 150) - 1) * 1200 + back * 1300 + (t - s.label) * 9}px) rotate(-4deg)` }}>
          <Big k={k} size={size} color="#fff" edge={NIGHT}>{s.name}</Big>
          {s.handle && <div style={{ ...k.font, marginTop: 4, background: k.accent, color: "#fff", fontSize: fit(s.handle, 760, 54), padding: "12px 44px", borderRadius: 60, transform: `scale(${pop(t, s.label + 0.4)})`, boxShadow: "0 10px 24px rgba(0,0,0,.35)" }}>{s.handle}</div>}
        </div>
      )}
      {on && long && t < out && <Captions words={later} t={t} k={k} top={top + size + (s.handle ? 122 : 30)} size={76} dark />}
      {on && <AbsoluteFill style={{ background: "#fff", opacity: 0.9 * (1 - ramp(t, F, F + 0.16)) }} />}
    </AbsoluteFill>
  );
};

const LAND: any = feature(land as any, (land as any).objects.land), GRID = geoGraticule10();
const Earth: React.FC<{ turn: number; r: number }> = ({ turn, r }) => {
  const path = geoPath(geoOrthographic().scale(r).translate([r, r]).rotate([25 - turn, -16]).clipAngle(90));
  return (
    <svg width={2 * r} height={2 * r} style={{ overflow: "visible", filter: "drop-shadow(0 26px 30px rgba(0,0,0,.4))" }}>
      <defs>
        <radialGradient id="pr-sea" cx=".34" cy=".3" r=".8"><stop offset="0" stopColor="#8fdcff" /><stop offset=".6" stopColor="#38a4ec" /><stop offset="1" stopColor="#1661b8" /></radialGradient>
        <radialGradient id="pr-shade" cx=".34" cy=".3" r=".78"><stop offset=".55" stopColor="#0a1c50" stopOpacity="0" /><stop offset="1" stopColor="#0a1c50" stopOpacity=".5" /></radialGradient>
      </defs>
      <circle cx={r} cy={r} r={r + 8} fill="#fff" /><circle cx={r} cy={r} r={r} fill="url(#pr-sea)" />
      <path d={path(GRID) ?? ""} fill="none" stroke="#fff" strokeOpacity=".22" strokeWidth="2" />
      <path d={path(LAND) ?? ""} fill="#6fcf74" stroke="#3d9b52" strokeWidth="2.5" strokeLinejoin="round" />
      <circle cx={r} cy={r} r={r} fill="url(#pr-shade)" />
    </svg>
  );
};
const Plane: React.FC<{ t: number; face?: string; k: Look }> = ({ t, face, k }) => (
  <div style={{ position: "relative", width: 560, height: 470 }}>
    <svg width="560" height="470" style={{ position: "absolute", overflow: "visible" }}><path d="M30 215 L10 120 Q8 104 26 104 L64 104 Q78 104 86 118 L140 225Z" fill={k.accent} /></svg>
    <div style={{ position: "absolute", left: 114, top: -112, width: 330, height: 356, overflow: "hidden" }}>{face && <Img src={k.src(face + ".png")} style={{ width: 330, maxWidth: "none" }} />}</div>
    <svg width="560" height="470" style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
      <path d="M22 212 Q90 232 150 236 L412 236 Q500 240 512 306 Q500 372 400 380 L230 380 Q90 366 22 212Z" fill={k.accent} />
      <path d="M60 274 Q150 330 260 334 L509 322 Q494 372 400 380 L230 380 Q122 370 60 274Z" fill="#fff" opacity=".92" />
      <rect x="112" y="224" width="334" height="30" rx="15" fill={`color-mix(in srgb, ${k.accent} 60%, #3c0028)`} /><path d="M436 230 Q466 182 480 176 L486 238Z" fill="#c9f0ff" opacity=".9" stroke="#fff" strokeWidth="5" />
      <path d="M205 306 L372 306 Q392 306 382 324 L322 408 Q312 422 292 422 L190 422 Q168 422 176 404Z" fill={k.gold} />
      <circle cx="516" cy="306" r="23" fill={k.ink} /><ellipse cx="528" cy="306" rx="11" ry={30 + 78 * Math.abs(Math.sin(t * 34))} fill="#fff" opacity=".85" />
    </svg>
  </div>
);
const Globe: React.FC<SceneProps> = ({ s, t, k }) => {
  const r = 300, cx = 540, cy = 780, tilt = (-13 * Math.PI) / 180, long = s.to - s.from;
  const angle = (q: number) => Math.PI * 1.22 - ((q - s.from - 0.15) / long) * 2.75 * Math.PI;     // a turn and a third in the scene
  const spot = (a: number) => {
    const x = 318 * Math.cos(a), y = 165 * Math.sin(a);
    return { x: cx + x * Math.cos(tilt) - y * Math.sin(tilt), y: cy + 25 + x * Math.sin(tilt) + y * Math.cos(tilt), front: Math.sin(a) };
  };
  const a = angle(t), p = spot(a), near = 0.5 + 0.31 * (p.front + 1), face = [...(s.faces ?? [])].reverse().find((f) => t >= f.at) ?? s.faces?.[0];
  const trail = (front: boolean) => (
    <svg width="1080" height="1920" style={{ position: "absolute" }}>
      {Array.from({ length: 40 }, (_, i) => {
        const q = t - i * 0.032 - 0.1;
        if (q - 0.035 < s.from + 0.1) return null;
        const m = spot(angle(q)), n = spot(angle(q - 0.035));
        return m.front >= 0 === front && <line key={i} x1={m.x} y1={m.y + 30} x2={n.x} y2={n.y + 30} stroke={k.gold} strokeWidth={24 * (1 - i / 40)} strokeLinecap="round" />;
      })}
    </svg>
  );
  const flight = (
    <div style={{ position: "absolute", left: p.x - 280, top: p.y - 270, filter: `brightness(${Math.min(1, 0.8 + 0.2 * near)}) ${EDGE}`, transform: `scale(${near * pop(t, s.from + 0.1)}) rotate(${-7 + Math.sin(t * 5) * 3}deg) scaleX(${Math.max(-1, Math.min(1, Math.sin(a) * 4.5))})` }}>
      <Plane t={t} face={face?.face} k={k} />
    </div>
  );
  const cloud = (x: number, y: number, size: number, speed: number) => (
    <svg key={x} width="300" height="130" style={{ position: "absolute", left: ((x + t * speed) % 1500) - 300, top: y, transform: `scale(${size})`, opacity: 0.92 }}><path d="M40 120 Q0 120 6 86 Q14 58 48 64 Q56 14 108 18 Q148 20 160 52 Q206 30 230 70 Q284 66 284 98 Q282 120 254 120Z" fill="#fff" /></svg>
  );
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#4b2fb8,#a25be0 45%,#ff9cc0)" }}>
      {Array.from({ length: 34 }, (_, i) => <div key={i} style={{ position: "absolute", left: (i * 397) % 1080, top: (i * 211) % 900, width: 5 + (i % 3) * 3, height: 5 + (i % 3) * 3, borderRadius: 9, background: "#fff", opacity: 0.3 + 0.6 * Math.abs(Math.sin(t * 2 + i)) }} />)}
      {cloud(200, 330, 0.8, 40)}{cloud(900, 1130, 1.1, 60)}{cloud(480, 1560, 1.5, 85)}
      {trail(false)}{p.front < 0 && flight}
      <div style={{ position: "absolute", left: cx - r, top: cy - r, transform: `scale(${pop(t, s.from + 0.02, 13, 120)})` }}><Earth turn={(t - s.from) * 42} r={r} /></div>
      {trail(true)}{p.front >= 0 && flight}
      <Captions words={s.words} t={t} k={k} top={1345} size={96} dark />
    </AbsoluteFill>
  );
};

const Chat: React.FC<SceneProps> = ({ s, t, k }) => {
  const letters = Array.from(s.message as string), n = Math.max(0, Math.floor((t - s.from - 0.3) / 0.03));
  return (
    <AbsoluteFill>
      <Rays t={t} a="#c9ecff" b="#e2f5ff" />
      <div style={{ position: "absolute", left: 90, top: 250, width: 900, background: "#fff", borderRadius: 52, padding: "34px 40px 40px", boxSizing: "border-box", boxShadow: "0 22px 46px rgba(30,40,90,.25)", transform: `scale(${pop(t, s.from + 0.02)}) rotate(-1.5deg)` }}>
        <div style={{ ...k.font, display: "flex", alignItems: "center", gap: 16, fontSize: 38, color: k.ink, marginBottom: 20 }}><div style={{ width: 26, height: 26, borderRadius: 13, background: "#e07a50" }} />{s.who}</div>
        <div style={{ ...k.font, background: "#ece7ff", borderRadius: 32, padding: "22px 30px", fontSize: 44, lineHeight: 1.3, color: k.ink, height: 160, boxSizing: "border-box" }}>
          {letters.slice(0, n).join("")}{n < letters.length + 6 && <span style={{ color: k.accent }}>|</span>}
        </div>
        <div style={{ ...k.font, marginTop: 20, display: "inline-block", minHeight: 60, background: "#d6f6df", color: "#1b6a3a", borderRadius: 32, padding: "14px 32px", boxSizing: "border-box", fontSize: 42, lineHeight: 1.2, transformOrigin: "left center", transform: `scale(${s.reply ? pop(t, s.replyAt) : 0})` }}>{s.reply}</div>
      </div>
      <Presenter s={s} t={t} k={k} hair={915} />
      <Captions words={s.words} t={t} k={k} top={775} size={80} />
    </AbsoluteFill>
  );
};

const CallToAction: React.FC<SceneProps> = ({ s, t, k }) => {
  const [one, two, three] = s.lines as { text: string; at: number }[], u = t - two.at, beat = 1 + 0.035 * Math.max(0, Math.sin(u * 8)) * (u > 0.4 ? 1 : 0);
  return (
    <AbsoluteFill>
      <Rays t={t} a={k.accent} b={tint(k.accent, 84)} />
      {u > 0 && Array.from({ length: 46 }, (_, i) => {
        const v = Math.max(0, u - (i % 7) * 0.05);
        const x = 540 + Math.cos(i * 2.4) * (260 + (i % 5) * 110) * Math.min(1, v * 2.2), y = 560 - 420 * Math.abs(Math.sin(i * 1.3)) * Math.min(1, v * 2.6) + 230 * v * v + 90 * v;
        return v > 0 && <div key={i} style={{ position: "absolute", left: x, top: y, width: 20, height: 32, borderRadius: 5, background: [k.gold, "#fff", "#7ce0ff", "#8c5bff"][i % 4], transform: `rotate(${i * 40 + v * 260}deg) scaleX(${Math.cos(v * 8 + i)})` }} />;
      })}
      <Row top={s.handle ? 312 : 262} move={`scale(${pop(t, one.at - 0.05)})`}><Big k={k} size={fit(one.text, 900, 104)} color="#fff" edge={NIGHT}>{one.text}</Big></Row>
      <Row top={s.handle ? 424 : 398}>
        <div style={{ position: "relative", background: "#fff", borderRadius: 60, padding: "26px 70px 30px", boxShadow: "0 24px 44px rgba(80,0,40,.35)", transform: `scale(${pop(t, two.at - 0.04, 9, 170) * beat}) rotate(-3deg)` }}>
          <Big k={k} size={fit(two.text, 740, 198)} color={k.accent} edge="transparent">{two.text}</Big>
          <svg width="90" height="70" style={{ position: "absolute", left: 120, bottom: -56 }}><path d="M0 0 L84 0 L16 66Z" fill="#fff" /></svg>
        </div>
      </Row>
      <Row top={s.handle ? 762 : 745} move={`scale(${pop(t, three.at - 0.05)})`}><Big k={k} size={fit(three.text, 900, 96)} color={k.gold} edge={NIGHT}>{three.text}</Big></Row>
      <Presenter s={s} t={t} k={k} hair={905} />
      {s.handle && <Row top={228} move={`scale(${pop(t, three.at + 0.35)})`}><div style={{ ...k.font, background: "#fff", color: k.ink, fontSize: fit(s.handle, 700, 46), lineHeight: 1.1, padding: "10px 40px", borderRadius: 60, boxShadow: "0 10px 24px rgba(80,0,40,.35)" }}>{s.handle}</div></Row>}
    </AbsoluteFill>
  );
};

// ---- the paper doll ----------------------------------------------------------------------------------------------

// how far the head leans in a pose, so the hair doesn't cover a raised arm (paperdoll.py works it out)
const restTilt = (d: DollInfo, pose: string, outfit?: string) => (outfit && d.outfits?.[outfit] ? d.outfits[outfit] : d).tilts?.[pose] ?? 0;
// an outfit can have its own faces, with makeup
const headOf = (d: DollInfo, face: string, outfit?: string) => face.includes("/") ? `head-${face.replace("/", "-")}` : `head-${outfit && d.outfits?.[outfit]?.ownFaces ? outfit + "-" : ""}${face}`;
// One pose with one head, its feet at (x, foot). The white edges go under everything, so the join under the chin stays clean.
const Doll: React.FC<{ k: Look; face: string; pose: string; x: number; foot: number; size: number; tilt?: number; lean?: number; squash?: number; shadow?: boolean; outfit?: string; spin?: number; over?: React.ReactNode; low?: number; free?: boolean }> = ({ k, face, pose, x, foot, size, tilt = 0, lean = 0, squash = 0, shadow = true, outfit, spin = 1, over, low = 0, free }) => {
  const d = k.doll;
  if (!d) return null;
  const [w, h] = d.size, [nx, ny] = d.neck;
  const full: React.CSSProperties = { position: "absolute", left: 0, top: 0, width: w, height: h, maxWidth: "none" };
  const rest = restTilt(d, pose, outfit), head = headOf(d, face, outfit);
  const turn: React.CSSProperties = { ...full, transform: `translateY(${low}px) rotate(${rest + tilt}deg)`, transformOrigin: `${nx}px ${ny + 20}px` };
  const tag = outfit ? outfit + "-" : "", hands = (outfit && d.outfits?.[outfit] ? d.outfits[outfit] : d).hands;
  const body = k.src(`doll-${tag}${pose}.png`), mask = `url(${body})`;
  return (
    <div style={{ position: "absolute", left: x - nx, top: foot - d.foot, width: w, height: h, transformOrigin: `${nx}px ${d.foot}px`, transform: `scale(${size}) rotate(${lean}deg) scale(${(1 + squash) * spin}, ${1 - squash})` }}>
      {shadow && <div style={{ position: "absolute", left: nx - 170, top: d.foot - 26, width: 350, height: 52, borderRadius: "50%", background: "radial-gradient(closest-side, rgba(40,20,60,.45), rgba(40,20,60,0))" }} />}
      <Img src={k.src(`doll-${tag}${pose}-edge.png`)} style={full} /><Img src={k.src(`${head}-edge.png`)} style={turn} />
      <Img src={body} style={full} />
      <div style={{ ...full, WebkitMaskImage: mask, maskImage: mask, WebkitMaskSize: "100% 100%", maskSize: "100% 100%" }}><Img src={k.src(`${head}-shade.png`)} style={turn} /></div>
      <Img src={k.src(`${head}.png`)} style={turn} />
      {over && <div style={turn}>{over}</div>}
      {!free && hands.includes(pose) && <Img src={k.src(`doll-${tag}${pose}-hand.png`)} style={full} />}
    </div>
  );
};
// (with `look`, the face of another outfit: its makeup)
const faceNow = (s: PhotoScene, t: number) => { const f = [...(s.faces ?? [])].reverse().find((q) => t >= q.at) ?? s.faces![0]; return f.look ? { ...f, face: `${f.look}/${f.face}` } : f; };
// how the doll moves on the spot: it hops on each change, nods while the voice is heard and rocks when it waves
const alive = (s: PhotoScene, t: number, f: Face) => {
  const since = t - f.at, talk = speaking(s.words, t) ? 1 : 0, waves = f.pose === "wave" ? 1 : 0;
  return {
    squash: since >= 0 && since < 0.3 ? Math.sin((since / 0.3) * Math.PI) * 0.04 : 0,
    tilt: Math.sin(t * 2.3) * 1.5 + talk * Math.sin(t * 12) * 1.6 + waves * Math.sin(t * 9) * 2.5, lean: waves * Math.sin(t * 9) * 1.3,
  };
};
const stride = (k: Look, outfit?: string) => { const w = (outfit && k.doll!.outfits?.[outfit] ? k.doll!.outfits[outfit] : k.doll!).walk; return w.length ? w : ["stand"]; };
// the doll walking from one place to another between two moments
const Steps: React.FC<{ k: Look; t: number; from: number; to: number; x0: number; x1: number; foot: number; size: number; face: string; outfit?: string }> = ({ k, t, from, to, x0, x1, foot, size, face, outfit }) => {
  const walk = stride(k, outfit), n = Math.max(0, Math.floor((t - from) / 0.14)), up = n % 2;
  return <Doll k={k} outfit={outfit} face={face} pose={walk[n % walk.length]} x={x0 + (x1 - x0) * ramp(t, from, to, Easing.linear)} foot={foot - up * 14 * size} size={size} tilt={[3, 0, -3, 0][n % 4]} lean={[1.4, 0, -1.4, 0][n % 4]} />;
};

// Where the walk can happen, with `place`: a home office with a laptop, or a street with a shop (its name in `shop`; it snows with `snow`).
const HomeOffice: React.FC<{ t: number }> = ({ t }) => (
  <AbsoluteFill style={{ background: "repeating-linear-gradient(90deg,#ffe3ea 0 90px,#ffeef2 90px 180px)" }}>
    <svg width="1080" height="1920" style={{ position: "absolute" }}><g stroke={LINE} strokeWidth="8" strokeLinejoin="round" strokeLinecap="round">
      <rect x="-10" y="1480" width="1100" height="460" fill="#e9c9a4" /><path d="M0 1590 H1080 M0 1720 H1080" strokeWidth="4" opacity=".25" /><rect x="-10" y="1450" width="1100" height="36" fill="#fff" />
      <rect x="70" y="560" width="300" height="370" rx="14" fill="#bfe6fb" /><path d="M74 830 Q150 770 230 826 T366 812 L366 926 L74 926Z" fill="#9ad3a5" /><circle cx="292" cy="646" r="38" fill="#ffd45c" /><path d="M220 560 V930 M70 745 H370" /><path d="M48 540 Q100 760 40 960 M392 540 Q340 760 400 960" strokeWidth="34" stroke="#ff9db8" fill="none" />
      <rect x="742" y="600" width="250" height="26" rx="6" fill="#c98f5c" /><rect x="764" y="500" width="30" height="100" fill="#8fcdb6" /><rect x="796" y="482" width="34" height="118" fill="#ffd45c" /><rect x="832" y="510" width="28" height="90" fill="#ff8fab" /><path d="M905 600 L895 556 L965 556 L955 600Z" fill="#e58a5a" /><path d="M930 556 Q890 500 912 470 Q934 500 930 556 Q940 490 972 486 Q968 536 930 556" fill="#5fbf86" />
      <path d="M770 1290 L756 1640 M1040 1290 L1054 1640" strokeWidth="26" /><path d="M770 1290 L756 1640 M1040 1290 L1054 1640" strokeWidth="12" stroke="#c98f5c" /><rect x="720" y="1262" width="380" height="42" rx="10" fill="#c98f5c" />
      <rect x="806" y="1078" width="236" height="164" rx="14" fill="#5a6480" /><rect x="822" y="1094" width="204" height="132" rx="6" fill="#dff1ff" /><path d="M842 1122 H942 M842 1152 H1002 M842 1182 H972" strokeWidth="9" stroke="#8aa6d8" /><path d="M780 1262 L800 1240 L1048 1240 L1068 1262Z" fill="#c7cede" />
      <path d="M738 1206 h46 v56 h-46Z" fill={"#ff8fab"} /><path d={`M752 1190 q${8 * Math.sin(t * 4)} -18 0 -34 M770 1190 q${-8 * Math.sin(t * 4)} -18 0 -34`} fill="none" strokeWidth="5" opacity=".5" />
    </g></svg>
  </AbsoluteFill>
);
const Street: React.FC<{ k: Look; t: number; go: number; shop: string; snow?: boolean }> = ({ k, t, go, shop, snow }) => (
  <AbsoluteFill style={{ background: "linear-gradient(#a9cdee,#e3f1fb 60%)" }}>
    <svg width="1080" height="1920" style={{ position: "absolute" }}><g stroke={LINE} strokeWidth="8" strokeLinejoin="round">
      <g transform={`translate(${-go * 260} 0)`}>
        {[[-40, 330, 760, "#f6c9a8"], [290, 300, 660, "#c9b8ea"]].map(([x, w, y, c], i) => <g key={i}><rect x={x as number} y={y as number} width={w as number} height={1500 - (y as number)} fill={c as string} />{[0, 1, 2].flatMap((a) => [0, 1].map((b) => <rect key={`${a}${b}`} x={(x as number) + 50 + b * 125} y={(y as number) + 60 + a * 170} width="80" height="110" rx="8" fill="#fff6d2" />))}</g>)}
        <rect x="590" y="820" width="820" height="680" fill="#fff" /><rect x="570" y="760" width="860" height="140" rx="16" fill="#2fae7b" />
        <text x="1158" y="858" textAnchor="middle" style={k.font} fontSize={fit(shop, 250, 78)} fill="#fff" stroke="none">{shop}</text>
        {Array.from({ length: 8 }, (_, i) => <path key={i} d={`M${590 + i * 102} 900 h102 v56 q-51 44 -102 0Z`} fill={i % 2 ? "#fff" : "#2fae7b"} />)}
        <rect x="640" y="1030" width="330" height="330" rx="10" fill="#d5ebf2" /><rect x="1030" y="1030" width="300" height="470" fill="#bfe6fb" /><path d="M1180 1030 V1500" />
        <path d="M650 1300 H960 V1352 H650Z" fill="#c98f5c" />{[0, 1, 2, 3, 4].map((i) => <circle key={i} cx={690 + i * 58} cy="1284" r="28" fill={["#ff5b5b", "#ffb13b", "#7ccf6a", "#ff5b5b", "#ffb13b"][i]} />)}
      </g>
      <rect x="-10" y="1496" width="1100" height="250" fill="#d5d8e2" /><rect x="-10" y="1746" width="1100" height="190" fill="#7d869c" /><path d={`M${-go * 260 - 40} 1840 H1200`} stroke="#fff" strokeWidth="14" strokeDasharray="110 80" />
    </g>
    {snow && Array.from({ length: 34 }, (_, i) => <circle key={i} cx={(i * 173 + Math.sin(t * 1.5 + i) * 26) % 1080} cy={(i * 271 + t * (120 + (i % 4) * 45)) % 1500} r={6 + (i % 3) * 3} fill="#fff" opacity=".95" />)}</svg>
  </AbsoluteFill>
);

// The bedroom, at the start and the end of the day. `off`: the light goes out and the doll slides under the duvet.
const Bed: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), night = !!s.night, off = s.off ? ramp(t, s.off, s.off + 0.35) : 0, down = s.off ? ramp(t, s.off - 0.1, s.off + 0.7) : 0;
  const u = t - s.from, since = u - 0.05, rings = s.alarm && since > 0 && since < 1.9 && since % 0.95 < 0.64;      // the rings of the `alarm` sound
  const ring = rings ? Math.sin(t * 60) * 7 : 0, rise = s.alarm ? 1 - pop(t, s.from + 0.05, 10, 150) : 0;
  const m = alive(s, t, f), eyes = k.doll?.eyes?.[f.face.split("/").pop()!];
  const mask = eyes && (          // a sleep mask: on the forehead, and over the eyes when the light goes out
    <svg width={k.doll!.size[0]} height={k.doll!.size[1]} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
      <g transform={`translate(${(eyes[0][0] + eyes[1][0]) / 2} ${(eyes[0][1] + eyes[1][1]) / 2 - (1 - down) * 128})`} stroke={LINE} strokeWidth="6" strokeLinejoin="round" strokeLinecap="round">
        <path d="M-122 -8 Q-136 -12 -146 -20 M122 -8 Q136 -12 146 -20" strokeWidth="16" />
        <path d="M-122 -14 Q-118 -46 -66 -46 Q-30 -46 0 -36 Q30 -46 66 -46 Q118 -46 122 -14 Q122 46 66 48 Q26 48 0 14 Q-26 48 -66 48 Q-122 46 -122 -14Z" fill={k.accent} />
        {[-66, 66].map((x) => <path key={x} d={`M${x - 28} -2 Q${x} 26 ${x + 28} -2 M${x - 18} 12 l-7 10 M${x} 14 v12 M${x + 18} 12 l7 10`} fill="none" stroke="#fff" />)}
      </g>
    </svg>
  );
  return (
    <AbsoluteFill style={{ background: night ? "repeating-linear-gradient(90deg,#8d82c4 0 90px,#978ccd 90px 180px)" : "repeating-linear-gradient(90deg,#ffdbe6 0 90px,#ffe7ee 90px 180px)" }}>
      <svg width="1080" height="1920" style={{ position: "absolute" }}><g stroke={LINE} strokeWidth="8" strokeLinejoin="round" strokeLinecap="round">
        <g transform="translate(0 60)"><rect x="60" y="500" width="300" height="350" rx="14" fill={night ? "#26306b" : "#bfe6fb"} />
        {night ? <g><path d="M232 584 A66 66 0 1 0 306 676 A54 54 0 0 1 232 584Z" fill="#fff3c4" />{[[110, 560], [130, 760], [320, 780], [180, 540]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r={5 + 2 * Math.sin(t * 3 + i)} fill="#fff" stroke="none" />)}</g>
          : <g><circle cx="210" cy="690" r="58" fill="#ffd45c" />{Array.from({ length: 10 }, (_, i) => <path key={i} d="M0 -80 V-104" transform={`translate(210 690) rotate(${i * 36 + t * 20})`} stroke="#ffb13b" strokeWidth="12" />)}</g>}
        <path d="M210 500 V850 M60 675 H360" opacity=".55" /><path d="M40 480 Q96 690 30 880 M380 480 Q324 690 390 880" strokeWidth="36" stroke="#ff9db8" fill="none" /><path d="M14 478 H406" strokeWidth="14" /></g>
        <path d="M130 1700 V1080 Q130 900 310 900 H770 Q950 900 950 1080 V1700Z" fill="#e9a9bd" /><path d="M186 1700 V1096 Q186 956 326 956 H754 Q894 956 894 1096 V1700Z" fill="#f6c6d4" />
        <path d="M250 1190 Q240 1090 340 1096 H740 Q840 1090 830 1190 L840 1370 Q836 1430 760 1424 H320 Q244 1430 240 1370Z" fill="#fff" />
      </g></svg>
      <Doll k={k} outfit={s.outfit} face={f.face} pose="stand" x={540} foot={2215 + rise * 330 + down * 110} size={1.02} shadow={false} {...m} lean={0} over={night && eyes ? mask : undefined} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}><g stroke={LINE} strokeWidth="8" strokeLinejoin="round" strokeLinecap="round">
        <path d="M96 1960 V1520 Q96 1424 200 1420 Q370 1452 540 1420 Q710 1452 880 1420 Q984 1424 984 1520 V1960Z" fill={k.accent} />
        <path d="M96 1560 V1520 Q96 1424 200 1420 Q370 1452 540 1420 Q710 1452 880 1420 Q984 1424 984 1520 V1560 Q760 1604 540 1570 Q320 1604 96 1560Z" fill="#fff" />
        {[[230, 1690], [430, 1760], [640, 1680], [850, 1750], [300, 1860], [740, 1860]].map(([x, y], i) => <path key={i} transform={`translate(${x} ${y})`} d="M0 24 C-40 -4 -26 -30 -10 -26 Q-2 -24 0 -14 Q2 -24 10 -26 C26 -30 40 -4 0 24Z" fill="#fff" stroke="none" opacity=".75" />)}
        <rect x="900" y="1300" width="230" height="640" rx="14" fill="#c98f5c" /><rect x="930" y="1360" width="170" height="130" rx="10" fill="#dba671" />
        {night && <g><path d="M985 1300 V1200" strokeWidth="14" /><path d="M930 1200 L952 1080 H1018 L1040 1200Z" fill={off > 0.5 ? "#a99b86" : "#ffe9a8"} /></g>}
      </g></svg>
      {s.alarm && <svg width="1080" height="1920" style={{ position: "absolute" }}><g transform={`translate(974 1212) rotate(${ring})`} stroke={LINE} strokeWidth="8" strokeLinejoin="round" strokeLinecap="round">
        <path d="M-44 70 L-56 88 M44 70 L56 88" strokeWidth="14" /><circle cx="-46" cy="-66" r="30" fill="#ffc83d" /><circle cx="46" cy="-66" r="30" fill="#ffc83d" /><circle r="82" fill="#ff5b6e" /><circle r="58" fill="#fff" /><path d="M0 0 L-22 32 M0 0 V-42" strokeWidth="10" />
      </g>{[0, 1].map((i) => <path key={i} d={`M${862 - i * 26} ${1130 - i * 22} Q${842 - i * 30} ${1180 - i * 4} ${858 - i * 30} ${1230 + i * 14}`} fill="none" stroke={k.accent} strokeWidth="11" strokeLinecap="round" opacity={!rings ? 0 : (u * 5 + i * 0.5) % 1 < 0.6 ? 1 : 0.15} />)}</svg>}
      {night && <AbsoluteFill style={{ background: `radial-gradient(circle at 985px 1150px, rgba(255,225,150,.42), rgba(30,25,80,.22) 620px)`, opacity: 1 - off }} />}
      {night && <AbsoluteFill style={{ background: "#0d1240", opacity: off * 0.62 }} />}
      {off > 0.5 && [0, 1, 2].map((i) => { const q = ((t - s.off) * 0.55 + i / 3) % 1; return <div key={i} style={{ position: "absolute", left: 700 + q * 130 + Math.sin(q * 8) * 16, top: 1010 - q * 260, opacity: Math.sin(q * Math.PI), transform: `rotate(${8 + q * 10}deg)` }}><Big k={k} size={50 + q * 60} color="#fff" edge={NIGHT}>Z</Big></div>; })}
      <Captions words={s.words} t={t} k={k} top={s.title || night ? 262 : 300} size={s.title ? 72 : 92} dark={night} />
      {s.title && <Row top={345} move={`scale(${1.35 - 0.35 * ramp(u, 0, 0.18)}) rotate(-3deg)`}><Big k={k} size={fit(s.title, 900, 130)} color={k.accent}>{s.title}</Big></Row>}
      {s.follow && t >= s.follow.at && <Row top={236} move={`scale(${pop(t, s.follow.at, 9, 170) * (1 + 0.025 * Math.sin((t - s.follow.at) * 7))}) rotate(-2deg)`}><Big k={k} size={fit(s.follow.big, 860, 150)} color={night ? k.gold : k.accent} edge={night ? NIGHT : "#fff"}>{s.follow.big}</Big></Row>}
      {s.follow?.handle && t >= s.follow.at + 0.25 && <Row top={418} move={`scale(${pop(t, s.follow.at + 0.25)})`}><div style={{ ...k.font, background: "#fff", color: k.ink, fontSize: fit(s.follow.handle, 700, 60), lineHeight: 1.1, padding: "16px 48px", borderRadius: 60, whiteSpace: "nowrap" }}>{s.follow.handle}</div></Row>}
    </AbsoluteFill>
  );
};

const Walk: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), size = 0.9, foot = 1700, title = s.title && t >= s.titleAt;
  return (
    <AbsoluteFill style={{ backgroundColor: "#cbb7e8", backgroundImage: "linear-gradient(rgba(255,255,255,.35) 3px,transparent 3px),linear-gradient(90deg,rgba(255,255,255,.35) 3px,transparent 3px)", backgroundSize: "72px 72px" }}>
      {s.place === "home" ? <HomeOffice t={t} /> : s.place === "street" ? <Street k={k} t={t} go={ramp(t, s.from, s.to, Easing.linear)} shop={s.shop ?? ""} snow={s.snow} /> : <div style={{ position: "absolute", left: 0, top: 1480, width: 1080, height: 440, background: "#efe6dc", borderTop: "10px solid #d9cbbd", boxSizing: "border-box" }} />}
      {t < s.stop ? <Steps k={k} t={t} from={s.from} to={s.stop} x0={-170} x1={540} foot={foot} size={size} face={f.face} outfit={s.outfit} />
        : <Doll k={k} face={f.face} outfit={s.outfit} pose={f.pose ?? "stand"} x={540} foot={foot} size={size} {...alive(s, t, f)} />}
      <Captions words={s.words} t={t} k={k} top={title ? 236 : 290} size={title ? 70 : 92} />
      {title && <Row top={320} move={`scale(${pop(t, s.titleAt)}) rotate(-3deg)`}><Big k={k} size={fit(s.title, 900, 120)} color={k.accent}>{s.title}</Big></Row>}
      {s.follow && t >= s.follow.at && (           // the end of the video, only in letters: over the legs, clear of the buttons on the right
        <Row top={1180} move={`scale(${pop(t, s.follow.at, 9, 170) * (1 + 0.025 * Math.sin((t - s.follow.at) * 7))}) rotate(-2deg)`}>
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 14, background: k.accent, border: "12px solid #fff", borderRadius: 60, padding: "34px 36px 36px", boxShadow: "0 20px 36px rgba(50,20,80,.35)" }}>
            <div style={{ ...k.font, fontSize: fit(s.follow.big, 640, 150), lineHeight: 1, color: "#fff", whiteSpace: "nowrap" }}>{s.follow.big}</div>
            {s.follow.small && <div style={{ ...k.font, fontSize: fit(s.follow.small, 640, 60), lineHeight: 1.1, color: "#fff", whiteSpace: "nowrap" }}>{s.follow.small}</div>}
            {s.follow.handle && <div style={{ ...k.font, marginTop: 6, background: "#fff", color: k.ink, fontSize: fit(s.follow.handle, 560, 48), lineHeight: 1.1, padding: "12px 36px", borderRadius: 50, whiteSpace: "nowrap" }}>{s.follow.handle}</div>}
          </div>
        </Row>
      )}
    </AbsoluteFill>
  );
};

const LINE = "#22304a";

const Carpet: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), foot = 1660, size = 0.8, shown = t >= s.titleAt;
  // small flashes here and there; the whole picture only brightens a little, never more than twice a second
  const spots = [[90, 1300], [985, 1240], [60, 900], [1010, 820], [170, 1520], [930, 1500], [130, 1090], [960, 1040]];
  const beat = t - s.stop, wash = beat > 0 ? Math.max(0, 1 - ((beat % 0.62) / 0.2)) * 0.16 : 0;
  const post = (x: number) => <g key={x}><rect x={x - 9} y="1260" width="18" height="300" fill={k.gold} stroke={LINE} strokeWidth="5" /><circle cx={x} cy="1250" r="24" fill={k.gold} stroke={LINE} strokeWidth="5" /><ellipse cx={x} cy="1562" rx="48" ry="15" fill={k.gold} stroke={LINE} strokeWidth="5" /></g>;
  const camera = (x: number, flip: number, lag: number) => (
    <g transform={`translate(${x} ${1690 + Math.sin(t * 5 + lag) * 8}) scale(${flip} 1) rotate(-12)`}>
      <rect x="-150" y="-70" width="300" height="210" rx="34" fill="#232838" stroke={LINE} strokeWidth="8" /><rect x="-60" y="-118" width="130" height="56" rx="14" fill="#232838" stroke={LINE} strokeWidth="8" />
      <circle cx="10" cy="34" r="76" fill="#3b435a" /><circle cx="10" cy="34" r="48" fill="#171b28" /><circle cx="-8" cy="16" r="13" fill="#fff" opacity=".7" /><rect x="-134" y="-52" width="56" height="26" rx="8" fill="#fffbe6" />
    </g>
  );
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#3a1b63,#6d2f8f 55%,#8c3f97)" }}>
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        {[-1, 1].map((q) => <path key={q} d="M-40 0 L40 0 L330 1450 L-330 1450Z" fill="#ffe9b0" opacity=".15" transform={`translate(${540 + q * 400} -40) rotate(${q * 17 + Math.sin(t * 1.3 + q) * 9})`} />)}
        {Array.from({ length: 30 }, (_, i) => <path key={i} transform={`translate(${90 + (i % 6) * 180} ${640 + Math.floor(i / 6) * 150}) scale(.9)`} d="M0 -22 L6 -7 L22 -7 L9 3 L14 20 L0 10 L-14 20 L-9 3 L-22 -7 L-6 -7Z" fill="#fff" opacity=".17" />)}
        <rect y="1490" width="1080" height="430" fill="#2b1547" /><path d="M330 1490 L750 1490 L1010 1920 L70 1920Z" fill="#d3213f" /><path d="M330 1490 L70 1920 M750 1490 L1010 1920" stroke={k.gold} strokeWidth="12" />
        {[[40, 270], [810, 1040]].map(([a, b]) => <g key={a}><path d={`M${a} 1300 Q${(a + b) / 2} 1450 ${b} 1300`} fill="none" stroke={LINE} strokeWidth="34" /><path d={`M${a} 1300 Q${(a + b) / 2} 1450 ${b} 1300`} fill="none" stroke="#b3163a" strokeWidth="24" />{post(a)}{post(b)}</g>)}
      </svg>
      {t < s.stop ? <Steps k={k} t={t} from={s.from} to={s.stop} x0={-160} x1={540} foot={foot} size={size} face={f.face} outfit={s.outfit} />
        : <Doll k={k} face={f.face} outfit={s.outfit} pose={f.pose ?? "wave"} x={540} foot={foot} size={size} {...alive(s, t, f)} />}
      <AbsoluteFill style={{ background: "#fff", opacity: wash }} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        {spots.map(([x, y], i) => {
          const q = (t - s.from + i * 0.37) % 1.48, g = Math.max(0, 1 - q / 0.22);
          return g > 0 && <g key={i} transform={`translate(${x} ${y}) scale(${0.5 + 0.8 * g})`} opacity={g}>
            <circle r="95" fill="#fff" opacity=".35" /><circle r="46" fill="#fff" />{[0, 45, 90, 135].map((a) => <rect key={a} x="-130" y="-3" width="260" height="6" rx="3" fill="#fff" transform={`rotate(${a + i * 12})`} />)}</g>;
        })}
        {camera(110, 1, 0)}{camera(970, -1, 2)}
      </svg>
      {shown && <Row top={330} move={`scale(${pop(t, s.titleAt, 9, 170) * (1 + 0.02 * Math.sin((t - s.titleAt) * 8))}) rotate(-3deg)`}><Big k={k} size={fit(s.title, 900, 190)} color={k.gold} edge={NIGHT}>{s.title}</Big></Row>}
      <Captions words={s.words} t={t} k={k} top={236} size={78} dark />
    </AbsoluteFill>
  );
};

const Tears: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), cry = s.cry as number, size = 0.8, on = t >= cry, lift = 85 * ramp(t, s.ring + 0.1, s.to - 0.2, Easing.inOut(Easing.quad));
  // the water reaches the waist as the ring appears, then both go up together
  const level = 1960 - 700 * ramp(t, cry + 0.2, s.ring + 0.12, Easing.inOut(Easing.quad)) - lift, afloat = ramp(t, s.ring - 0.1, s.ring + 0.5);
  const bob = afloat * Math.sin(t * 3.4) * 16, foot = 1640 + bob - lift, waist = foot - size * 520, strength = ramp(t, cry, cry + 0.3);
  const eyes = k.doll?.eyes?.[f.face.split("/").pop()!] ?? [];
  // two fountains, in the head's own coordinates, so they move with it
  const fountain = eyes.map(([x, y], i) => {
    const q = i ? 1 : -1, far = 250 * strength, top = 120 * strength;
    const at = (u: number) => [x + q * far * u, y + 6 - 4 * top * u * (1 - u) + 330 * strength * u * u];
    const line = Array.from({ length: 15 }, (_, n) => at(n / 14)).map(([a, b], n) => `${n ? "L" : "M"}${a} ${b}`).join(" ");
    return (
      <g key={i}>
        <path d={line} fill="none" stroke="#2f8fdc" strokeWidth="34" strokeLinecap="round" strokeLinejoin="round" /><path d={line} fill="none" stroke="#7ccbff" strokeWidth="24" strokeLinecap="round" strokeLinejoin="round" />
        <path d={line} fill="none" stroke="#e4f6ff" strokeWidth="7" strokeLinecap="round" strokeDasharray="34 46" strokeDashoffset={-t * 620} />
        {[0, 1, 2, 3, 4].map((n) => { const u = (t * 1.9 + n / 5) % 1, [a, b] = at(0.55 + u * 0.62); return <circle key={n} cx={a + q * n * 7} cy={b + (n % 2) * 22} r={13 - n} fill="#8fd4ff" stroke="#2f8fdc" strokeWidth="4" />; })}
      </g>
    );
  });
  const wave = (shift: number, high: number) => `M-40 1960 ${Array.from({ length: 24 }, (_, i) => `L${-40 + i * 52} ${level + shift + Math.sin(i * 0.9 + t * 4 + shift) * high}`).join(" ")} L1160 1960Z`;
  const ring = (front: boolean) => (
    <svg width="1080" height="1920" style={{ position: "absolute", overflow: "visible" }}>
      <g transform={`translate(540 ${waist}) scale(${pop(t, s.ring, 9, 170)}) rotate(${Math.sin(t * 3.4) * 3})`}>
        <path d={front ? "M-225 0 A225 78 0 0 0 225 0" : "M-225 0 A225 78 0 0 1 225 0"} fill="none" stroke={LINE} strokeWidth="98" /><path d={front ? "M-225 0 A225 78 0 0 0 225 0" : "M-225 0 A225 78 0 0 1 225 0"} fill="none" stroke="#fff" strokeWidth="82" />
        <path d={front ? "M-225 0 A225 78 0 0 0 225 0" : "M-225 0 A225 78 0 0 1 225 0"} fill="none" stroke={k.accent} strokeWidth="82" strokeDasharray="78 78" />
      </g>
    </svg>
  );
  return (
    <AbsoluteFill style={{ background: "radial-gradient(#a9b9d6 7px, transparent 8px) 0 0/72px 72px, linear-gradient(#c3d0e6,#dbe3f1)" }}>
      <div style={{ position: "absolute", left: 0, top: 1480, width: 1080, height: 440, background: "#b9a99c", borderTop: `9px solid ${LINE}`, boxSizing: "border-box" }} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}><path d={wave(-26, 14)} fill="#4aa3e6" opacity=".75" /></svg>
      {t >= s.ring && ring(false)}
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={foot} size={size} {...alive(s, t, f)} lean={afloat * Math.sin(t * 3.4) * 2.5} shadow={!on}
        over={on && <svg width={k.doll!.size[0]} height={k.doll!.size[1]} style={{ overflow: "visible" }}>{fountain}</svg>} />
      {t >= s.ring && ring(true)}
      <svg width="1080" height="1920" style={{ position: "absolute" }}><path d={wave(26, 16)} fill="#62b8f5" opacity=".72" /><path d={wave(34, 16)} fill="none" stroke="#fff" strokeWidth="8" opacity=".7" /></svg>
      <Captions words={s.words} t={t} k={k} top={290} size={92} />
    </AbsoluteFill>
  );
};

// Beauty products, drawn: no brand on them. Each is about 200 px high.
const PRODUCTS: Record<string, (k: Look, n: number) => React.ReactNode> = {
  lipstick: (k, n) => <g><path d="M-26 -8 L-26 -74 Q-22 -104 26 -112 L26 -8Z" fill={n % 2 ? "#d8324f" : k.accent} /><path d="M-12 -20 L-12 -72" stroke="#fff" strokeWidth="8" strokeLinecap="round" opacity=".6" /><rect x="-34" y="-12" width="68" height="40" rx="6" fill="#f3cf7a" /><rect x="-42" y="26" width="84" height="80" rx="10" fill={LINE} /></g>,
  cream: (k, n) => <g><rect x="-92" y="-22" width="184" height="104" rx="26" fill={n % 2 ? "#fff" : "#e9f3ee"} /><rect x="-98" y="-74" width="196" height="54" rx="14" fill={n % 2 ? k.accent : "#8fcdb6"} /><path d="M-44 20 L44 20 M-28 44 L28 44" stroke={LINE} strokeWidth="8" strokeLinecap="round" opacity=".45" /></g>,
  perfume: (k, n) => <g><rect x="-30" y="-110" width="60" height="46" rx="10" fill="#f3cf7a" /><rect x="-16" y="-68" width="32" height="20" fill="#fff" /><rect x="-74" y="-50" width="148" height="150" rx="26" fill={n % 2 ? "#cfe4ff" : tint(k.accent, 32)} /><path d="M-70 22 L70 22 L70 74 Q70 96 48 96 L-48 96 Q-70 96 -70 74Z" fill={n % 2 ? "#8fbdf2" : tint(k.accent, 62)} stroke="none" /><path d="M-50 -22 L-50 8" stroke="#fff" strokeWidth="10" strokeLinecap="round" /></g>,
  serum: (k, n) => <g><path d="M-16 -70 Q-26 -124 0 -126 Q26 -124 16 -70Z" fill={LINE} /><rect x="-32" y="-72" width="64" height="34" rx="6" fill="#f3cf7a" /><path d="M-32 -38 L32 -38 Q58 -26 58 4 L58 82 Q58 104 36 104 L-36 104 Q-58 104 -58 82 L-58 4 Q-58 -26 -32 -38Z" fill={n % 2 ? "#e8a15c" : "#9fd8c4"} /><rect x="-40" y="16" width="80" height="54" rx="8" fill="#fff" /><path d="M-22 36 L22 36 M-14 52 L14 52" stroke={LINE} strokeWidth="6" strokeLinecap="round" opacity=".5" /></g>,
  spf: (k, n) => <g><path d="M-56 -112 L56 -112 L46 70 L-46 70Z" fill="#ffd45c" /><path d="M-56 -112 L56 -112 L55 -92 L-55 -92Z" fill="#fff" /><rect x="-40" y="70" width="80" height="38" rx="8" fill="#ff9f43" /><circle cx="0" cy="-22" r="24" fill="#fff" />{[0, 45, 90, 135, 180, 225, 270, 315].map((a) => <path key={a} d="M0 -34 L0 -44" transform={`translate(0 -22) rotate(${a})`} stroke="#fff" strokeWidth="8" strokeLinecap="round" />)}</g>,
  mascara: (k, n) => <g><rect x="-70" y="-20" width="46" height="126" rx="14" fill={k.accent} /><rect x="-62" y="-36" width="30" height="18" fill="#f3cf7a" /><g transform="rotate(14 40 0)"><rect x="16" y="-10" width="46" height="112" rx="14" fill={k.accent} /><path d="M39 -10 L39 -118" strokeWidth="9" /><path d="M39 -56 L39 -116" strokeWidth="30" strokeLinecap="round" strokeDasharray="5 6" /></g></g>,
  blush: (k, n) => <g><circle cx="-14" cy="22" r="80" fill="#fff" /><circle cx="-14" cy="22" r="58" fill="#ff9aa8" /><path d="M-46 4 Q-34 -18 -10 -20" fill="none" stroke="#fff" strokeWidth="9" strokeLinecap="round" /><g transform="rotate(38 60 -30)"><rect x="50" y="-20" width="24" height="112" rx="12" fill="#f3cf7a" /><path d="M44 -22 L80 -22 Q100 -76 62 -108 Q24 -76 44 -22Z" fill="#f7b8c2" /></g></g>,
  micellar: (k, n) => <g><rect x="-24" y="-122" width="48" height="36" rx="8" fill="#fff" /><path d="M-32 -86 L32 -86 Q56 -76 56 -48 L56 82 Q56 104 34 104 L-34 104 Q-56 104 -56 82 L-56 -48 Q-56 -76 -32 -86Z" fill="#cfeaf7" /><path d="M-52 -30 L52 -30 L52 82 Q52 100 34 100 L-34 100 Q-52 100 -52 82Z" fill="#9fd3ee" stroke="none" /><rect x="-38" y="0" width="76" height="56" rx="8" fill="#fff" /><path d="M-20 20 L20 20 M-12 38 L12 38" strokeWidth="6" strokeLinecap="round" opacity=".5" /></g>,
  cotton: (k, n) => <g><ellipse cx="-26" cy="40" rx="72" ry="56" fill="#fff" /><ellipse cx="20" cy="-12" rx="76" ry="62" fill="#fff" /><path d="M-8 -26 Q16 -48 44 -28 M0 6 Q22 -8 46 2" fill="none" stroke="#e58a9a" strokeWidth="13" strokeLinecap="round" /></g>,
  polish: (k, n) => <g><path d="M-22 -24 L-17 -112 L17 -112 L22 -24Z" fill={LINE} /><path d="M-30 -26 L30 -26 Q62 -14 62 24 L62 62 Q62 88 36 88 L-36 88 Q-62 88 -62 62 L-62 24 Q-62 -14 -30 -26Z" fill={n % 2 ? "#b58ae0" : "#ff7f93"} /><path d="M-40 18 L-40 50" stroke="#fff" strokeWidth="10" strokeLinecap="round" opacity=".75" /></g>,
};
const Product: React.FC<{ what: string; k: Look; n: number; high?: number }> = ({ what, k, n, high = 215 }) => (
  <svg width={high} height={high} viewBox="-135 -135 270 270" style={{ overflow: "visible" }}><g stroke={LINE} strokeWidth="8" strokeLinejoin="round">{PRODUCTS[what](k, n)}</g></svg>
);
const Item: React.FC<{ what: string; k: Look; n: number }> = ({ what, k, n }) => {
  if (PRODUCTS[what]) return <Product what={what} k={k} n={n} />;
  if (what === "heart") return <svg width="190" height="170" viewBox="-95 -80 190 170" style={{ overflow: "visible" }}><path d="M0 78 C-120 0 -88 -78 -40 -72 Q-10 -68 0 -38 Q10 -68 40 -72 C88 -78 120 0 0 78Z" fill={n % 2 ? "#ff5b6e" : k.accent} stroke={LINE} strokeWidth="8" strokeLinejoin="round" /><path d="M-56 -36 Q-50 -52 -34 -52" fill="none" stroke="#fff" strokeWidth="10" strokeLinecap="round" /></svg>;
  if (what === "envelope") return <svg width="240" height="165" viewBox="0 0 240 165" style={{ overflow: "visible" }}><rect x="5" y="5" width="230" height="155" rx="14" fill="#fff8e8" stroke={LINE} strokeWidth="8" /><path d="M10 14 L120 98 L230 14" fill="none" stroke={LINE} strokeWidth="7" strokeLinejoin="round" /><circle cx="120" cy="98" r="21" fill={k.accent} stroke={LINE} strokeWidth="6" /></svg>;
  const [back, ink] = [["#fff", LINE], [k.gold, LINE], [k.accent, "#fff"], ["#8fdcc0", LINE]][n % 4];
  return (
    <div style={{ position: "relative", background: back, border: `8px solid ${LINE}`, borderRadius: 40, padding: "22px 30px 26px" }}>
      <div style={{ ...k.font, fontSize: fit(what, 230, 66), lineHeight: 1, color: ink, whiteSpace: "nowrap" }}>{what}</div>
      <svg width="50" height="36" style={{ position: "absolute", left: 40, bottom: -34, overflow: "visible" }}><path d="M0 -4 L10 28 L42 -4" fill={back} stroke={LINE} strokeWidth="8" strokeLinejoin="round" /></svg>
    </div>
  );
};
const Pile: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), size = 0.86, foot = 1700, cols = 5, rows = 9, all = rows * cols, last = s.to - 0.85;
  const items = s.items as string[], noise = (n: number) => ((Math.sin(n * 127.1) * 43758.5) % 1 + 1) % 1;
  // it is heaped: lower at the sides than under the eyes
  const place = (i: number) => {
    const row = Math.floor(i / cols), x = 540 + ((i % cols) - 2 + (row % 2 ? 0.28 : -0.22)) * 236 + (noise(i) - 0.5) * 50;
    return { x, y: 1850 - row * 123 + Math.abs(x - 540) * 0.1 + (noise(i + 50) - 0.5) * 34, turn: (noise(i + 9) - 0.5) * 46 };
  };
  const jolt = t > s.start + 0.4 && t < last + 0.4 ? Math.sin(t * 47) * 3 : 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#ffd9a8", backgroundImage: "repeating-linear-gradient(135deg,rgba(255,255,255,.35) 0 46px,transparent 46px 92px)", transform: `translateY(${jolt}px)` }}>
      <div style={{ position: "absolute", left: 0, top: 1560, width: 1080, height: 380, background: "#e2935f", borderTop: `9px solid ${LINE}`, boxSizing: "border-box" }} />
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={foot} size={size} {...alive(s, t, f)} />
      {Array.from({ length: all }, (_, i) => {
        const p = place(i), lands = s.start + 0.42 + (last - s.start - 0.42) * Math.pow(i / (all - 1), 0.8) , u = (t - lands + 0.42) / 0.42;
        if (u <= 0) return null;
        const after = t - lands, hop = after > 0 && after < 0.22 ? Math.sin((after / 0.22) * Math.PI) * 24 : 0;
        const y = u < 1 ? -200 + (p.y + 200) * u * u : p.y - hop;
        const round = u < 1 && Math.abs(p.x - 540) < 330 ? (p.x < 540 ? -1 : 1) * 540 * (1 - u * u * u) : 0;      // it falls past the face, not over it
        return <div key={i} style={{ position: "absolute", left: p.x + round, top: y, transform: `translate(-50%,-50%) rotate(${p.turn + (u < 1 ? (1 - u) * 120 * (i % 2 ? 1 : -1) : 0)}deg)` }}><Item what={items[i % items.length]} k={k} n={i} /></div>;
      })}
      <Captions words={s.words} t={t} k={k} top={250} size={92} />
    </AbsoluteFill>
  );
};

// A dressing table: at its word, a product jumps up beside the face and gets a verdict.
const MARKS: Record<string, [string, string]> = { yes: ["#2fae7b", "M-26 2 L-8 22 L28 -20"], no: ["#e5405e", "M-20 -20 L20 20 M20 -20 L-20 20"], ask: ["#f0a52e", "M-14 -12 Q-14 -30 2 -30 Q20 -30 20 -12 Q20 0 2 6 L2 12 M2 28 L2 29"] };
const Vanity: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), TOP = 1570, points = s.points as { text: string; at: number; item: string; mark: string }[];
  const wood = tint(k.accent, 24), bulbs = [...[0, 1, 2, 3, 4, 5].flatMap((i) => [[118, 540 + i * 182], [962, 540 + i * 182]]), ...[0, 1, 2, 3, 4].map((i) => [220 + i * 160, 424])];
  const row: [string, number, number][] = [["perfume", 136, 0], ["lipstick", 236, 1], ["cream", 350, 1], ["serum", 752, 1], ["polish", 850, 0], ["perfume", 950, 1]];
  const halves = (text: string) => {
    const w = text.split(" ");
    if (text.length < 10 || w.length < 2) return [text];
    const cuts = w.slice(1).map((_, i) => [w.slice(0, i + 1).join(" "), w.slice(i + 1).join(" ")]);
    return cuts.sort((a, b) => Math.max(a[0].length, a[1].length) - Math.max(b[0].length, b[1].length))[0];
  };
  return (
    <AbsoluteFill style={{ background: `repeating-linear-gradient(90deg,${tint(k.accent, 15)} 0 72px,${tint(k.accent, 9)} 72px 144px)` }}>
      <div style={{ position: "absolute", left: 70, top: 376, width: 940, height: 1230, borderRadius: "130px 130px 20px 20px", background: "#fff", border: `9px solid ${LINE}`, boxSizing: "border-box" }} />
      <div style={{ position: "absolute", left: 166, top: 472, width: 748, height: 1120, borderRadius: "70px 70px 0 0", border: `7px solid ${LINE}`, boxSizing: "border-box", background: "linear-gradient(125deg,#dff1f6 0 22%,#f4fbfd 22% 34%,#dff1f6 34% 42%,#f4fbfd 42% 47%,#d5ebf2 47%)" }} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        {bulbs.map(([x, y], i) => <g key={i}><circle cx={x} cy={y} r={46 + 4 * Math.sin(t * 2 + i)} fill="#ffe9a8" opacity=".5" /><circle cx={x} cy={y} r="25" fill="#fff6d2" stroke={LINE} strokeWidth="6" /></g>)}
      </svg>
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={2140} size={1.2} shadow={false} {...alive(s, t, f)} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        <g stroke={LINE} strokeWidth="9" strokeLinejoin="round">
          <rect x="40" y={TOP + 40} width="1000" height="400" fill={wood} />
          {[[80, 420], [580, 420]].map(([x, w], i) => [0, 1].map((r) => <g key={`${i}${r}`}><rect x={x} y={TOP + 84 + r * 232} width={w} height="200" rx="22" fill="#fff" /><circle cx={x + w / 2} cy={TOP + 184 + r * 232} r="24" fill="#f3cf7a" /></g>))}
          <rect x="6" y={TOP} width="1068" height="54" rx="20" fill="#fff" />
        </g>
      </svg>
      {row.map(([what, x, n], i) => <div key={i} style={{ position: "absolute", left: x - 80, top: TOP - 132 }}><Product what={what} k={k} n={n} high={160} /></div>)}
      {points.map((p, i) => {
        const next = points[i + 2]?.at ?? s.to + 9, up = pop(t, p.at, 11, 150) * (1 - ramp(t, next - 0.12, next + 0.12));     // it stays until its side is needed
        if (t < p.at || up < 0.02) return null;
        const x = i % 2 ? 854 : 226, lines = halves(p.text), size = Math.min(...lines.map((l) => fit(l, 246, 66))), [color, path] = MARKS[p.mark];
        return (
          <div key={i} style={{ position: "absolute", left: x - 145, top: 765, width: 290, transformOrigin: "50% 680px", transform: `translateY(${(1 - up) * 420}px) scale(${0.25 + 0.75 * up}) rotate(${(i % 2 ? 4 : -4) + Math.sin(t * 3 + i) * 1.5}deg)` }}>
            <div style={{ display: "flex", justifyContent: "center", filter: EDGE }}><Product what={p.item} k={k} n={i} high={290} /></div>
            <div style={{ position: "relative", marginTop: -6, background: "#fff", border: `9px solid ${color}`, borderRadius: 34, padding: "18px 14px 20px", display: "flex", flexDirection: "column", alignItems: "center", boxShadow: "0 10px 20px rgba(60,20,50,.25)" }}>
              {lines.map((l, j) => <div key={j} style={{ ...k.font, fontSize: size, lineHeight: 1.06, color: k.ink, whiteSpace: "nowrap" }}>{l}</div>)}
              <svg width="104" height="104" viewBox="-52 -52 104 104" style={{ position: "absolute", right: i % 2 ? undefined : -14, left: i % 2 ? -14 : undefined, top: -98, transform: `scale(${pop(t, p.at + 0.18, 9, 220)})` }}><circle r="44" fill={color} stroke="#fff" strokeWidth="8" /><path d={path} fill="none" stroke="#fff" strokeWidth="13" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </div>
          </div>
        );
      })}
      <Captions words={s.words} t={t} k={k} top={262} size={88} />
    </AbsoluteFill>
  );
};

const Change: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), C = s.change as number, foot = 1690, size = 0.83, turned = t >= C + 0.24;
  const u = Math.max(0, Math.min(1, (t - C) / 0.55)), spin = u > 0 && u < 1 ? Math.cos(u * u * (3 - 2 * u) * 4 * Math.PI) : 1, spread = ramp(t, C + 0.16, C + 0.6, Easing.out(Easing.cubic)) * 1700;
  const room = (after: boolean) => (
    <AbsoluteFill style={after ? { background: "radial-gradient(rgba(255,255,255,.55) 11px, transparent 12px) 0 0/90px 90px, #ffc6d9" } : { background: "repeating-linear-gradient(90deg,#b9c6d8 0 88px,#c8d3e2 88px 176px)" }}>
      <div style={{ position: "absolute", left: 0, top: 1480, width: 1080, height: 440, background: after ? "#f3e3cf" : "#8a93a6", borderTop: `9px solid ${LINE}`, boxSizing: "border-box" }} />
    </AbsoluteFill>
  );
  const now = turned ? s.after : s.before;
  return (
    <AbsoluteFill>
      {room(false)}
      <AbsoluteFill style={{ clipPath: `circle(${spread}px at 540px 1150px)` }}>{room(true)}</AbsoluteFill>
      <Doll k={k} outfit={now.outfit} face={f.face} pose={u > 0 && u < 1 ? "stand" : f.pose ?? "stand"} x={540} foot={foot - Math.sin(u * Math.PI) * 70} size={size} {...alive(s, t, f)} spin={Math.sign(spin || 1) * Math.max(0.08, Math.abs(spin))} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        {t > C && t < C + 1 && Array.from({ length: 22 }, (_, i) => { const v = t - C - (i % 4) * 0.05, a = i * 2.4, r = (240 + (i % 5) * 75) * Math.min(1, v * 3); return v > 0 && <path key={i} transform={`translate(${540 + Math.cos(a) * r} ${1090 + Math.sin(a) * r * 1.35}) scale(${(1.1 + (i % 3) * 0.5) * Math.max(0, 1 - v / 0.95)}) rotate(${v * 200})`} d="M0 -34 L9 -9 L34 0 L9 9 L0 34 L-9 9 L-34 0 L-9 -9Z" fill={i % 3 ? k.gold : "#fff"} stroke={LINE} strokeWidth="4" />; })}
      </svg>
      {now.label && <Row top={330} move={`scale(${turned ? pop(t, C + 0.3) : pop(t, s.from + 0.15)}) rotate(-2deg)`}><div style={{ ...k.font, background: turned ? k.accent : "#fff", color: turned ? "#fff" : LINE, border: `8px solid ${LINE}`, borderRadius: 26, padding: "14px 44px", fontSize: fit(now.label, 760, 92), lineHeight: 1.1, whiteSpace: "nowrap" }}>{now.label}</div></Row>}
      <Captions words={s.words} t={t} k={k} top={236} size={78} />
    </AbsoluteFill>
  );
};

// ---- more beauty, and New Year's Eve ---------------------------------------------------------------------------

const Burst: React.FC<{ x: number; y: number; u: number; k: Look; big?: number }> = ({ x, y, u, k, big = 1 }) => u > 0 && u < 1.1 ? (
  <svg width="1080" height="1920" style={{ position: "absolute", overflow: "visible" }}>
    {Array.from({ length: 26 }, (_, i) => { const a = i * 2.4, r = (170 + (i % 5) * 95) * big * (1 - Math.pow(1 - Math.min(1, u * 1.5), 3)); return <g key={i} transform={`translate(${x + Math.cos(a) * r} ${y + Math.sin(a) * r}) rotate(${a * 57 + u * 90}) scale(${Math.max(0, 1 - u)})`}>{i % 3 ? <circle r={13 + (i % 4) * 5} fill={[k.gold, "#fff", k.accent][i % 3]} /> : <path d="M0 -34 L8 -8 L34 0 L8 8 L0 34 L-8 8 L-34 0 L-8 -8Z" fill={k.gold} />}</g>; })}
  </svg>
) : null;
const CLIPS = ["#7ca7f0", "#ffb627", "#35b586", "#c08bf0", "#ff8fab", "#4fc3d9"];
const S9 = { stroke: LINE, strokeWidth: 8, strokeLinejoin: "round", strokeLinecap: "round" } as const;
const Draw: React.FC<{ children: React.ReactNode }> = ({ children }) => <svg width="1080" height="1920" style={{ position: "absolute", overflow: "visible" }}><g {...S9}>{children}</g></svg>;
const Label: React.FC<{ k: Look; text: string; at: number; t: number; top?: number; x?: number; size?: number; width?: number; loud?: boolean }> = ({ k, text, at, t, top = 340, x = 540, size = 92, width = 760, loud = true }) => text && t >= at ? (
  <div style={{ position: "absolute", top, left: x - 540, width: 1080, display: "flex", justifyContent: "center", transform: `scale(${pop(t, at)}) rotate(-2deg)` }}>
    <div style={{ ...k.font, background: loud ? k.accent : "#fff", color: loud ? "#fff" : LINE, border: `8px solid ${LINE}`, borderRadius: 26, padding: "12px 40px", fontSize: fit(text, width, size), lineHeight: 1.1, whiteSpace: "nowrap" }}>{text}</div>
  </div>
) : null;
const eyesOf = (k: Look, face: string) => k.doll?.eyes?.[face.split("/").pop()!] ?? [[312, 368], [451, 368]];
const Mark: React.FC<{ mark: string; size?: number }> = ({ mark, size = 78 }) => <svg width={size} height={size} viewBox="-52 -52 104 104" style={{ flex: "none", overflow: "visible" }}><circle r="46" fill={MARKS[mark][0]} stroke="#fff" strokeWidth="7" /><path d={MARKS[mark][1]} fill="none" stroke="#fff" strokeWidth="13" strokeLinecap="round" strokeLinejoin="round" /></svg>;
// Singing under the water behind a curtain; at `out` it opens and there it is, in the bathrobe.
const Shower: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), O = s.out as number, open = ramp(t, O - 0.05, O + 0.4), after = t >= O + 0.04, u = t - s.from, wet = 1 - ramp(t, O - 0.2, O + 0.15), foot = 1690, size = 0.8;
  const foam = <svg width="760" height="1560" style={{ position: "absolute", overflow: "visible" }}><g fill="#fff" stroke="#b9dcee" strokeWidth="5">{[[248, 235, 44], [512, 235, 44], [276, 170, 54], [484, 170, 54], [330, 122, 60], [430, 122, 60], [380, 84, 62], [380, 150, 50]].map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r + 3 * Math.sin(t * 5 + i)} />)}</g></svg>;
  const W = 700 - 570 * open, folds = 9;
  return (
    <AbsoluteFill style={{ backgroundColor: "#bfe6f2", backgroundImage: "linear-gradient(rgba(255,255,255,.7) 6px,transparent 6px),linear-gradient(90deg,rgba(255,255,255,.7) 6px,transparent 6px)", backgroundSize: "120px 120px" }}>
      <Draw>
        <rect x="-10" y="1700" width="1100" height="240" fill="#f3e3cf" />
        <path d="M900 1500 V520 Q900 452 830 452 H640" fill="none" strokeWidth="34" /><path d="M900 1500 V520 Q900 452 830 452 H640" fill="none" stroke="#dfe6ee" strokeWidth="18" />
        <path d="M470 510 Q480 440 560 440 Q640 440 650 510Z" fill="#dfe6ee" />
      </Draw>
      <Doll k={k} outfit={after ? s.outfit : s.before} face={f.face} pose={after ? f.pose ?? "stand" : "stand"} x={540} foot={foot} size={size} shadow={false} {...alive(s, t, f)} over={after ? undefined : foam} />
      <svg width="1080" height="1920" style={{ position: "absolute", opacity: wet }}>
        {Array.from({ length: 26 }, (_, i) => { const x = 360 + (i * 83) % 400, q = ((t * 1.5 + i * 0.37) % 1); return <path key={i} d={`M${x + (x - 560) * q * 0.35} ${520 + q * 620} v${34 + (i % 3) * 12}`} stroke="#5fb6e6" strokeWidth="8" strokeLinecap="round" opacity=".7" />; })}
      </svg>
      <Draw>
        <path d="M150 1590 Q150 1760 300 1760 H780 Q930 1760 930 1590Z" fill="#fff" /><rect x="120" y="1560" width="840" height="46" rx="23" fill="#fff" />
        <path d={`M190 985 H${190 + W} V1580 Q${190 + W / 2} 1606 190 1580Z`} fill={k.accent} />
        {Array.from({ length: folds }, (_, i) => <path key={i} d={`M${190 + (W * (i + 0.5)) / folds} 1010 Q${190 + (W * (i + 0.5)) / folds + 9 * Math.sin(t * 2 + i)} 1300 ${190 + (W * (i + 0.5)) / folds} 1576`} fill="none" stroke="#fff" strokeWidth={open > 0.5 ? 4 : 10} opacity=".45" />)}
        <path d="M110 970 H970" strokeWidth="26" /><path d="M110 970 H970" stroke={k.gold} strokeWidth="12" />
        {Array.from({ length: folds }, (_, i) => <circle key={i} cx={190 + (W * (i + 0.5)) / folds} cy="976" r="17" fill="none" />)}
        {[[230, 1560, 42], [310, 1546, 56], [420, 1558, 44], [690, 1556, 48], [780, 1544, 58], [860, 1560, 40]].map(([x, y, r], i) => <circle key={i} cx={x} cy={y + 4 * Math.sin(t * 3 + i)} r={r} fill="#fff" stroke="#b9dcee" strokeWidth="5" />)}
      </Draw>
      {[...Array(7)].map((_, i) => { const q = (u * 0.28 + i / 7) % 1; return <div key={i} style={{ position: "absolute", left: 60 + (i * 157) % 860, top: 1250 - q * 800, width: 210, height: 210, borderRadius: "50%", background: "radial-gradient(closest-side,rgba(255,255,255,.75),rgba(255,255,255,0))", opacity: Math.sin(q * Math.PI) * (0.35 + 0.65 * wet) }} />; })}
      {!after && [0, 1, 2, 3].map((i) => { const q = (u * 0.55 + i / 4) % 1, left = i % 2; return <div key={i} style={{ position: "absolute", left: (left ? 270 - q * 120 : 750 + q * 90) + Math.sin(q * 9 + i) * 18, top: 860 - q * 330, opacity: Math.sin(q * Math.PI), transform: `rotate(${left ? -12 : 12}deg)` }}>
        <svg width="90" height="110" viewBox="0 0 90 110"><path d={i % 3 ? "M34 88 V16 L78 6 V78" : "M34 90 V10 Q40 34 70 40"} fill="none" stroke={k.accent} strokeWidth="11" strokeLinejoin="round" strokeLinecap="round" /><ellipse cx="22" cy="90" rx="17" ry="13" fill={k.accent} />{i % 3 ? <ellipse cx="66" cy="80" rx="17" ry="13" fill={k.accent} /> : null}</svg></div>; })}
      <Burst x={560} y={1050} u={t - O} k={k} />
      <Captions words={s.words} t={t} k={k} top={250} size={88} />
      <Label k={k} text={s.title} at={O + 0.15} t={t} />
    </AbsoluteFill>
  );
};

// A sheet mask and two slices of cucumber, very calm, until the doorbell rings at `ring`.
const FaceMask: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), R = s.ring as number | null, on = R !== null && t >= R, u = R === null ? -1 : t - R, m = alive(s, t, f), [[ax, ay], [bx, by]] = eyesOf(k, f.face), cx = (ax + bx) / 2, cy = (ay + by) / 2;
  const slice = (x: number, y: number, d: number) => <g transform={`translate(${x + (on ? d * u * 420 : 0)} ${y + (on ? u * u * 1500 - u * 620 : 0)}) rotate(${on ? d * u * 400 : 0})`} opacity={on ? 1 - ramp(u, 0.7, 0.9) : 1}><circle r="47" fill="#d8f2b0" stroke="#4e9a4a" strokeWidth="10" />{[0, 60, 120, 180, 240, 300].map((a) => <ellipse key={a} cx="0" cy="-20" rx="5" ry="10" fill="#f7ffe3" stroke="#a9d27a" strokeWidth="3" transform={`rotate(${a})`} />)}</g>;
  const hole = (x: number, y: number, rx: number, ry: number) => `M${x - rx} ${y} a${rx} ${ry} 0 1 0 ${2 * rx} 0 a${rx} ${ry} 0 1 0 ${-2 * rx} 0Z`;
  const sheet = <svg width="760" height="1560" style={{ position: "absolute", overflow: "visible" }}><g strokeLinejoin="round"><path fillRule="evenodd" d={`M${cx - 150} ${cy - 10} Q${cx - 146} ${cy - 136} ${cx} ${cy - 138} Q${cx + 146} ${cy - 136} ${cx + 150} ${cy - 10} Q${cx + 144} ${cy + 120} ${cx + 74} ${cy + 190} Q${cx} ${cy + 226} ${cx - 74} ${cy + 190} Q${cx - 144} ${cy + 120} ${cx - 150} ${cy - 10}Z ${hole(ax, ay, 38, 25)} ${hole(bx, by, 38, 25)} ${hole(cx, cy + 128, 72, 45)}`} fill="#fff" fillOpacity=".9" stroke="#b9dcee" strokeWidth="5" /><path d={`M${cx - 14} ${cy + 66} Q${cx} ${cy + 78} ${cx + 14} ${cy + 66} M${cx - 96} ${cy + 70} q16 12 30 4 M${cx + 96} ${cy + 70} q-16 12 -30 4`} fill="none" stroke="#b9dcee" strokeWidth="5" strokeLinecap="round" />{slice(ax, ay, -1)}{slice(bx, by, 1)}</g></svg>;
  return (
    <AbsoluteFill style={{ background: on ? "repeating-linear-gradient(90deg,#ffd0d6 0 90px,#ffdfe3 90px 180px)" : "repeating-linear-gradient(90deg,#cfeee4 0 90px,#def5ee 90px 180px)" }}>
      <Draw><rect x="50" y="880" width="230" height="26" rx="6" fill="#c98f5c" /><path d="M96 880 L86 800 H156 L146 880Z" fill="#fff" /><path d="M121 800 Q70 730 96 670 Q124 710 121 800 Q132 700 172 690 Q168 760 121 800" fill="#5fbf86" /><rect x="196" y="820" width="52" height="60" rx="8" fill={k.accent} /></Draw>
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={2030 - (u > 0 && u < 0.4 ? Math.sin((u / 0.4) * Math.PI) * 90 : 0)} size={1} shadow={false} {...m} tilt={on ? m.tilt : 4 * Math.sin(t * 1.3)} over={sheet} />
      <Draw><rect x="-10" y="1470" width="1100" height="56" fill="#fff" /><rect x="-10" y="1526" width="1100" height="430" fill="#e9c9a4" />{[[170, 120], [905, 90]].map(([x, h], i) => <g key={x}><rect x={x - 48} y={1470 - h} width="96" height={h} rx="12" fill={i ? "#fff6d2" : tint(k.accent, 45)} /><path d={`M${x} ${1470 - h} v-20`} strokeWidth="6" /><path d={`M${x} ${1450 - h} q-24 -30 ${3 * Math.sin(t * 9 + i)} -70 q26 38 ${-3 * Math.sin(t * 9 + i)} 70Z`} fill="#ff9f43" strokeWidth="6" /></g>)}</Draw>
      {!on && [0, 1, 2, 3, 4].map((i) => { const z = ((t - s.from) * 0.3 + i / 5) % 1; return <div key={i} style={{ position: "absolute", left: (i % 2 ? 850 : 140) + 34 * Math.sin(z * 8 + i), top: 1180 - z * 640, width: 60 + i * 9, height: 60 + i * 9, borderRadius: "50%", border: "6px solid #fff", background: "rgba(255,255,255,.35)", boxSizing: "border-box", opacity: Math.sin(z * Math.PI) }} />; })}
      {on && <><Draw><g transform={`translate(880 640) rotate(${18 * Math.sin(t * 46)} 0 -90)`}><path d="M-84 60 Q-60 30 -60 -20 Q-60 -90 0 -90 Q60 -90 60 -20 Q60 30 84 60Z" fill={k.gold} /><circle cy="76" r="19" fill={k.gold} /></g></Draw><Label k={k} text={s.shout} at={R! + 0.08} t={t} top={350} size={110} /></>}
      <Captions words={s.words} t={t} k={k} top={250} size={88} />
      {!on && <Label k={k} text={s.title} at={s.from + 0.25} t={t} top={350} size={80} />}
    </AbsoluteFill>
  );
};

// The order of a routine: a step for each product, one on top of the other.
const Routine: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), steps = s.steps as { item: string; text: string; at: number }[], n = steps.length, high = n > 4 ? 178 : 208, last = steps[n - 1].at, inset = (i: number) => 376 + i * 22;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(rgba(255,255,255,.6) 9px,transparent 10px) 0 0/90px 90px, ${s.night ? "#cfc8f3" : tint(k.accent, 28)}` }}>
      <Draw>{s.night ? <path d="M250 480 A90 90 0 1 0 300 640 A74 74 0 1 1 250 480Z" fill="#fff6d2" /> : <g transform="translate(200 540)">{Array.from({ length: 10 }, (_, i) => <path key={i} d="M0 -92 V-122" transform={`rotate(${i * 36 + t * 20})`} stroke={k.gold} strokeWidth="16" />)}<circle r="70" fill={k.gold} /></g>}<rect x="-10" y="1590" width="1100" height="360" fill="#fff" /></Draw>
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={205} foot={1650} size={0.64} {...alive(s, t, f)} />
      {steps.map((p, i) => { const q = pop(t, p.at, 13, 170), left = inset(i), w = 1024 - left; return t >= p.at && <div key={i} style={{ position: "absolute", left, top: 1590 - (i + 1) * high, width: w, height: high - 12, transformOrigin: "50% 100%", transform: `translateX(${(1 - q) * 700}px)` }}>
        <svg width={w} height={high - 12} style={{ position: "absolute", overflow: "visible" }}><g {...S9}><rect x="4" y="4" width={w - 8} height={high - 20} rx="28" fill={CLIPS[(i * 2 + 4) % CLIPS.length]} /><circle cx="70" cy={high / 2 - 6} r="42" fill="#fff" /></g></svg>
        <div style={{ ...k.font, position: "absolute", left: 28, top: high / 2 - 6 - 36, width: 84, textAlign: "center", fontSize: 60, lineHeight: "72px", color: k.ink }}>{i + 1}</div>
        <div style={{ position: "absolute", left: 122, top: high / 2 - 6 - 66, filter: EDGE }}><Product what={p.item} k={k} n={i} high={132} /></div>
        <div style={{ position: "absolute", left: 262, top: 0, height: high - 12, display: "flex", alignItems: "center" }}><Big k={k} size={fitAll(steps.map((z) => z.text), 1024 - inset(n - 1) - 268, 64)}>{p.text}</Big></div></div>; })}
      <Burst x={700} y={1590 - n * high} u={t - last - 0.3} k={k} />
      <Captions words={s.words} t={t} k={k} top={250} size={88} />
    </AbsoluteFill>
  );
};

// Third, second... and first: three products go up on the podium at their words.
const Podium: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), list = s.places as { item: string; text: string; at: number }[], top = list[2].at, won = t >= top, spot = [[880, 1430], [200, 1370], [540, 1290]];
  return (
    <AbsoluteFill style={{ background: "repeating-linear-gradient(90deg,#6a4fc4 0 90px,#745ad0 90px 180px)" }}>
      {won && <AbsoluteFill style={{ opacity: ramp(t, top, top + 0.2) }}><Rays t={t} a={tint(k.gold, 72)} b={tint(k.gold, 46)} /></AbsoluteFill>}
      {!won && <svg width="1080" height="1920" style={{ position: "absolute" }}>{[160, 920].map((x, i) => <path key={x} d={`M${x} 200 L${x + (i ? -1 : 1) * (170 + 150 * Math.sin(t * 1.6 + i))} 1650 h${i ? -330 : 330}Z`} fill="#fff" opacity=".16" />)}</svg>}
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={1745} size={0.82} shadow={false} {...alive(s, t, f)} />
      <Draw><rect x="-10" y="1650" width="1100" height="300" fill="#3b2a80" /><rect x="40" y="1370" width="330" height="290" fill="#dfe6ee" /><rect x="710" y="1430" width="330" height="230" fill="#e7b98a" /><rect x="366" y="1290" width="348" height="370" fill={k.gold} /></Draw>
      {list.map((p, i) => { const [x, y] = spot[i], q = pop(t, p.at, 10, 150); return <React.Fragment key={i}>
        <div style={{ position: "absolute", left: x - 150, top: y + 12, width: 300, textAlign: "center", ...k.font, fontSize: 112, lineHeight: 1.05, color: LINE }}>{3 - i}</div>
        {t >= p.at && <><div style={{ position: "absolute", left: x - 110, top: y - 214 - (1 - q) * 700, filter: EDGE, transform: i === 2 ? `scale(${1.08 + 0.04 * Math.sin(t * 8)})` : undefined, transformOrigin: "50% 100%" }}><Product what={p.item} k={k} n={i} high={220} /></div>
          <div style={{ position: "absolute", left: x - 180, top: y + 134, width: 360, display: "flex", justifyContent: "center", transform: `scale(${q})` }}><div style={{ ...k.font, background: "#fff", border: `6px solid ${LINE}`, borderRadius: 18, padding: "2px 16px", fontSize: fitAll(list.map((z) => z.text), 250, 48), lineHeight: 1.2, color: k.ink, whiteSpace: "nowrap" }}>{p.text}</div></div></>}</React.Fragment>; })}
      <Burst x={540} y={1100} u={t - top} k={k} big={1.6} />
      {won && <svg width="1080" height="1920" style={{ position: "absolute" }}>{Array.from({ length: 30 }, (_, i) => { const y = ((t - top) * (420 + (i % 5) * 70) + (i * 97) % 500) - 500; return <rect key={i} x={(i * 173) % 1060} y={y} width="20" height="30" rx="4" fill={CLIPS[i % 6]} transform={`rotate(${t * 200 + i * 40} ${(i * 173) % 1060 + 10} ${y + 15})`} />; })}</svg>}
      <Captions words={s.words} t={t} k={k} top={250} size={88} dark={!won} />
      <Label k={k} text={s.title} at={top + 0.2} t={t} top={350} />
    </AbsoluteFill>
  );
};

// A magnifying glass goes down a label and gives each ingredient or promise its mark.
const Magnifier: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), points = s.points as { text: string; mark: string; at: number }[], n = points.reduce((c, p, i) => (t >= p.at - 0.25 ? i : c), 0), row = (i: number) => 868 + i * 140, first = points[0].at - 0.3;
  const y = points.reduce((z, p, i) => z + (i ? (row(i) - row(i - 1)) * ramp(t, p.at - 0.3, p.at) : 0), row(0)), near = ramp(t, first, first + 0.3);
  return (
    <AbsoluteFill style={{ background: `radial-gradient(rgba(255,255,255,.6) 9px,transparent 10px) 0 0/90px 90px, ${tint("#35b586", 36)}` }}>
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={196} foot={1660} size={0.62} {...alive(s, t, f)} />
      <div style={{ position: "absolute", left: 390, top: 500, width: 630, height: 296 + points.length * 140, boxSizing: "border-box", background: "#fff", border: `9px solid ${LINE}`, borderRadius: 40, transform: `scale(${pop(t, s.from + 0.02)})` }}>
        <div style={{ height: 238, display: "flex", alignItems: "center", gap: 18, padding: "0 30px", borderBottom: `7px solid ${LINE}`, background: tint(k.accent, 22), borderRadius: "30px 30px 0 0" }}><Product what={s.item} k={k} n={1} high={190} /><div style={{ ...k.font, fontSize: fit(s.name, 330, 66), color: k.ink, whiteSpace: "nowrap" }}>{s.name}</div></div>
      </div>
      {points.map((p, i) => { const seen = t >= p.at; return <div key={i} style={{ position: "absolute", left: 420, top: row(i) - 50, width: 580, height: 100, display: "flex", alignItems: "center", gap: 20 }}>
        {seen ? <><div style={{ transform: `scale(${pop(t, p.at + 0.05)})`, display: "flex" }}><Mark mark={p.mark} size={84} /></div><div style={{ ...k.font, fontSize: fitAll(points.map((q) => q.text), 400, 62), color: p.mark === "no" ? MARKS.no[0] : k.ink, whiteSpace: "nowrap", transformOrigin: "0 50%", transform: `scale(${pop(t, p.at)})` }}>{p.text}</div></> : <><div style={{ width: 60, height: 60, borderRadius: 30, background: "#e3e6ef", margin: "0 12px" }} /><div style={{ width: 230 + (i * 67) % 130, height: 30, borderRadius: 15, background: "#e3e6ef" }} /></>}</div>; })}
      {near > 0 && t < points[points.length - 1].at + 0.7 && <Draw><g transform={`translate(${1002 + 300 * (1 - near)} ${y + 6}) rotate(${6 * Math.sin(t * 5)})`}><path d="M48 58 L112 142" strokeWidth="44" /><path d="M48 58 L112 142" stroke={k.accent} strokeWidth="27" /><circle r="78" fill="#dff4ff" fillOpacity=".5" strokeWidth="26" /><circle r="78" fill="none" stroke={k.gold} strokeWidth="11" /><path d="M-44 -24 Q-32 -46 -8 -50" fill="none" stroke="#fff" strokeWidth="11" /></g></Draw>}
      <Captions words={s.words} t={t} k={k} top={250} size={88} />
      <Label k={k} text={s.title} at={points[points.length - 1].at + 0.5} t={t} top={350} size={76} />
    </AbsoluteFill>
  );
};

// A wheel of fortune that decides the look: at `stop` the face and the clothes change to what it says.
const LookWheel: React.FC<SceneProps> = ({ s, t, k }) => {
  const opts = s.options as { text: string; look: string; outfit: string }[], f = faceNow(s, t), S = s.stop as number, done = t >= S, n = opts.length, slice = 360 / n, R = 285, CX = 540, CY = 672, won = opts[s.result], total = 360 * 5 - s.result * slice - slice / 2, go = Math.max(0.4, S - s.from - 0.2), z = Math.min(1, Math.max(0, (t - s.from - 0.2) / go)), turn = total * (1 - Math.pow(1 - z, 2.6)), arc = (a: number, r: number) => `${r * Math.sin((a * Math.PI) / 180)} ${-r * Math.cos((a * Math.PI) / 180)}`;
  const face = done && won.look ? `${won.look}/${f.face.split("/").pop()}` : f.face, sizeOf = fitAll(opts.map((o) => o.text), 225, 60);
  return (
    <AbsoluteFill>
      <Rays t={t} a={done ? tint(k.gold, 72) : tint(k.accent, 34)} b={done ? tint(k.gold, 46) : tint(k.accent, 20)} />
      <Draw><g transform={`translate(${CX} ${CY})`}><circle r={R + 22} fill={k.gold} /><g transform={`rotate(${turn})`}>{opts.map((_, i) => <path key={i} d={`M0 0 L${arc(i * slice, R)} A${R} ${R} 0 ${slice > 180 ? 1 : 0} 1 ${arc((i + 1) * slice, R)}Z`} fill={CLIPS[(i + 1) % 6]} strokeWidth="6" />)}</g>{Array.from({ length: 16 }, (_, i) => <circle key={i} cx={(R + 11) * Math.sin(i * 0.3927)} cy={-(R + 11) * Math.cos(i * 0.3927)} r="8" fill={(i + Math.floor(t * 6)) % 2 ? "#fff" : "#ff9f43"} strokeWidth="4" />)}</g></Draw>
      <div style={{ position: "absolute", left: CX, top: CY, transform: `rotate(${turn}deg)` }}>{opts.map((o, i) => <div key={i} style={{ position: "absolute", left: 0, top: -30, width: R - 20, height: 60, transformOrigin: "0 30px", transform: `rotate(${(i + 0.5) * slice - 90}deg)`, display: "flex", alignItems: "center", justifyContent: "flex-end" }}><Big k={k} size={sizeOf}>{o.text}</Big></div>)}</div>
      <Draw><circle cx={CX} cy={CY} r="44" fill="#fff" /><path d={`M${CX - 38} ${CY - R - 46} H${CX + 38} L${CX} ${CY - R + 34}Z`} fill="#e5405e" transform={`rotate(${done ? 0 : 9 * Math.sin(t * 40) * (1 - z)} ${CX} ${CY - R - 46})`} /></Draw>
      <Doll k={k} outfit={done && won.outfit ? won.outfit : s.outfit} face={face} pose={f.pose ?? "stand"} x={540} foot={1800} size={0.565} {...alive(s, t, f)} spin={t > S && t < S + 0.3 ? Math.cos(((t - S) / 0.3) * Math.PI * 2) : 1} />
      <Burst x={540} y={1250} u={t - S} k={k} big={1.5} />
      <Label k={k} text={won.text} at={S + 0.25} t={t} top={1500} size={104} />
      <Captions words={s.words} t={t} k={k} top={240} size={74} />
    </AbsoluteFill>
  );
};

const Firework: React.FC<{ x: number; y: number; u: number; color: string; big?: number }> = ({ x, y, u, color, big = 1 }) => u > 0 && u < 1.3 ? <g transform={`translate(${x} ${y + u * u * 40})`} opacity={1 - ramp(u, 0.7, 1.3)} stroke={color} strokeWidth="9" strokeLinecap="round">{Array.from({ length: 16 }, (_, i) => { const a = (i / 16) * 2 * Math.PI, r = 190 * big * (1 - Math.pow(1 - Math.min(1, u * 1.4), 3)) * (i % 2 ? 0.66 : 1); return <path key={i} d={`M${Math.cos(a) * r * 0.62} ${Math.sin(a) * r * 0.62} L${Math.cos(a) * r} ${Math.sin(a) * r}`} />; })}<circle r={16 * Math.max(0, 1 - u * 2)} fill="#fff" stroke="none" /></g> : null;
const Fireworks: React.FC<{ t: number; at: number; k: Look }> = ({ t, at, k }) => <svg width="1080" height="1920" style={{ position: "absolute", overflow: "visible" }}>{t > at && Array.from({ length: 7 }, (_, i) => { const u = (t - at - i * 0.21) % 1.5, turn = Math.floor((t - at - i * 0.21) / 1.5); return <Firework key={i} x={[170, 900, 300, 820, 120, 960, 540][i] + ((turn * 47) % 60)} y={[760, 700, 1080, 1020, 1330, 1300, 640][i]} u={u} color={["#ffd45c", k.accent, "#7df0ff", "#fff", "#ff9f43", "#c9a6ff", "#7df0b0"][(i + turn) % 7]} big={0.8 + (i % 3) * 0.25} />; })}</svg>;
// Twelve strokes and twelve grapes, from `start` to `twelve`, as in Spain on New Year's Eve.
const Grapes: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), A = s.start as number, Z = s.twelve as number, beat = (Z - A) / 11, done = t >= Z + 0.12, n = t < A ? 0 : Math.min(12, Math.floor((t - A) / beat + 1e-6) + 1), since = t < A ? 9 : t - (A + (n - 1) * beat), size = 0.84, foot = 2090, mouth = foot - (1505 - 525) * size, ring = since < 0.25 ? 1 - since / 0.25 : 0, m = alive(s, t, f);
  const place = (i: number) => [380 + (i % 6) * 64, 1486 + Math.floor(i / 6) * 56];
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#141a4a,#3b2a80)" }}>
      <svg width="1080" height="1920" style={{ position: "absolute" }}>{Array.from({ length: 30 }, (_, i) => <circle key={i} cx={(i * 197) % 1080} cy={210 + (i * 331) % 1150} r={3 + (i % 3) * 2 + Math.sin(t * 3 + i)} fill="#fff" opacity=".8" />)}</svg>
      {done && <Fireworks t={t} at={Z + 0.12} k={k} />}
      <Draw><g transform={`translate(540 602) rotate(${ring * 3 * (n % 2 ? 1 : -1)}) scale(${1 + ring * 0.05})`}><circle r="238" fill={k.gold} /><circle r="204" fill="#fffdf2" />{Array.from({ length: 12 }, (_, i) => <path key={i} d={`M0 ${-184} V${i % 3 ? -164 : -146}`} strokeWidth={i % 3 ? 9 : 15} transform={`rotate(${i * 30})`} />)}<path d="M0 0 V-104" strokeWidth="21" transform={`rotate(${done || n === 12 ? 0 : -2})`} /><path d="M0 0 V-150" strokeWidth="13" transform={`rotate(${n >= 1 ? 0 : -8})`} stroke={k.accent} /><circle r="17" fill={LINE} /></g></Draw>
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={foot} size={size} shadow={false} {...m} tilt={m.tilt + ring * 5} />
      <Draw><rect x="-10" y="1540" width="1100" height="410" fill="#fff" /><path d="M-10 1540 H1090" /><ellipse cx="540" cy="1546" rx="256" ry="52" fill="#dfe6ee" /><ellipse cx="540" cy="1536" rx="196" ry="32" fill="#fff" strokeWidth="5" />
        {Array.from({ length: 12 }, (_, i) => { const j = 11 - i, eaten = j < n, [x0, y0] = place(11 - j), fly = eaten ? Math.min(1, (t - (A + j * beat)) / Math.min(0.3, beat * 0.8)) : 0; if (fly >= 1) return null; const x = x0 + (540 - x0) * fly, y = y0 + (mouth - y0) * fly - Math.sin(fly * Math.PI) * 130; return <g key={i} transform={`translate(${x} ${y}) scale(${1 - 0.35 * fly})`}><circle r="33" fill="#a8d65c" /><path d="M-15 -10 Q-10 -20 2 -21" fill="none" stroke="#fff" strokeWidth="7" /></g>; })}</Draw>
      {n > 0 && !done && <div key={n} style={{ position: "absolute", left: 800, top: 780, width: 200, height: 200, borderRadius: 100, background: k.accent, border: `9px solid ${LINE}`, boxSizing: "border-box", ...k.font, fontSize: 118, lineHeight: "182px", textAlign: "center", color: "#fff", transform: `scale(${0.75 + 0.25 * pop(since, 0)}) rotate(6deg)` }}>{n}</div>}
      {done && <Burst x={540} y={1100} u={t - Z - 0.12} k={k} big={1.7} />}
      <Captions words={s.words} t={t} k={k} top={240} size={76} dark />
      <Label k={k} text={s.title} at={Z + 0.2} t={t} top={1396} size={104} width={820} />
    </AbsoluteFill>
  );
};

// The year changes at `at`: the numbers turn over, two glasses meet and the fireworks start.
const NewYear: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), A = s.at as number, on = t >= A, old = String(s.old), next = String(s.year), clink = ramp(t, A + 0.1, A + 0.4, Easing.in(Easing.quad)), after = Math.max(0, t - A - 0.4), nudge = after > 0 && after < 0.4 ? Math.sin(after * 22) * 12 * (1 - after / 0.4) : 0;
  const glass = (d: number) => <g transform={`translate(${540 + d * (640 - 552 * clink) + d * nudge} 1400) scale(1.1) rotate(${d * (26 - 38 * clink)})`}><path d="M0 40 V190 M-54 194 H54" strokeWidth="24" /><path d="M0 40 V190 M-54 194 H54" stroke="#fff" strokeWidth="10" /><path d="M-46 -150 H46 Q54 40 0 44 Q-54 40 -46 -150Z" fill="#fff" fillOpacity=".55" /><path d="M-47 -92 H47 Q48 32 0 36 Q-48 32 -47 -92Z" fill="#ffd45c" strokeWidth="5" />{[0, 1, 2, 3].map((i) => { const z = (t * 0.9 + i / 4) % 1; return <circle key={i} cx={-20 + i * 13} cy={18 - z * 96} r="5" fill="#fff" stroke="none" />; })}</g>;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#141a4a,#5a2f86 75%)" }}>
      <Fireworks t={t} at={A + 0.05} k={k} />
      <Draw>{[[0, 1240, 170], [170, 1340, 150], [320, 1190, 130], [630, 1290, 170], [800, 1180, 130], [930, 1320, 160]].map(([x, y, w], i) => <g key={i}><rect x={x} y={y} width={w} height={1700 - y} fill="#241a52" strokeWidth="6" />{Array.from({ length: 8 }, (_, j) => <rect key={j} x={x + 26 + (j % 2) * (w - 82)} y={y + 34 + Math.floor(j / 2) * 78} width="28" height="38" rx="4" stroke="none" fill={(i * 3 + j * 5 + Math.floor(t)) % 4 ? "#ffd98a" : "#3b2a80"} />)}</g>)}</Draw>
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={2075 - (on ? Math.abs(Math.sin((t - A) * 7)) * 24 : 0)} size={0.9} shadow={false} {...alive(s, t, f)} />
      <Draw><rect x="-10" y="1640" width="1100" height="310" fill="#3b2a80" /></Draw>
      <div style={{ position: "absolute", left: 0, top: 356, width: 1080, display: "flex", justifyContent: "center", gap: 16 }}>{Array.from(next).map((c, i) => { const q = ramp(t, A + i * 0.05, A + 0.22 + i * 0.05, Easing.linear), same = old[i] === c, turned = same || q > 0.5; return <div key={i} style={{ width: 176, height: 232, borderRadius: 30, border: `9px solid ${LINE}`, boxSizing: "border-box", background: on && !same && turned ? k.gold : "#fff", ...k.font, fontSize: 184, lineHeight: "214px", textAlign: "center", color: k.ink, transform: `scaleY(${same ? 1 : Math.abs(Math.cos(q * Math.PI))}) translateY(${on ? 0 : 3 * Math.sin(t * 9 + i)}px)` }}>{turned ? c : old[i] ?? ""}</div>; })}</div>
      {t > A && <Draw>{glass(-1)}{glass(1)}{clink >= 1 && after < 0.5 && [-60, -25, 25, 60].map((a) => <path key={a} d={`M0 ${-60 - after * 120} V${-110 - after * 120}`} transform={`translate(540 1330) rotate(${a})`} stroke={k.gold} strokeWidth="14" opacity={1 - after * 2} />)}</Draw>}
      <Burst x={540} y={900} u={t - A} k={k} big={1.7} />
      <Captions words={s.words} t={t} k={k} top={244} size={82} dark />
      <Label k={k} text={s.title} at={A + 0.5} t={t} top={606} size={84} />
    </AbsoluteFill>
  );
};

// New Year's resolutions: each is written at its word, and gets a tick, a question mark or is crossed out.
const Resolutions: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), points = s.points as { text: string; mark: string; at: number; until: number }[], sizeOf = fitAll(points.map((p) => p.text), 520, 64);
  return (
    <AbsoluteFill style={{ background: `radial-gradient(rgba(255,212,92,.5) 9px,transparent 10px) 0 0/90px 90px, #2c2466` }}>
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={196} foot={1670} size={0.62} {...alive(s, t, f)} />
      <Draw><rect x="400" y="470" width="630" height={230 + points.length * 150} rx="26" fill="#fffdf2" />{Array.from({ length: 8 }, (_, i) => <g key={i}><circle cx={450 + i * 76} cy="506" r="12" fill="#2c2466" strokeWidth="5" /><path d={`M${450 + i * 76} 506 V446`} stroke="#dfe6ee" strokeWidth="13" /></g>)}{points.map((_, i) => <path key={i} d={`M430 ${808 + i * 150} H1000`} stroke="#b9d4f0" strokeWidth="5" />)}</Draw>
      <div style={{ position: "absolute", left: 410, top: 540, width: 610, display: "flex", justifyContent: "center" }}><Big k={k} size={fit(s.title, 520, 92)} color={k.accent}>{s.title}</Big></div>
      {points.map((p, i) => { const letters = Array.from(p.text), n = Math.ceil(letters.length * ramp(t, p.at - 0.05, p.at + 0.4, Easing.linear)), cut = p.mark === "no" ? ramp(t, p.until, p.until + 0.2) : 0; return t >= p.at - 0.05 && <div key={i} style={{ position: "absolute", left: 432, top: 700 + i * 150, width: 580, height: 108, display: "flex", alignItems: "center", gap: 16 }}><div style={{ width: 92, display: "flex", transform: `scale(${pop(t, p.until)})` }}><Mark mark={p.mark} size={86} /></div><div style={{ position: "relative", ...k.font, fontSize: sizeOf, color: k.ink, whiteSpace: "nowrap", opacity: 1 - 0.3 * cut }}>{letters.slice(0, n).join("")}{cut > 0 && <div style={{ position: "absolute", left: -8, top: "52%", height: 8, borderRadius: 4, width: `calc(${cut * 100}% + 16px)`, background: MARKS.no[0], transform: "rotate(-2deg)" }} />}</div></div>; })}
      {!(s.follow && t >= s.follow.at) && <Captions words={s.words} t={t} k={k} top={250} size={88} dark />}
      {s.follow && t >= s.follow.at && <Row top={s.follow.handle ? 200 : 250} move={`scale(${pop(t, s.follow.at, 9, 170) * (1 + 0.025 * Math.sin((t - s.follow.at) * 7))}) rotate(-2deg)`}><Big k={k} size={fit(s.follow.big, 860, 130)} color={k.gold} edge={NIGHT}>{s.follow.big}</Big></Row>}
      {s.follow?.handle && t >= s.follow.at + 0.25 && <Row top={350} move={`scale(${pop(t, s.follow.at + 0.25)})`}><div style={{ ...k.font, background: "#fff", color: k.ink, fontSize: fit(s.follow.handle, 700, 50), lineHeight: 1.1, padding: "8px 40px", borderRadius: 60, whiteSpace: "nowrap" }}>{s.follow.handle}</div></Row>}
    </AbsoluteFill>
  );
};

const DRAW: Record<string, React.FC<SceneProps>> = { hook: Hook, photos: Photos, freeze: Freeze, globe: Globe, chat: Chat, cta: CallToAction, walk: Walk, carpet: Carpet, tears: Tears, pile: Pile, vanity: Vanity, change: Change, bed: Bed, shower: Shower, facemask: FaceMask, routine: Routine, podium: Podium, magnifier: Magnifier, wheel: LookWheel, grapes: Grapes, newyear: NewYear, resolutions: Resolutions };

export const PhotoReel: React.FC<PhotoReelProps> = ({ scenes, folder, accent, gold, ink, fontFile, doll }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps + 1e-4;
  useBrandFont("PhotoReelFont", fontFile);
  // a heavy brand font file is used as it is: asking for a bolder weight would make the browser thicken it
  const font: React.CSSProperties = fontFile
    ? { fontFamily: "PhotoReelFont, 'Segoe UI Emoji', 'Apple Color Emoji', sans-serif", fontWeight: 400 }
    : { fontFamily: "'Arial Black', 'Segoe UI Black', 'Segoe UI Emoji', 'Apple Color Emoji', sans-serif", fontWeight: 900 };
  const k: Look = { accent, gold, ink, font, doll, src: (n) => staticFile(`${folder}/${n}`) };
  const s = scenes.find((q) => t >= q.from && t < q.to) ?? scenes[scenes.length - 1];
  const View = s && DRAW[s.kind];
  if (!View) return null;
  const enter = s.from > 0 ? 1 - ramp(t, s.from, s.from + 0.2, Easing.out(Easing.cubic)) : 0;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${1 + enter * 0.22}) rotate(${enter * 1.6}deg)`, filter: enter > 0.02 ? `blur(${enter * 9}px)` : undefined }}>
        <View key={s.from} s={s} t={t} k={k} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const PhotoReelComposition: React.FC = () => (
  <Composition
    id="PhotoReel" component={PhotoReel} durationInFrames={600} fps={30} width={1080} height={1920}
    defaultProps={{ scenes: [], total: 20, folder: "photoreel", accent: "#ff4f8b", gold: "#ffc83d", ink: "#1f1a3d", fontFile: "" }}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(1, Math.round(props.total * 30)) })}
  />
);
