// A fast vertical Reel made from a few photos of the presenter and one voice file, with several kinds of scene: a hook in huge
// letters, the photos dropping in, a freeze with the name, a flight round a turning globe, a chat request and a call to action.
// Four more are for the paper doll of paperdoll.py (the real face on a small drawn body): walking in, driving past signs and braking,
// the doors of a lift closing on it, a red carpet with camera flashes, crying until it floats, a pile of messages falling on it, a
// video game with obstacles to jump, a change of clothes, in bed at the start or the end of the day, and everyday life
// (shower, video call, fitting room, shop, parcel, before and after, coffee, treadmill, dinner, sofa).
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
type Clothes = { hands: string[]; walk: string[]; grips?: Record<string, number[][]>; feet?: Record<string, number>; tilts?: Record<string, number>; ownFaces?: boolean };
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
  const ring = s.alarm ? Math.sin(t * 60) * 7 : 0, u = t - s.from, rise = s.alarm ? 1 - pop(t, s.from + 0.05, 10, 150) : 0;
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
      </g>{[0, 1].map((i) => <path key={i} d={`M${862 - i * 26} ${1130 - i * 22} Q${842 - i * 30} ${1180 - i * 4} ${858 - i * 30} ${1230 + i * 14}`} fill="none" stroke={k.accent} strokeWidth="11" strokeLinecap="round" opacity={(u * 5 + i * 0.5) % 1 < 0.6 ? 1 : 0.15} />)}</svg>}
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
const Wheel: React.FC<{ x: number; turn: number }> = ({ x, turn }) => (
  <g transform={`translate(${x} 352) rotate(${turn})`}>
    <circle r="92" fill="#2b2f3d" stroke={LINE} strokeWidth="7" /><circle r="56" fill="#f4f1ea" stroke={LINE} strokeWidth="6" />
    {[0, 72, 144, 216, 288].map((a) => <rect key={a} x="-7" y="-52" width="14" height="40" rx="6" fill="#b9bccb" transform={`rotate(${a})`} />)}
    <circle r="15" fill={LINE} />
  </g>
);
const Drive: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), V = 860, B = s.brake as number | null, stopping = 0.45;
  // how far the car has gone: steady, then slowing to a stop from the brake
  const gone = (q: number) => {
    if (B === null || q < B) return V * (q - s.from);
    const u = Math.min(q - B, stopping);
    return V * (B - s.from) + V * (u - (u * u) / (2 * stopping));
  };
  const d = gone(t), braked = B !== null && t >= B, u = braked ? t - B! : 0;
  const nose = braked ? 5.5 * Math.sin(Math.min(1, u / 0.55) * Math.PI) - 1.6 * Math.sin(Math.max(0, Math.min(1, (u - 0.5) / 0.35)) * Math.PI) : 0;
  const moving = braked ? Math.max(0, 1 - u / stopping) : 1, bump = Math.sin(t * 31) * 3 * moving;
  const enter = 1 - ramp(t, s.from, s.from + 0.45, Easing.out(Easing.cubic)), hills = (part: number, wide: number) => -((d * part) % wide);
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#9fdcf5,#d9f3fb 46%,#fdf3d8 62%)" }}>
      <div style={{ position: "absolute", left: 800, top: 215, width: 150, height: 150, borderRadius: 99, background: "#ffe08a", boxShadow: "0 0 0 26px rgba(255,224,138,.35)" }} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        <g transform={`translate(${hills(0.1, 1200)} 0)`}>{[0, 1200, 2400].map((x) => <path key={x} transform={`translate(${x} 0)`} d="M0 1230 Q170 930 380 1110 Q560 880 800 1090 Q1000 960 1200 1230Z" fill="#b5dfb4" />)}</g>
        <g transform={`translate(${hills(0.28, 900)} 0)`}>{[0, 900, 1800].map((x) => (
          <g key={x} transform={`translate(${x} 0)`}><path d="M0 1290 Q230 1080 470 1200 Q690 1100 900 1290Z" fill="#8ccc92" />
            {[130, 610, 760].map((q, i) => <g key={q}><rect x={q - 9} y={1180 + i * 8} width="18" height="90" fill="#9a6b4a" /><circle cx={q} cy={1150 + i * 8} r={62 - i * 8} fill="#5fb072" /></g>)}</g>
        ))}</g>
        <rect y="1270" width="1080" height="650" fill="#7cc584" /><rect y="1400" width="1080" height="330" fill="#6b6f80" /><rect y="1400" width="1080" height="12" fill="#e9e4d8" /><rect y="1718" width="1080" height="12" fill="#e9e4d8" />
        <g transform={`translate(${hills(1, 260)} 0)`}>{[0, 1, 2, 3, 4, 5].map((i) => <rect key={i} x={i * 260} y="1628" width="140" height="18" rx="6" fill="#ffe9a8" />)}</g>
        {braked && <g fill="#3b3e4c" opacity=".75"><rect x={300 - (d - gone(B!))} y="1590" width={d - gone(B!)} height="13" rx="6" /><rect x={802 - (d - gone(B!))} y="1590" width={d - gone(B!)} height="13" rx="6" /></g>}
      </svg>
      {(s.signs as { text: string; at: number }[]).map((g, i) => {
        const x = 540 + gone(g.at) - d;
        if (x < -420 || x > 1500) return null;
        const words = g.text.split(" "), half = Math.ceil(words.length / 2), lines = g.text.length > 11 && words.length > 1 ? [words.slice(0, half).join(" "), words.slice(half).join(" ")] : [g.text];
        return (
          <div key={i} style={{ position: "absolute", left: x - 330, top: 330, width: 660, height: 960 }}>
            {[150, 484].map((q) => <div key={q} style={{ position: "absolute", left: q, top: 250, width: 26, height: 690, background: "#b08968", border: `5px solid ${LINE}`, boxSizing: "border-box" }} />)}
            <div style={{ position: "absolute", left: 0, top: 0, width: 660, height: 280, borderRadius: 34, background: i % 2 ? k.gold : "#fff", border: `9px solid ${LINE}`, boxSizing: "border-box", boxShadow: `inset 0 0 0 12px ${i % 2 ? "#fff" : k.accent}, 0 14px 24px rgba(30,40,70,.25)`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
              {lines.map((l) => <div key={l} style={{ ...k.font, fontSize: Math.min(...lines.map((q) => fit(q, 560, lines.length > 1 ? 96 : 130))), lineHeight: 1.08, color: LINE, whiteSpace: "nowrap" }}>{l}</div>)}
            </div>
          </div>
        );
      })}
      <div style={{ position: "absolute", left: 60 - enter * 1100, top: 1140 + bump, width: 960, height: 460, transformOrigin: "78% 92%", transform: `rotate(${nose}deg)` }}>
        <svg width="960" height="460" style={{ position: "absolute", overflow: "visible" }}>
          <path d="M300 150 L284 40 Q282 22 300 22 L352 22 Q374 22 380 44 L404 160Z" fill="#f7e3cf" stroke={LINE} strokeWidth="7" />
        </svg>
        <div style={{ position: "absolute", left: 0, top: -900, width: 960, height: 1090, overflow: "hidden" }}>
          <Doll k={k} face={f.face} outfit={s.outfit} pose={f.pose ?? "stand"} x={478} foot={1660} size={0.92} shadow={false} {...alive(s, t, f)} lean={braked ? 5 * Math.sin(Math.min(1, u / 0.6) * Math.PI) : 0} />
        </div>
        <svg width="960" height="460" style={{ position: "absolute", overflow: "visible" }}>
          <path d="M668 176 L618 34 Q614 20 630 20 L640 20 Q650 20 656 34 L726 178Z" fill="#dff5ff" stroke={LINE} strokeWidth="7" opacity=".95" />
          <path d="M24 236 Q26 176 92 170 L318 160 Q340 196 380 196 L604 196 Q640 194 654 168 L816 182 Q922 196 938 262 L946 322 Q948 356 910 356 L52 356 Q18 356 18 322Z" fill={k.accent} stroke={LINE} strokeWidth="8" />
          <path d="M26 288 L942 288 L946 322 Q948 356 910 356 L52 356 Q18 356 18 322Z" fill="#fff" opacity=".28" />
          <path d="M372 200 Q366 300 392 352 M606 198 Q622 280 604 352" fill="none" stroke={LINE} strokeWidth="6" /><rect x="410" y="232" width="62" height="16" rx="8" fill="#fff" stroke={LINE} strokeWidth="5" />
          <ellipse cx="910" cy="246" rx="24" ry="30" fill="#fff6c9" stroke={LINE} strokeWidth="7" /><rect x="20" y="226" width="24" height="46" rx="10" fill={braked ? "#ff3b3b" : "#b3263a"} stroke={LINE} strokeWidth="6" />
          {braked && <circle cx="26" cy="250" r="52" fill="#ff4b4b" opacity=".35" />}
          <rect x="6" y="332" width="120" height="26" rx="13" fill="#dfe3ec" stroke={LINE} strokeWidth="6" /><rect x="836" y="332" width="122" height="26" rx="13" fill="#dfe3ec" stroke={LINE} strokeWidth="6" />
          <Wheel x={218} turn={(d / 92) * 57.3} /><Wheel x={742} turn={(d / 92) * 57.3} />
          {moving > 0.3 && [0, 1, 2].map((i) => <rect key={i} x={-150 - ((t * 900 + i * 90) % 160)} y={210 + i * 62} width={110 - i * 18} height="12" rx="6" fill="#fff" opacity=".8" />)}
          {braked && u < 0.9 && [0, 1, 2, 3].map((i) => <circle key={i} cx={130 - i * 46 - u * 70} cy={430 - i * 13 - u * 50} r={26 + i * 7 + u * 26} fill="#fff" opacity={0.8 * (1 - u / 0.9)} />)}
        </svg>
      </div>
      {braked && s.stop && (
        <div style={{ position: "absolute", left: 340, top: 318, width: 400, height: 330, display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${pop(t, B! + 0.08, 9, 190)}) rotate(-6deg)` }}>
          <svg width="400" height="330" viewBox="-200 -165 400 330" style={{ position: "absolute", overflow: "visible" }}>
            <polygon points={Array.from({ length: 28 }, (_, i) => { const r = i % 2 ? 0.76 : 1, a = (i / 28) * 2 * Math.PI; return `${200 * r * Math.cos(a)},${160 * r * Math.sin(a)}`; }).join(" ")} fill={k.gold} stroke={LINE} strokeWidth="8" strokeLinejoin="round" />
          </svg>
          <div style={{ ...k.font, position: "relative", fontSize: fit(s.stop, 300, 96), color: LINE, whiteSpace: "nowrap" }}>{s.stop}</div>
        </div>
      )}
      <Captions words={s.words} t={t} k={k} top={236} size={78} />
    </AbsoluteFill>
  );
};

const Lift: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), C = s.close as number, X = 170, Y = 560, WIDE = 740, TALL = 1080, shut = C + 0.85;
  // the doors: nearly shut, they jerk open a little, and then close for good
  const g = t < C ? 0 : t < C + 0.5 ? 0.78 * ramp(t, C, C + 0.5) : t < C + 0.62 ? 0.78 - 0.1 * ramp(t, C + 0.5, C + 0.62) : 0.68 + 0.32 * ramp(t, C + 0.62, shut, Easing.in(Easing.quad));
  const closed = t >= shut, rattle = closed ? Math.sin(t * 62) * 6 * Math.max(0, Math.sin((t - shut) * 7)) : 0, hit = closed && t < shut + 0.18 ? Math.sin((t - shut) * 90) * 7 * (1 - (t - shut) / 0.18) : 0;
  const door = (side: number) => (
    <div style={{ position: "absolute", top: 0, left: side < 0 ? -WIDE / 2 + (WIDE / 2) * g : WIDE - (WIDE / 2) * g, width: WIDE / 2, height: TALL, boxSizing: "border-box", background: "linear-gradient(90deg,#c3cad9,#eef1f7 28%,#cfd6e3 62%,#b4bccd)", border: `7px solid ${LINE}`, transform: `translateX(${rattle * side}px)` }}>
      <div style={{ position: "absolute", left: 34, right: 34, top: 60, bottom: 60, border: "5px solid rgba(34,48,74,.25)", borderRadius: 14 }} />
    </div>
  );
  return (
    <AbsoluteFill style={{ background: "repeating-linear-gradient(90deg,#f8d3dc 0 60px,#fbe3e8 60px 120px)", transform: `translate(${hit}px,${hit * 0.6}px)` }}>
      <div style={{ position: "absolute", left: 0, top: Y + TALL, width: 1080, height: 400, background: "#d9b99b", borderTop: `9px solid ${LINE}` }} />
      <div style={{ position: "absolute", left: X - 44, top: Y - 44, width: WIDE + 88, height: TALL + 44, background: k.gold, border: `8px solid ${LINE}`, borderBottom: 0, boxSizing: "border-box", borderRadius: "22px 22px 0 0" }} />
      <div style={{ position: "absolute", left: X, top: Y, width: WIDE, height: TALL, overflow: "hidden", background: "linear-gradient(#fff4d6,#e9cfa6)", boxShadow: "inset 0 0 90px rgba(90,50,20,.45)" }}>
        <svg width={WIDE} height={TALL} style={{ position: "absolute" }}>
          <path d={`M0 0 L95 70 L95 ${TALL - 150} L0 ${TALL}Z`} fill="#c99f72" /><path d={`M${WIDE} 0 L${WIDE - 95} 70 L${WIDE - 95} ${TALL - 150} L${WIDE} ${TALL}Z`} fill="#c99f72" />
          <path d={`M0 ${TALL} L95 ${TALL - 150} L${WIDE - 95} ${TALL - 150} L${WIDE} ${TALL}Z`} fill="#9b6d4c" /><rect x="95" y="610" width={WIDE - 190} height="20" rx="10" fill="#fff" opacity=".8" />
          <path d={`M95 70 L95 ${TALL - 150} L${WIDE - 95} ${TALL - 150} L${WIDE - 95} 70`} fill="none" stroke="#8a5f3f" strokeWidth="5" />
        </svg>
        <Doll k={k} face={f.face} outfit={s.outfit} pose={f.pose ?? "stand"} x={WIDE / 2} foot={TALL - 40} size={0.72} {...alive(s, t, f)} />
        {door(-1)}{door(1)}
      </div>
      {s.sign && (
        <div style={{ position: "absolute", left: 210, top: 345, width: 660, height: 146, borderRadius: 26, background: "#1c2233", border: `8px solid ${LINE}`, boxSizing: "border-box", display: "flex", alignItems: "center", justifyContent: "center", gap: 26 }}>
          <svg width="54" height="62" style={{ transform: `translateY(${closed ? ((t * 60) % 22) - 11 : 0}px)` }}><path d="M27 60 L2 26 L18 26 L18 2 L36 2 L36 26 L52 26Z" fill={closed ? "#ff6a5b" : "#5d6780"} /></svg>
          <div style={{ ...k.font, fontSize: fit(s.sign, 500, 76), color: k.gold, whiteSpace: "nowrap" }}>{s.sign}</div>
        </div>
      )}
      {s.shout && t >= shut + 0.15 && (
        <div style={{ position: "absolute", left: 0, top: 930, width: 1080, display: "flex", justifyContent: "center", transform: `scale(${pop(t, shut + 0.15, 9, 190)}) rotate(${-5 + Math.sin(t * 20) * 1.6}deg)` }}>
          <div style={{ position: "relative", background: "#fff", border: `9px solid ${LINE}`, borderRadius: 60, padding: "26px 60px 32px" }}>
            <div style={{ ...k.font, fontSize: fit(s.shout, 620, 150), lineHeight: 1, color: k.accent, whiteSpace: "nowrap" }}>{s.shout}</div>
            <svg width="90" height="80" style={{ position: "absolute", left: "45%", bottom: -72 }}><path d="M4 0 L40 68 L76 0" fill="#fff" stroke={LINE} strokeWidth="9" strokeLinejoin="round" /></svg>
          </div>
        </div>
      )}
      <Captions words={s.words} t={t} k={k} top={s.sign ? 236 : 330} size={92} />
    </AbsoluteFill>
  );
};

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
// what goes in and out of the folders
const THINGS: Record<string, (k: Look, n: number) => React.ReactElement> = {
  clip: (k, n) => <svg width="150" height="250" viewBox="0 0 150 250" style={{ overflow: "visible" }}><rect x="4" y="4" width="142" height="242" rx="26" fill={LINE} /><rect x="16" y="18" width="118" height="214" rx="14" fill={["#ffd9a8", "#cfe3ff", "#ffd0e0"][n % 3]} /><circle cx="75" cy="112" r="30" fill="#c98f6b" /><path d="M24 232 Q28 156 75 156 Q122 156 126 232Z" fill="#6f7bd6" /><circle cx="38" cy="42" r="10" fill="#ff3b4e" /><rect x="54" y="35" width="52" height="14" rx="7" fill="#fff" /></svg>,
  photo: (k, n) => <svg width="200" height="224" viewBox="0 0 200 224" style={{ overflow: "visible" }}><rect x="5" y="5" width="190" height="214" rx="10" fill="#fff" stroke={LINE} strokeWidth="8" /><rect x="24" y="24" width="152" height="136" fill={n % 2 ? "#cfe3ff" : "#ffe0b5"} stroke={LINE} strokeWidth="6" /><circle cx="140" cy="58" r="16" fill="#fff6d2" /><path d="M27 157 L76 92 L112 134 L134 110 L173 157Z" fill="#5fbf96" /></svg>,
  logo: (k) => <svg width="190" height="190" viewBox="-95 -95 190 190" style={{ overflow: "visible" }}><circle r="88" fill={k.accent} stroke={LINE} strokeWidth="8" /><path d="M0 -56 L16 -18 L56 -14 L26 13 L35 53 L0 32 L-35 53 L-26 13 L-56 -14 L-16 -18Z" fill="#fff" /></svg>,
  reel: (k) => <svg width="220" height="380" viewBox="0 0 220 380" style={{ overflow: "visible" }}><defs><linearGradient id="reel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={k.gold} /><stop offset="1" stopColor={k.accent} /></linearGradient></defs><rect x="5" y="5" width="210" height="370" rx="36" fill={LINE} /><rect x="20" y="22" width="180" height="336" rx="22" fill="url(#reel)" /><circle cx="110" cy="170" r="48" fill="#fff" /><path d="M96 144 L140 170 L96 196Z" fill={LINE} stroke={LINE} strokeWidth="6" strokeLinejoin="round" /><rect x="46" y="284" width="128" height="20" rx="10" fill="#fff" /><rect x="66" y="314" width="88" height="20" rx="10" fill="#fff" opacity=".75" /><circle cx="196" cy="30" r="36" fill="#2fae7b" stroke="#fff" strokeWidth="8" /><path d="M180 31 L192 43 L213 18" fill="none" stroke="#fff" strokeWidth="10" strokeLinecap="round" strokeLinejoin="round" /></svg>,
};
const Item: React.FC<{ what: string; k: Look; n: number }> = ({ what, k, n }) => {
  if (PRODUCTS[what]) return <Product what={what} k={k} n={n} />;
  if (THINGS[what]) return THINGS[what](k, n);
  if (/\.[a-z0-9]{2,4}$/i.test(what)) return (            // a file name: a video file with its name under it
    <div style={{ background: "#fff", border: `8px solid ${LINE}`, borderRadius: 26, padding: 12, display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
      <div style={{ width: 290, height: 118, borderRadius: 14, background: [k.accent, "#7ca7f0", k.gold, "#8fdcc0"][n % 4], display: "flex", alignItems: "center", justifyContent: "center" }}>
        <svg width="70" height="70" viewBox="-35 -35 70 70"><circle r="33" fill="#fff" /><path d="M-10 -16 L18 0 L-10 16Z" fill={LINE} stroke={LINE} strokeWidth="5" strokeLinejoin="round" /></svg>
      </div>
      <div style={{ ...k.font, fontSize: fit(what.replace(/_/g, "n"), 290, 44), lineHeight: 1.1, color: LINE, whiteSpace: "nowrap" }}>{what}</div>
    </div>
  );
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
// the manual Claude reads: a thick book with its name on the cover
const Manual: React.FC<{ k: Look; text: string }> = ({ k, text }) => (
  <div style={{ position: "relative", width: 470, height: 560, filter: `drop-shadow(0 0 46px #fff) ${EDGE}` }}>
    <svg width="470" height="560" viewBox="0 0 470 560" style={{ position: "absolute" }}><g stroke={LINE} strokeWidth="9" strokeLinejoin="round">
      <path d="M40 40 Q14 44 14 74 L14 512 Q14 548 50 548 L446 548 L446 500 L60 500" fill="#0f8f86" /><path d="M50 504 L436 504 L436 540 L50 540 Q30 522 50 504Z" fill="#fff" />
      <path d="M50 10 L456 10 L456 498 L50 498 Q14 500 14 526 L14 50 Q14 10 50 10Z" fill="#19b8a8" /></g>
      <path d="M62 14 L62 494" stroke={LINE} strokeWidth="6" opacity=".35" /><rect x="96" y="130" width="326" height="160" rx="24" fill="#fff" stroke={LINE} strokeWidth="8" />
      <path d="M259 336 L276 382 L322 398 L276 414 L259 460 L242 414 L196 398 L242 382Z" fill={k.gold} stroke={LINE} strokeWidth="8" strokeLinejoin="round" />
    </svg>
    <div style={{ ...k.font, position: "absolute", left: 96, top: 130, width: 326, height: 160, display: "flex", alignItems: "center", justifyContent: "center", fontSize: fit(text, 276, 104), lineHeight: 1, color: k.ink, whiteSpace: "nowrap" }}>{text}</div>
  </div>
);
const Pile: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), size = 0.86, foot = 1700, cols = 5, rows = 9, all = rows * cols, sweep = (s.sweep ?? null) as number | null, last = sweep === null ? s.to - 0.85 : sweep - 0.25;
  const items = s.items as string[], noise = (n: number) => ((Math.sin(n * 127.1) * 43758.5) % 1 + 1) % 1;
  // it is heaped: lower at the sides than under the eyes
  const place = (i: number) => {
    const row = Math.floor(i / cols), x = 540 + ((i % cols) - 2 + (row % 2 ? 0.28 : -0.22)) * 236 + (noise(i) - 0.5) * 50;
    return { x, y: 1850 - row * 123 + Math.abs(x - 540) * 0.1 + (noise(i + 50) - 0.5) * 34, turn: (noise(i + 9) - 0.5) * 46 };
  };
  const v = sweep === null ? -1 : t - sweep;                // since the manual lands and throws everything out
  const jolt = v >= 0 ? (v < 0.4 ? Math.sin(v * 80) * 16 * (1 - v / 0.4) : 0) : t > s.start + 0.4 && t < last + 0.4 ? Math.sin(t * 47) * 3 : 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#ffd9a8", backgroundImage: "repeating-linear-gradient(135deg,rgba(255,255,255,.35) 0 46px,transparent 46px 92px)", transform: `translateY(${jolt}px)` }}>
      <div style={{ position: "absolute", left: 0, top: 1560, width: 1080, height: 380, background: "#e2935f", borderTop: `9px solid ${LINE}`, boxSizing: "border-box" }} />
      {v >= 0 && <AbsoluteFill style={{ opacity: Math.min(1, v * 4), background: `repeating-conic-gradient(from ${t * 9}deg at 540px 1000px, #7a5be0 0 10deg, #9379ee 10deg 20deg)` }} />}
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={foot} size={size} {...alive(s, t, f)} />
      {/\.[a-z0-9]{2,4}$/i.test(items[0]) && v < 0.6 && (() => {            // files: the first one is there from the first frame, big, under the face
        const hit = Math.max(0, 1 - (t - s.from) / 0.3), far = Math.max(0, v) * 2600;
        return <div style={{ position: "absolute", left: 540 - far * 0.5, top: 1290 - far, transform: `translate(-50%,-50%) rotate(${-6 + hit * hit * 9 - Math.max(0, v) * 400}deg) scale(${2.25 + 0.3 * hit * hit})`, filter: "drop-shadow(0 8px 8px rgba(60,20,50,.3))" }}><Item what={items[0]} k={k} n={0} /></div>;
      })()}
      {Array.from({ length: all }, (_, i) => {
        const p = place(i), lands = s.start + 0.42 + (last - s.start - 0.42) * Math.pow(i / (all - 1), 0.8) , u = (t - lands + 0.42) / 0.42;
        if (u <= 0) return null;
        const after = t - lands, hop = after > 0 && after < 0.22 ? Math.sin((after / 0.22) * Math.PI) * 24 : 0;
        const y = u < 1 ? -200 + (p.y + 200) * u * u : p.y - hop;
        if (v > 0) {
          const away = Math.atan2(p.y - 1500, p.x - 540 + (i % 2 ? 60 : -60)), far = 1500 * Math.min(1, v / 0.55);
          if (v > 0.6) return null;
          return <div key={i} style={{ position: "absolute", left: p.x + Math.cos(away) * far, top: p.y + Math.sin(away) * far - 500 * v, transform: `translate(-50%,-50%) rotate(${p.turn + v * 500 * (i % 2 ? 1 : -1)}deg)` }}><Item what={items[i % items.length]} k={k} n={i} /></div>;
        }
        const round = u < 1 && Math.abs(p.x - 540) < 330 ? (p.x < 540 ? -1 : 1) * 540 * (1 - u * u * u) : 0;      // it falls past the face, not over it
        return <div key={i} style={{ position: "absolute", left: p.x + round, top: y, transform: `translate(-50%,-50%) rotate(${p.turn + (u < 1 ? (1 - u) * 120 * (i % 2 ? 1 : -1) : 0)}deg)` }}><Item what={items[i % items.length]} k={k} n={i} /></div>;
      })}
      {sweep !== null && v > -0.22 && (
        <div style={{ position: "absolute", left: 540, top: v < 0 ? 1330 - (-v / 0.22) * 1700 : 1330 + Math.sin(t * 3) * 8, transform: `translate(-50%,-50%) rotate(${-5 + Math.sin(t * 2.4) * 2}deg) scale(${v < 0 ? 1.15 : 1 + 0.14 * Math.max(0, 1 - v / 0.25)})` }}><Manual k={k} text={s.book} /></div>
      )}
      <Captions words={s.words} t={t} k={k} top={250} size={92} dark={v >= 0} />
    </AbsoluteFill>
  );
};

// A dressing table: at its word, a product jumps up beside the face and gets a verdict.
const MARKS: Record<string, [string, string]> = { yes: ["#2fae7b", "M-26 2 L-8 22 L28 -20"], no: ["#e5405e", "M-20 -20 L20 20 M20 -20 L-20 20"], ask: ["#f0a52e", "M-14 -12 Q-14 -30 2 -30 Q20 -30 20 -12 Q20 0 2 6 L2 12 M2 28 L2 29"] };
// Two to four folders on a desk. At its word one comes to the front and opens, and things go in (or, with `out`, come out); the ones done wait at the top.
const FOLDERS = ["#5b8def", "#ffb627", "#35b586", "#f0719b"];
const WALLS = ["#ffd3e2", "#d8ccff", "#b5ece4", "#fff0a3", "#c9e6ff"];         // while they land, then one for each folder: the picture changes with the point
const Folders: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), DESK = 1560, list = s.folders as { text: string; at: number; until: number; items: { what: string; at: number }[]; out: boolean }[];
  const n = list.length, first = list[0].at, smooth = (a: number) => ramp(t, a - 0.18, a + 0.2, Easing.out(Easing.cubic));
  return (
    <AbsoluteFill style={{ background: WALLS[0] }}>
      {list.map((d, i) => t > d.at - 0.1 && <AbsoluteFill key={i} style={{ background: WALLS[i + 1], clipPath: `circle(${ramp(t, d.at - 0.1, d.at + 0.4) * 1500}px at 540px 1300px)` }} />)}
      <AbsoluteFill style={{ backgroundImage: "radial-gradient(rgba(255,255,255,.6) 9px, transparent 10px)", backgroundSize: "90px 90px" }} />
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={1870} size={0.95} shadow={false} {...alive(s, t, f)} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}><g stroke={LINE} strokeWidth="9"><rect x="50" y={DESK + 30} width="980" height="400" fill="#ff9d6e" /><rect x="6" y={DESK - 6} width="1068" height="58" rx="20" fill="#fff" /></g></svg>
      {list.map((d, i) => {
        const land = s.from + 0.3 + i * 0.2, u = pop(t, land, 12, 150);
        if (t < land) return null;
        const up = smooth(first), here = smooth(d.at) * (1 - (i < n - 1 ? smooth(d.until) : 0));
        const row = 930 / n, x0 = 75 + row * (i + 0.5), s0 = Math.min(0.42, 1.24 / n), x1 = 540 + (i - (n - 1) / 2) * (n > 3 ? 215 : 262);
        const mix = (a: number, b: number, c: number) => (a + (b - a) * up) * (1 - here) + c * here;
        const x = mix(x0, x1, 540), y = mix(DESK, 556, DESK), size = mix(s0, 0.31, 1) * (0.4 + 0.6 * u), color = FOLDERS[i % 4];
        const open = here * pop(t, d.at + 0.12, 10, 140), done = i < n - 1 && t > d.until;
        const inside = d.items.map((q, m) => {
          if (here < 0.5 || t < q.at) return null;
          const side = m < (d.items.length - 1) / 2 ? -1 : 1, slot = (m - (d.items.length - 1) / 2) * Math.min(205, 440 / Math.max(1, d.items.length - 1)), w = Math.min(1, (t - q.at) / 0.42);
          if (d.out) {
            const j = pop(t, q.at, 11, 90), to = side * 345;
            return <div key={m} style={{ position: "absolute", left: 350 + to * j, top: 250 - 640 * j + Math.sin(t * 3) * 9, transform: `translate(-50%,-50%) rotate(${side * -6 * j}deg) scale(${0.4 + 0.6 * j})`, zIndex: 3 }}><Item what={q.what} k={k} n={m} /></div>;
          }
          const px = side * 440 * (1 - w) + slot * w, py = -560 * (1 - w) - 420 * w * (1 - w) + 60 * w;
          return <div key={m} style={{ position: "absolute", left: 350 + px, top: py, transform: `translate(-50%,-50%) rotate(${side * (60 * (1 - w) + 7)}deg)` }}><Item what={q.what} k={k} n={m} /></div>;
        });
        return (
          <div key={i} style={{ position: "absolute", left: x - 350, top: y - 480, width: 700, height: 480, transformOrigin: "50% 100%", transform: `translateY(${(1 - Math.min(1, u)) * -500}px) scale(${size})`, zIndex: here > 0.4 ? 5 : 2 }}>
            <svg width="700" height="480" style={{ position: "absolute", overflow: "visible" }}><path d="M6 60 Q6 6 50 6 L250 6 Q276 6 290 34 L304 62 L650 62 Q694 62 694 104 L694 474 L6 474Z" fill={color} stroke={LINE} strokeWidth="11" strokeLinejoin="round" style={{ filter: "brightness(.8)" }} /></svg>
            {inside}
            <div style={{ position: "absolute", left: 0, top: 100, width: 700, height: 380, transformOrigin: "50% 100%", transform: `scaleY(${1 - 0.12 * open})`, zIndex: 2 }}>
              <svg width="700" height="380" style={{ position: "absolute", overflow: "visible" }}><path d={`M${6 - 26 * open} 46 Q${6 - 26 * open} 6 46 6 L654 6 Q${694 + 26 * open} 6 ${694 + 26 * open} 46 L694 340 Q694 374 660 374 L40 374 Q6 374 6 340Z`} fill={color} stroke={LINE} strokeWidth="11" strokeLinejoin="round" /></svg>
              <div style={{ ...k.font, position: "absolute", left: 40, top: 0, width: 620, height: 380, display: "flex", alignItems: "center", justifyContent: "center", whiteSpace: "nowrap", fontSize: fit(d.text, 570, 118), color: "#fff", WebkitTextStroke: `20px ${LINE}`, paintOrder: "stroke fill" as any }}>{d.text}</div>
            </div>
            {done && <svg width="200" height="200" viewBox="-52 -52 104 104" style={{ position: "absolute", right: -50, top: -20, transform: `scale(${pop(t, d.until + 0.1, 9, 220)})`, zIndex: 4 }}><circle r="44" fill={MARKS.yes[0]} stroke="#fff" strokeWidth="8" /><path d={MARKS.yes[1]} fill="none" stroke="#fff" strokeWidth="13" strokeLinecap="round" strokeLinejoin="round" /></svg>}
          </div>
        );
      })}
      <Captions words={s.words} t={t} k={k} top={250} size={88} />
    </AbsoluteFill>
  );
};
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
const Game: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), V = 700, X = 350, GROUND = 1470, size = 0.56, W0 = s.win as number, done = t >= W0, slow = 0.3;
  const gone = (q: number) => q < W0 ? V * (q - s.from) : V * (W0 - s.from) + V * (Math.min(q - W0, slow) - Math.min(q - W0, slow) ** 2 / (2 * slow));
  const d = gone(t), list = s.obstacles as { text: string; at: number }[], LONG = 0.94;
  const jump = list.map((o) => (t - o.at) / LONG + 0.5).find((u) => u > 0 && u < 1), high = jump === undefined ? 0 : 4 * 290 * jump * (1 - jump);
  const got = list.filter((o) => t >= o.at).length, steps = stride(k, s.outfit), n = Math.floor((t - s.from) / 0.1), party = t - W0;
  const block = (x: number, y: number, w: number, h: number, color: string) => <g key={`${x}-${y}`}><rect x={x} y={y} width={w} height={h} fill={color} stroke={LINE} strokeWidth="7" /><rect x={x + 9} y={y + 9} width={w - 18} height="10" fill="#fff" opacity=".45" /></g>;
  return (
    <AbsoluteFill style={{ background: "#6fc3ff" }}>
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        {[0, 1, 2, 3].map((i) => { const x = (((i * 430 - d * 0.15) % 1720) + 1720) % 1720 - 320, y = 560 + (i % 2) * 210; return <g key={i} fill="#fff"><rect x={x} y={y} width="240" height="50" /><rect x={x + 40} y={y - 40} width="150" height="50" /><rect x={x + 80} y={y - 76} width="70" height="46" /></g>; })}
        {[0, 1, 2, 3, 4].map((i) => { const x = (((i * 400 - d * 0.35) % 2000) + 2000) % 2000 - 420; return <g key={i} fill={i % 2 ? "#57b86b" : "#4aa65e"}><rect x={x} y={GROUND - 120} width="380" height="130" /><rect x={x + 60} y={GROUND - 210} width="260" height="100" /><rect x={x + 125} y={GROUND - 280} width="130" height="80" /></g>; })}
        {Array.from({ length: 10 }, (_, i) => { const x = i * 135 - (d % 135); return <React.Fragment key={i}>{[0, 1, 2, 3].map((r) => block(x - (r % 2) * 67, GROUND + r * 113, 135, 113, r ? "#d9824a" : "#7ccf5f"))}</React.Fragment>; })}
        {list.map((o, i) => {
          const x = X + gone(o.at) - d, up = GROUND - 760 + Math.sin(t * 6) * 8, wide = 58 * Math.abs(Math.cos(t * 7));
          return x > -400 && x < 1500 && (
            <g key={i}>
              {block(x - 170, GROUND - 150, 340, 150, i % 2 ? "#ff8d6b" : k.accent)}
              {t < o.at && <g transform={`translate(${x} ${up - 110})`}><ellipse rx={Math.max(8, wide)} ry="58" fill={k.gold} stroke={LINE} strokeWidth="8" /><ellipse rx={Math.max(3, wide * 0.55)} ry="34" fill="none" stroke="#fff" strokeWidth="7" /></g>}
            </g>
          );
        })}
      </svg>
      {list.map((o, i) => {
        const x = X + gone(o.at) - d, words = o.text.split(" "), half = Math.ceil(words.length / 2), lines = o.text.length > 9 && words.length > 1 ? [words.slice(0, half).join(" "), words.slice(half).join(" ")] : [o.text];
        const px = Math.min(...lines.map((l) => fit(l, 290, lines.length > 1 ? 58 : 84))), rise = t - o.at;
        return (
          <React.Fragment key={i}>
            {x > -400 && x < 1500 && <div style={{ position: "absolute", left: x - 170, top: GROUND - 142, width: 340, height: 142, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>{lines.map((l) => <div key={l} style={{ ...k.font, fontSize: px, lineHeight: 1.05, color: "#fff", whiteSpace: "nowrap", WebkitTextStroke: `${px * 0.14}px ${LINE}`, paintOrder: "stroke fill" as any }}>{l}</div>)}</div>}
            {rise > 0 && rise < 0.7 && <div style={{ position: "absolute", left: X + 150, top: GROUND - 860 - rise * 170, opacity: 1 - ramp(t, o.at + 0.4, o.at + 0.7) }}><Big k={k} size={84} color={k.gold} edge={LINE}>+100</Big></div>}
          </React.Fragment>
        );
      })}
      {done ? <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose && f.pose !== "stand" ? f.pose : "wave"} x={X + 190 * ramp(t, W0, W0 + 0.4)} foot={GROUND - 55 * Math.abs(Math.sin(Math.max(0, party) * 6)) * Math.max(0, 1 - party / 1.6)} size={size} {...alive(s, t, f)} />
        : <Doll k={k} outfit={s.outfit} face={f.face} pose={jump === undefined ? steps[n % steps.length] : steps[0]} x={X} foot={GROUND - high - (jump === undefined ? (n % 2) * 10 : 0)} size={size} tilt={jump === undefined ? [2, 0, -2, 0][n % 4] : -4} lean={jump === undefined ? 3 : 9 - jump * 14} shadow={jump === undefined} />}
      <div style={{ position: "absolute", left: 70, top: 210, width: 940, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div style={{ display: "flex", gap: 8 }}>{[0, 1, 2].map((i) => <svg key={i} width="58" height="52" viewBox="-95 -80 190 170"><path d="M0 78 C-120 0 -88 -78 -40 -72 Q-10 -68 0 -38 Q10 -68 40 -72 C88 -78 120 0 0 78Z" fill="#ff4b5f" stroke={LINE} strokeWidth="16" /></svg>)}</div>
        <Big k={k} size={58} color="#fff" edge={LINE}>{String(got * 100).padStart(5, "0")}</Big>
      </div>
      {done && party > 0.1 && Array.from({ length: 40 }, (_, i) => { const v = Math.max(0, party - 0.1 - (i % 6) * 0.05); return v > 0 && <div key={i} style={{ position: "absolute", left: 540 + Math.cos(i * 2.4) * (200 + (i % 5) * 110) * Math.min(1, v * 2.2), top: 620 - 330 * Math.abs(Math.sin(i * 1.3)) * Math.min(1, v * 2.6) + 330 * v * v, width: 24, height: 24, background: [k.gold, "#fff", k.accent, "#7ff0a0"][i % 4], border: `4px solid ${LINE}` }} />; })}
      {done ? <Row top={405} move={`scale(${pop(t, W0 + 0.08, 9, 170)}) rotate(-3deg)`}>
        <div style={{ textAlign: "center" }}>{(s.title.length > 11 && s.title.includes(" ") ? s.title.split(/ (?=\S+$)/) : [s.title]).map((l: string) => <Big key={l} k={k} size={fit(l, 900, 132)} color={k.gold} edge={LINE}>{l}</Big>)}</div></Row> : null}
      <Captions words={s.words} t={t} k={k} top={300} size={80} />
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

// ---- the action scenes --------------------------------------------------------------------------------------------

const Burst: React.FC<{ x: number; y: number; u: number; k: Look; big?: number }> = ({ x, y, u, k, big = 1 }) => u > 0 && u < 1.1 ? (
  <svg width="1080" height="1920" style={{ position: "absolute", overflow: "visible" }}>
    {Array.from({ length: 26 }, (_, i) => { const a = i * 2.4, r = (170 + (i % 5) * 95) * big * (1 - Math.pow(1 - Math.min(1, u * 1.5), 3)); return <g key={i} transform={`translate(${x + Math.cos(a) * r} ${y + Math.sin(a) * r}) rotate(${a * 57 + u * 90}) scale(${Math.max(0, 1 - u)})`}>{i % 3 ? <circle r={13 + (i % 4) * 5} fill={[k.gold, "#fff", k.accent][i % 3]} /> : <path d="M0 -34 L8 -8 L34 0 L8 8 L0 34 L-8 8 L-34 0 L-8 -8Z" fill={k.gold} />}</g>; })}
  </svg>
) : null;
const clothesOf = (k: Look, outfit?: string): Clothes => (outfit && k.doll!.outfits?.[outfit]) || k.doll!;

const Helicopter: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), d = k.doll!, size = 0.66, grips = clothesOf(k, s.outfit).grips!, B = 800, [nx] = d.neck;
  const slip = s.slip as number | null, off = slip !== null && t >= slip && t < s.grab, since = slip !== null ? t - slip : -1;
  const scared = off ? 1 : 0, enter = 1 - ramp(t, s.from, s.from + 0.75, Easing.out(Easing.cubic)), leave = ramp(t, s.to - 0.4, s.to, Easing.in(Easing.cubic));
  const x = 540 - enter * 1250 + leave * 420 + Math.sin(t * 1.3) * 16, y = Math.sin(t * 2.1) * 12 - leave * 260, V = 520, go = V * (t - s.from);
  // the ropes swing from the helicopter, more while only one hand holds
  const rope = Math.sin(t * 2.7) * 4 + enter * 13 + scared * Math.sin(since * 7) * 5, half = (grips.hang[1][0] - grips.hang[0][0]) / 2 * size;
  const one = pop(t, slip ?? 1e9, 9, 120) * (off ? 1 : 0), regrab = slip !== null && t >= s.grab ? Math.sin(Math.min(1, (t - s.grab) / 0.35) * Math.PI) * 0.05 : 0;
  const [gx, gy] = off ? grips.slip[0] : grips.hang[0], slide = (n: number, wide: number) => -((go * n) % wide);
  const house = (i: number, wide: number, tall: number, color: string, lit: string) => {
    const h = tall * (0.55 + 0.45 * Math.abs(Math.sin(i * 2.3 + wide)));
    return <g key={i} transform={`translate(${i * wide} ${1920 - h})`}><rect width={wide - 12} height={h} fill={color} />{i % 3 === 0 && <rect x={wide * 0.4} y={-70} width="10" height="72" fill={color} />}
      {Array.from({ length: Math.floor(h / 78) * 3 }, (_, n) => (n * 7 + i * 5) % 4 ? <rect key={n} x={wide * 0.13 + (n % 3) * wide * 0.27} y={34 + Math.floor(n / 3) * 78} width={wide * 0.16} height="36" fill={lit} /> : null)}</g>;
  };
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#4b3b8f 0%,#b0559b 34%,#ff8d6b 62%,#ffd28a 82%)" }}>
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        <circle cx="800" cy="1230" r="190" fill="#fff0b8" opacity=".9" />
        {[0, 1, 2, 3].map((i) => { const cx = (((i * 520 - go * 0.35) % 2080) + 2080) % 2080 - 500, cy = 430 + (i % 3) * 270; return <g key={i} fill="#fff" opacity=".32"><ellipse cx={cx} cy={cy} rx="190" ry="34" /><ellipse cx={cx + 60} cy={cy - 32} rx="100" ry="40" /></g>; })}
        <g transform={`translate(${slide(0.35, 1080)} 0)`}>{Array.from({ length: 13 }, (_, i) => house(i % 6, 180, 640, "#8a4a92", "#c97aa8")).map((h, i) => <g key={i} transform={`translate(${Math.floor(i / 6) * 1080} 0)`}>{h}</g>)}</g>
        <g transform={`translate(${slide(1, 1120)} 0)`}>{Array.from({ length: 12 }, (_, i) => <g key={i} transform={`translate(${Math.floor(i / 4) * 1120} 0)`}>{house(i % 4, 280, 430, "#3b2a63", "#ffcf7a")}</g>)}</g>
        {[0, 1, 2, 3, 4, 5, 6].map((i) => { const lx = 1300 - ((go * 2.6 + i * 470) % 1900); return <rect key={i} x={lx} y={640 + ((i * 397) % 900)} width="230" height="7" rx="4" fill="#fff" opacity=".45" />; })}
      </svg>
      <div style={{ position: "absolute", left: x - 540, top: y, width: 1080, height: 1920, transform: `rotate(${3 + enter * 7 + Math.sin(t * 1.9) * 1.4}deg)`, transformOrigin: "540px 560px" }}>
        <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1920, transform: `rotate(${rope}deg)`, transformOrigin: "540px 600px" }}>
          <svg width="1080" height="1920" style={{ position: "absolute", overflow: "visible" }}>
            {[-1, 1].map((q) => <line key={q} x1={540 + q * 112} y1="600" x2={540 + q * (half + 46)} y2={B} stroke={LINE} strokeWidth="9" />)}
            <rect x={540 - half - 66} y={B - 12} width={half * 2 + 132} height="24" rx="12" fill="#c9ccd8" stroke={LINE} strokeWidth="6" />
          </svg>
          {/* it hangs from the bar by the hands: everything turns round the hand that holds */}
          <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1920, transformOrigin: off ? `${540 - half}px ${B}px` : `540px ${B}px`, transform: `rotate(${off ? one * 15 + Math.sin(since * 8) * 6 : Math.sin(t * 2.7 - 0.7) * 4}deg) scaleY(${1 + regrab})` }}>
            <Doll k={k} outfit={s.outfit} face={f.face} pose={off ? "slip" : "hang"} x={540 - half + (nx - gx) * size} foot={B + (d.foot - gy) * size} size={size} shadow={false} low={off ? 20 : 26} tilt={off ? 17 + Math.sin(since * 13) * 3 : Math.sin(t * 2.7) * 9 + (speaking(s.words, t) ? Math.sin(t * 12) * 1.5 : 0)} />
          </div>
        </div>
        <svg width="1080" height="1920" style={{ position: "absolute", overflow: "visible" }}>
          <g transform="translate(540 480)" stroke={LINE} strokeWidth="8" strokeLinejoin="round">
            <path d="M-120 -42 L-440 -58 L-452 -128 L-398 -128 L-372 -84 L-120 -70Z" fill={k.accent} />
            <g transform="translate(-436 -70)"><circle r="58" fill="#fff" opacity=".35" stroke="none" />{[0, 90].map((a) => <rect key={a} x="-60" y="-8" width="120" height="16" rx="8" fill="#e9ebf3" strokeWidth="5" transform={`rotate(${a + t * 610})`} />)}<circle r="10" fill={LINE} /></g>
            <path d="M-160 -20 Q-160 -104 -40 -106 L70 -106 Q190 -94 214 14 Q214 74 120 78 L-60 78 Q-160 72 -160 -20Z" fill={k.accent} />
            <path d="M84 -88 Q176 -76 196 6 L84 6Z" fill="#bfe9ff" /><rect x="-64" y="-78" width="112" height="96" rx="16" fill="#bfe9ff" />
            <path d="M-140 40 L206 40" stroke="#fff" strokeWidth="14" /><path d="M-92 78 L-108 118 M96 78 L112 118" /><path d="M-190 118 L190 118 Q222 118 230 94" fill="none" strokeWidth="13" />
            <rect x="-14" y="-146" width="28" height="42" fill="#c9ccd8" />
            <ellipse cx="0" cy="-150" rx="400" ry="20" fill="#fff" opacity=".4" stroke="none" /><rect x={-400 * Math.abs(Math.cos(t * 9.7))} y="-157" width={800 * Math.abs(Math.cos(t * 9.7))} height="14" rx="7" fill="#e9ebf3" strokeWidth="5" />
          </g>
        </svg>
      </div>
      {off && s.shout && <div style={{ position: "absolute", left: 800, top: 1290, transform: `translate(-50%,-50%) scale(${pop(t, slip! + 0.1)}) rotate(${8 + Math.sin(t * 40) * 1.5}deg)` }}><Big k={k} size={fit(s.shout, 440, 130)} color={k.gold} edge={LINE}>{s.shout}</Big></div>}
      <Captions words={s.words} t={t} k={k} top={236} size={84} dark />
    </AbsoluteFill>
  );
};

const Lasers: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), size = 0.7, S = s.stop as number, d = k.doll!, feet = clothesOf(k, s.outfit).feet?.[f.pose ?? "star"] ?? d.foot;
  const down = ramp(t, s.from + 0.1, S, Easing.inOut(Easing.quad)), u = t - S, bounce = u > 0 ? Math.sin(u * 13) * 46 * Math.exp(-u * 3.4) : 0;
  const low = 1545, sole = -80 + (low + 80) * down + bounce, foot = sole + (d.foot - feet) * size, middle = sole - 420, neck = foot - (d.foot - d.neck[1]) * size;
  // each beam leans out of the way as the doll comes past
  const beams = [[520, 1], [760, -1], [980, 1], [1200, -1], [1400, 1]].map(([y, side], i) => ({ y, side, i, near: Math.exp(-(((middle - y) / 300) ** 2)) }));
  const beam = (b: { y: number; side: number; i: number; near: number }) => {
    const a = b.side * (11 + b.i * 2 + 13 * b.near) + Math.sin(t * 1.1 + b.i) * 2, dy = Math.tan((a * Math.PI) / 180) * 600;
    return <g key={b.i}><line x1="-60" y1={b.y - dy} x2="1140" y2={b.y + dy} stroke="#ff2d55" strokeWidth="26" opacity=".22" /><line x1="-60" y1={b.y - dy} x2="1140" y2={b.y + dy} stroke="#ff2d55" strokeWidth="9" /><line x1="-60" y1={b.y - dy} x2="1140" y2={b.y + dy} stroke="#ffd7df" strokeWidth="3" /></g>;
  };
  return (
    <AbsoluteFill style={{ background: "linear-gradient(90deg,#101a33,#24365e 50%,#101a33)" }}>
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        {[0, 1, 2, 3].map((r) => [0, 1, 2].map((c) => <rect key={`${r}-${c}`} x={c * 360 + 14} y={r * 400 + 14} width="332" height="372" rx="16" fill="#2c4170" opacity=".55" stroke="#0b1226" strokeWidth="6" />))}
        <path d="M400 0 L680 0 L1000 1600 L80 1600Z" fill="#9fc3ff" opacity=".13" />
        <path d="M0 1610 L1080 1610 L1080 1920 L0 1920Z" fill="#31487c" stroke="#0b1226" strokeWidth="9" />{[-3, -2, -1, 0, 1, 2, 3].map((q) => <line key={q} x1={540 + q * 160} y1="1610" x2={540 + q * 330} y2="1920" stroke="#0b1226" strokeWidth="6" opacity=".6" />)}
        <ellipse cx="540" cy="1690" rx={150 + 130 * down} ry="34" fill="#0b1226" opacity={0.15 + 0.4 * down} />
        {beams.filter((b) => !(b.i === 3 && b.y > sole + 40)).map(beam)}
        <line x1="540" y1="-20" x2="540" y2={neck} stroke="#d7dcec" strokeWidth="9" />
      </svg>
      {/* behind the doll: it comes down past the words */}
      <Captions words={s.words} t={t} k={k} top={236} size={84} dark />
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "star"} x={540} foot={foot} size={size} shadow={false} low={0} tilt={Math.sin(t * 3) * 3 + (u > 0 ? Math.sin(u * 16) * 7 * Math.exp(-u * 3) : 0)} lean={(1 - down) * Math.sin(t * 3.1) * 7 + (u > 0 ? Math.sin(t * 2) * 1.5 : 0)} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        {beams.filter((b) => b.i === 3 && b.y > sole + 40).map(beam)}
        {[0, 1, 2, 3, 4].map((i) => [30, 1050].map((x) => <circle key={`${i}${x}`} cx={x} cy={420 + i * 235} r="20" fill="#1a2547" stroke="#ff2d55" strokeWidth="8" />))}
        {u > 0.45 && u < 1.05 && <path transform={`translate(640 ${neck - 30 + (1660 - neck) * ((u - 0.45) / 0.6) ** 2})`} d="M0 -30 C24 4 18 26 0 26 C-18 26 -24 4 0 -30Z" fill="#8fd4ff" stroke="#fff" strokeWidth="4" />}
      </svg>
      {s.title && t >= S + 0.35 && <Row top={352} move={`scale(${pop(t, S + 0.38)}) rotate(-3deg)`}><Big k={k} size={fit(s.title, 880, 140)} color={k.gold} edge={NIGHT}>{s.title}</Big></Row>}
    </AbsoluteFill>
  );
};

const Mask: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), P = s.pull as number, u = t - P, size = 0.88, foot = 1690, d = k.doll!, [nx, ny] = d.neck, bare = u >= 0;
  const tug = ramp(t, P, P + 0.42, Easing.in(Easing.quad)), fly = ramp(t, P + 0.42, P + 1.15, Easing.out(Easing.quad)), glow = ramp(t, P + 0.45, P + 0.75);
  const at: React.CSSProperties = { position: "absolute", left: 540 - nx, top: foot - d.foot, width: d.size[0], height: d.size[1], transformOrigin: `${nx}px ${d.foot}px`, transform: `scale(${size})` };
  const full: React.CSSProperties = { position: "absolute", left: 0, top: 0, width: d.size[0], height: d.size[1], maxWidth: "none" };
  const pose = f.pose ?? "stand", own = alive(s, t, f), rest = restTilt(d, pose, s.outfit), old = headOf(d, f.face, s.outfit);
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 540px 760px,#5a6b96,#1d2440 74%)` }}>
      <AbsoluteFill style={{ opacity: glow }}><Rays t={t} a={tint(k.accent, 80)} b={tint(k.accent, 55)} /></AbsoluteFill>
      <div style={{ position: "absolute", left: 0, top: 1500, width: 1080, height: 420, background: "#262d4d", borderTop: `9px solid ${LINE}`, boxSizing: "border-box" }} />
      <Doll k={k} outfit={s.outfit} face={bare ? s.under : f.face} pose={pose} x={540} foot={foot} size={size} {...(bare ? { tilt: tug * Math.sin(t * 34) * 2.4 * (1 - glow) + glow * Math.sin(t * 5) * 3, squash: u > 0.42 && u < 0.72 ? -Math.sin(((u - 0.42) / 0.3) * Math.PI) * 0.05 : 0 } : own)} />
      {/* the old face is rubber: it stretches from the top, lets go and flies off, empty */}
      {bare && fly < 1 && <div style={at}>
        <div style={{ ...full, transformOrigin: `${nx}px ${ny - 60}px`, transform: `translate(${fly * 640}px, ${-tug * 40 - Math.sin(fly * Math.PI * 0.62) * 560 + fly * fly * 900}px) rotate(${tug * Math.sin(t * 34) * 2.4 + fly * 210}deg) scale(${1 - tug * 0.13 + Math.sin(fly * 20) * 0.1 * (1 - fly)}, ${1 + tug * 0.3 - Math.min(1, fly * 4) * 0.42})` }}>
          <div style={{ ...full, transform: `rotate(${rest}deg)`, transformOrigin: `${nx}px ${ny + 20}px` }}>
            <Img src={k.src(`${old}-edge.png`)} style={full} /><Img src={k.src(`${old}.png`)} style={full} />
          </div>
        </div>
      </div>}
      <Burst x={540} y={620} u={u - 0.5} k={k} />
      {s.title && t >= P + 0.7 && <Row top={352} move={`scale(${pop(t, P + 0.72)}) rotate(-3deg)`}><Big k={k} size={fit(s.title, 900, 140)} color={k.gold} edge={NIGHT}>{s.title}</Big></Row>}
      <Captions words={s.words} t={t} k={k} top={236} size={84} dark />
    </AbsoluteFill>
  );
};

const Countdown: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), C = s.cut as number, u = t - C, done = u >= 0, size = 0.94, part = Math.max(0, Math.min(1, (t - s.from) / Math.max(0.1, C - s.from)));
  const left = done ? 1 : Math.max(1, Math.ceil(s.seconds * (1 - part))), hurry = done ? 0 : part, calm = ramp(t, C + 0.1, C + 0.5);
  const beat = done ? 0 : Math.abs(Math.sin(t * 5)) * 0.035 * (0.4 + hurry), near = ramp(t, C - 0.75, C - 0.12, Easing.out(Easing.cubic)), away = ramp(t, C + 0.35, C + 0.75), snip = Math.max(0, 1 - Math.abs(t - C) / 0.13);
  const wire = (n: number, color: string) => {
    const x = n ? 720 : 360, bend = Math.sin(t * 3 + n) * 6, broken = n === 0 && done, drop = broken ? pop(t, C, 8, 140) * 55 : 0;
    const paths = broken ? [`M${x} 1395 C${x - 60} 1340 ${x - 80 - drop} 1290 ${x - 60 - drop} ${1235 + drop}`, `M${x + 90} 1395 C${x + 150} 1340 ${x + 150 + drop} 1290 ${x + 130 + drop} ${1235 + drop}`] : [`M${x - 45} 1395 C${x - 105} ${1185 + bend} ${x + 105} ${1185 - bend} ${x + 45} 1395`];
    return <g key={n} fill="none" strokeLinecap="round">{paths.map((p, i) => <React.Fragment key={i}><path d={p} stroke={LINE} strokeWidth="34" /><path d={p} stroke={color} strokeWidth="20" /></React.Fragment>)}</g>;
  };
  return (
    <AbsoluteFill style={{ background: "repeating-linear-gradient(90deg,#3a4468 0 118px,#424d75 118px 236px)", transform: `translate(${Math.sin(t * 41) * 4 * hurry}px,${Math.cos(t * 37) * 3 * hurry}px)` }}>
      <AbsoluteFill style={{ background: "radial-gradient(circle at 540px 900px,transparent 30%,rgba(255,45,85,.55))", opacity: (0.35 + 0.35 * Math.sin(t * 4)) * (0.3 + hurry) * (1 - calm) }} />
      <AbsoluteFill style={{ background: "radial-gradient(circle at 540px 800px,rgba(127,240,160,.75),transparent 70%)", opacity: calm * 0.8 }} />
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={1985 - calm * Math.abs(Math.sin(u * 7)) * 28} size={size} shadow={false} {...alive(s, t, f)} />
      <svg width="1080" height="1920" style={{ position: "absolute" }}>
        <rect x="-20" y="1610" width="1120" height="330" fill="#a5714f" stroke={LINE} strokeWidth="9" /><rect x="0" y="1622" width="1080" height="22" fill="#c98f68" />
        {wire(0, "#ff3b5c")}{wire(1, "#3f8cff")}
        <g transform={`translate(540 1505) scale(${1 + beat})`}><rect x="-360" y="-125" width="720" height="245" rx="42" fill="#ffd9a8" stroke={LINE} strokeWidth="10" /><rect x="-210" y="-92" width="420" height="178" rx="24" fill="#161b30" stroke={LINE} strokeWidth="8" />
          {[-285, 285].map((x) => <g key={x}><circle cx={x} cy="-5" r="40" fill={done ? "#5fe08c" : Math.sin(t * 5 + (x > 0 ? Math.PI : 0)) > 0 ? "#ff3b5c" : "#8a2a40"} stroke={LINE} strokeWidth="8" /></g>)}</g>
        {near > 0 && away < 1 && <g transform={`translate(${352 - (1 - near) * 600 - away * 700} ${1238}) rotate(-8)`} stroke={LINE} strokeWidth="8" strokeLinejoin="round">
          {[1, -1].map((q) => <g key={q} transform={`rotate(${q * (3 + 19 * (1 - snip))})`}><path d={`M-20 ${q * 4} L130 ${q * -10} L-10 ${q * -18}Z`} fill="#dfe4f0" /><path d={`M-10 0 L-150 ${q * 34}`} strokeWidth="26" /><path d={`M-10 0 L-150 ${q * 34}`} stroke={k.accent} strokeWidth="12" /><ellipse cx="-205" cy={q * 50} rx="62" ry="40" fill="none" strokeWidth="30" /><ellipse cx="-205" cy={q * 50} rx="62" ry="40" fill="none" stroke={k.accent} strokeWidth="15" /></g>)}<circle r="13" fill="#fff" />
        </g>}
      </svg>
      <div style={{ position: "absolute", left: 330, top: 1413, width: 420, height: 178, display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${1 + beat})`, fontFamily: "'Courier New', 'DejaVu Sans Mono', monospace", fontWeight: 700, fontSize: 130, letterSpacing: -4, color: done ? "#7ff0a0" : "#ff4b6b" }}>{`00:${String(left).padStart(2, "0")}`}</div>
      {(s.wires as string[]).map((w, i) => w && !(i === 0 && u > 0.1) && <div key={i} style={{ position: "absolute", left: i ? 790 : 290, top: 1160, transform: `translate(-50%,-50%) rotate(${i ? 5 : -5}deg) scale(${pop(t, s.from + 0.3 + i * 0.15)})` }}><div style={{ ...k.font, fontSize: fit(w, 330, 58), color: "#fff", background: i ? "#3f8cff" : "#ff3b5c", border: `7px solid ${LINE}`, borderRadius: 20, padding: "8px 24px", whiteSpace: "nowrap" }}>{w}</div></div>)}
      <Burst x={360} y={1230} u={u} k={k} big={0.7} />
      {s.win && u > 0.3 && <Row top={352} move={`scale(${pop(t, C + 0.32)}) rotate(-3deg)`}><Big k={k} size={fit(s.win, 880, 150)} color={k.gold} edge={NIGHT}>{s.win}</Big></Row>}
      <Captions words={s.words} t={t} k={k} top={236} size={84} dark />
    </AbsoluteFill>
  );
};

const Fuse: React.FC<SceneProps> = ({ s, t, k }) => {
  const A = s.at as number, faces = s.faces!, burn = ramp(t, s.from + 0.05, A, Easing.linear), u = t - A, bang = u >= 0;
  const road = (q: number) => [-60 + q * 1200, 1390 + Math.sin(q * 9.5) * 120 - Math.sin(q * 3.1) * 90];
  const [x, y] = road(burn), rest = Array.from({ length: 61 }, (_, i) => burn + (1.05 - burn) * (i / 60)).map((q, i) => `${i ? "L" : "M"}${road(q).join(" ")}`).join(" ");
  // the glimpses change three times a second at most: faster cuts would flash
  const each = Math.max(0.36, (A - s.from) / faces.length), n = Math.min(faces.length - 1, Math.floor((t - s.from) / each)), v = (t - s.from - n * each) / each, back = [k.accent, "#3f8cff", k.gold, "#7a4be0", "#ff8d6b"][n % 5];
  const words = s.title.split(" "), cut = Math.ceil(words.length / 2), lines = s.title.length > 8 && words.length > 1 ? [words.slice(0, cut).join(" "), words.slice(cut).join(" ")] : [s.title];
  return (
    <AbsoluteFill style={{ background: "#0d0a1c", overflow: "hidden" }}>
      {!bang && <div style={{ position: "absolute", left: 0, top: 400, width: 1080, height: 760, clipPath: "polygon(0 14%,100% 0,100% 86%,0 100%)", background: back }}>
        <div style={{ position: "absolute", inset: 0, background: "repeating-linear-gradient(110deg,rgba(255,255,255,.16) 0 60px,transparent 60px 150px)", backgroundPosition: `${t * 400}px 0` }} />
        <Img src={k.src(faces[n].face + ".png")} style={{ position: "absolute", width: 800, maxWidth: "none", left: (n % 2 ? 250 : 30) + (n % 2 ? -1 : 1) * v * 70, top: 10, transform: `scale(${1.06 + v * 0.08})` }} />
      </div>}
      {!bang && <svg width="1080" height="1920" style={{ position: "absolute" }}>
        <path d={rest} fill="none" stroke="#6b5844" strokeWidth="22" strokeLinecap="round" /><path d={rest} fill="none" stroke="#cbb08c" strokeWidth="12" strokeDasharray="16 12" />
        <circle cx={x} cy={y} r={92 + Math.sin(t * 33) * 10} fill={k.gold} opacity=".28" /><circle cx={x} cy={y} r="30" fill="#fff" />
        {Array.from({ length: 22 }, (_, i) => { const q = (t * 2.6 + i / 22) % 1, a = i * 2.4 + Math.floor(t * 2.6 + i / 22) * 1.7, r = q * (90 + (i % 4) * 45); return <circle key={i} cx={x + Math.cos(a) * r - q * 60} cy={y + Math.sin(a) * r + q * q * 90} r={9 * (1 - q)} fill={i % 3 ? k.gold : "#fff"} />; })}
      </svg>}
      {bang && <AbsoluteFill style={{ clipPath: `circle(${ramp(t, A, A + 0.35, Easing.out(Easing.cubic)) * 1750}px at 1000px 1330px)` }}>
        <Rays t={t} a={tint(k.accent, 100)} b={tint(k.accent, 80)} />
        <Presenter s={s} t={t} k={k} hair={910} still />
        <Row top={lines.length > 1 ? 330 : 420} move={`scale(${2.2 - 1.2 * ramp(u, 0.05, 0.25)}) rotate(-4deg) translateX(${u < 0.6 ? Math.sin(u * 70) * 12 * (1 - u / 0.6) : 0}px)`}><div style={{ textAlign: "center" }}>{lines.map((l) => <Big key={l} k={k} size={fit(l, 900, 190)} color={k.gold} edge={NIGHT}>{l}</Big>)}</div></Row>
        <Burst x={540} y={700} u={u * 0.9} k={k} big={1.7} />
      </AbsoluteFill>}
      <Captions words={bang ? s.words.filter((w) => w[1] > A + 0.9) : s.words} t={t} k={k} top={bang ? 760 : 240} size={86} dark />
    </AbsoluteFill>
  );
};

// ---- the scenes of everyday life ------------------------------------------------------------------------------------

const S9 = { stroke: LINE, strokeWidth: 8, strokeLinejoin: "round", strokeLinecap: "round" } as const;
const Draw: React.FC<{ children: React.ReactNode }> = ({ children }) => <svg width="1080" height="1920" style={{ position: "absolute", overflow: "visible" }}><g {...S9}>{children}</g></svg>;
const Label: React.FC<{ k: Look; text: string; at: number; t: number; top?: number; x?: number; size?: number; width?: number; loud?: boolean }> = ({ k, text, at, t, top = 340, x = 540, size = 92, width = 760, loud = true }) => text && t >= at ? (
  <div style={{ position: "absolute", top, left: x - 540, width: 1080, display: "flex", justifyContent: "center", transform: `scale(${pop(t, at)}) rotate(-2deg)` }}>
    <div style={{ ...k.font, background: loud ? k.accent : "#fff", color: loud ? "#fff" : LINE, border: `8px solid ${LINE}`, borderRadius: 26, padding: "12px 40px", fontSize: fit(text, width, size), lineHeight: 1.1, whiteSpace: "nowrap" }}>{text}</div>
  </div>
) : null;
// a jagged star with a word in it
const Bang: React.FC<{ k: Look; text: string; at: number; t: number; x: number; y: number; r?: number }> = ({ k, text, at, t, x, y, r = 210 }) => text && t >= at ? (
  <div style={{ position: "absolute", left: x - r, top: y - r * 0.8, width: 2 * r, height: 1.6 * r, transform: `scale(${pop(t, at, 9, 190)}) rotate(-7deg)`, display: "flex", alignItems: "center", justifyContent: "center" }}>
    <svg width={2 * r} height={1.6 * r} viewBox="-100 -80 200 160" style={{ position: "absolute" }}><path d={Array.from({ length: 28 }, (_, i) => { const a = (i / 28) * 2 * Math.PI, q = i % 2 ? 0.76 : 0.97; return `${i ? "L" : "M"}${100 * q * Math.cos(a)} ${80 * q * Math.sin(a)}`; }).join("") + "Z"} fill={k.gold} stroke={LINE} strokeWidth="4" strokeLinejoin="round" /></svg>
    <div style={{ ...k.font, position: "relative", fontSize: fit(text, r * 1.3, r * 0.5), color: k.ink, whiteSpace: "nowrap" }}>{text}</div>
  </div>
) : null;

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

// A video call where only the top half is dressed for it: at `open` the picture leaves the screen and shows the legs.
const Call: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), O = s.open as number, z = ramp(t, O - 0.05, O + 0.35), m = alive(s, t, f), secs = Math.floor(t - s.from), foot = 1700, size = 0.84, CUT = 1225;
  const Guest: React.FC<{ x: number; hair: string; skin: string; top: string; i: number }> = ({ x, hair, skin, top, i }) => (
    <g transform={`translate(${x} 1270)`}><clipPath id={`guest${i}`}><rect width="286" height="220" rx="24" /></clipPath><rect width="286" height="220" rx="24" fill={["#ffe0b5", "#cfe3ff", "#d6f0dd"][i]} />
      <g clipPath={`url(#guest${i})`}><g transform={`translate(0 ${3 * Math.sin(t * 2 + i * 2)})`}><circle cx="143" cy="96" r="66" fill={hair} /><path d="M48 236 Q52 164 143 164 Q234 164 238 236Z" fill={top} /><circle cx="143" cy="108" r="50" fill={skin} /><circle cx="126" cy="104" r="3" /><circle cx="160" cy="104" r="3" /><path d="M126 128 Q143 142 160 128" fill="none" strokeWidth="6" /></g></g><rect width="286" height="220" rx="24" fill="none" /></g>
  );
  return (
    <AbsoluteFill style={{ background: "repeating-linear-gradient(90deg,#ffe3ea 0 90px,#ffeef2 90px 180px)" }}>
      <Draw>
        <rect x="-10" y="1540" width="1100" height="400" fill="#e9c9a4" /><rect x="-10" y="1508" width="1100" height="36" fill="#fff" />
        <rect x="70" y="600" width="230" height="280" rx="12" fill="#fff" /><path d="M96 850 L158 760 L200 810 L228 780 L276 850Z" fill="#8fcdb6" /><circle cx="225" cy="680" r="24" fill="#ffd45c" />
        <path d="M880 1500 L862 1392 H1012 L994 1500Z" fill="#e58a5a" /><path d="M937 1392 Q840 1290 872 1200 Q930 1250 937 1392 Q950 1230 1010 1200 Q1040 1300 937 1392" fill="#5fbf86" />
      </Draw>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1920, clipPath: `inset(${CUT}px 0 0 0)` }}><Doll k={k} outfit={s.legs} face={f.face} pose="stand" x={540} foot={foot} size={size} /></div>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: CUT, overflow: "hidden" }}><Doll k={k} outfit={s.outfit} face={f.face} pose="hips" x={540} foot={foot} size={size} shadow={false} {...m} lean={0} /></div>
      <Draw>
        <path d="M150 1250 V1716 M930 1250 V1716" strokeWidth="40" /><path d="M150 1250 V1716 M930 1250 V1716" stroke="#c98f5c" strokeWidth="24" /><rect x="70" y="1150" width="940" height="150" rx="18" fill="#c98f5c" /><rect x="60" y="1138" width="960" height="40" rx="14" fill="#dba671" />
        <path d="M424 1138 L438 1056 Q440 1042 454 1042 H626 Q640 1042 642 1056 L656 1138Z" fill="#c7cede" /><circle cx="540" cy="1092" r="14" fill="#fff" />
        <path d="M800 1076 H872 V1138 H800Z M872 1090 q34 2 0 34" fill={k.accent} />
      </Draw>
      {t > O + 0.5 && <Draw><g transform={`translate(${18 * Math.sin(t * 9)} 0)`} fill={k.gold}><path d="M250 1500 h90 v-34 l66 58 l-66 58 v-34 h-90Z" /><path d="M830 1500 h-90 v-34 l-66 58 l66 58 v-34 h90Z" transform={`translate(${-36 * Math.sin(t * 9)} 0)`} /></g></Draw>}
      {z < 1 && <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1920, transformOrigin: "540px 1070px", transform: `scale(${1 - 0.78 * z})`, opacity: z < 0.75 ? 1 : 1 - (z - 0.75) * 4 }}>
        <AbsoluteFill style={{ background: "#1c2233" }} />
        <div style={{ position: "absolute", left: 40, top: 400, width: 1000, height: 830, borderRadius: 36, overflow: "hidden", background: "linear-gradient(#e9dfd2,#d9cbb9)", border: `8px solid ${speaking(s.words, t) ? "#4fd18b" : "#3a435c"}`, boxSizing: "border-box" }}>
          <div style={{ position: "absolute", left: -48, top: -408 }}>
            <Draw><g transform="translate(0 110)"><rect x="90" y="560" width="240" height="26" fill="#c98f5c" /><rect x="110" y="456" width="36" height="104" fill="#8fcdb6" /><rect x="150" y="440" width="40" height="120" fill="#ffd45c" /><rect x="196" y="470" width="30" height="90" fill="#7ca7f0" /></g><rect x="760" y="470" width="210" height="260" rx="10" fill="#fff" /><path d="M784 706 L840 620 L884 670 L910 640 L948 706Z" fill="#7ca7f0" /></Draw>
            <Doll k={k} outfit={s.outfit} face={f.face} pose="stand" x={540} foot={1900} size={0.9} shadow={false} {...m} />
          </div>
        </div>
        <Draw><Guest i={0} x={50} hair="#5a3a26" skin="#f1c6a3" top="#7ca7f0" /><Guest i={1} x={397} hair="#e3b04b" skin="#ffdcc0" top="#2fae7b" /><Guest i={2} x={744} hair="#2a2230" skin="#b97f58" top="#ffb627" />
          <circle cx="440" cy="1570" r="46" fill="#3a435c" /><path d="M440 1546 v22 M424 1566 q0 20 16 20 q16 0 16 -20 M440 1586 v10" fill="none" stroke="#fff" strokeWidth="9" /><circle cx="540" cy="1570" r="46" fill="#3a435c" /><rect x="516" y="1554" width="32" height="32" rx="6" fill="#fff" stroke="none" /><path d="M552 1566 l16 -10 v28 l-16 -10Z" fill="#fff" stroke="none" /><circle cx="640" cy="1570" r="46" fill="#e5405e" /><path d="M618 1578 Q640 1556 662 1578" fill="none" stroke="#fff" strokeWidth="14" />
          <circle cx="92" cy="452" r="13" fill="#ff3b4e" stroke="none" /></Draw>
        <div style={{ ...k.font, position: "absolute", left: 116, top: 426, fontSize: 36, color: "#1c2233", background: "#fff", borderRadius: 20, padding: "0 16px" }}>{`${String(Math.floor(secs / 60)).padStart(2, "0")}:${String(secs % 60).padStart(2, "0")}`}</div>
      </div>}
      <Captions words={s.words} t={t} k={k} top={250} size={86} dark={z < 0.5} />
      <Label k={k} text={s.title} at={O + 0.4} t={t} top={350} />
    </AbsoluteFill>
  );
};

// A fitting room: the curtain shuts and opens on another outfit at each word, with a mark out of ten or any short text.
const Fitting: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), looks = s.looks as { outfit: string; at: number; score: string }[], i = looks.reduce((n, l, j) => (t >= l.at - 0.1 ? j : n), 0), now = looks[i], last = i === looks.length - 1;
  const shut = Math.max(t < looks[0].at ? 1 - ramp(t, looks[0].at - 0.1, looks[0].at + 0.2) : 0, ...looks.map((l) => ramp(t, l.at - 0.34, l.at - 0.13) * (1 - ramp(t, l.at - 0.08, l.at + 0.2))));
  const W = 70 + 290 * shut;
  const drape = (x: number, flip: number) => <g transform={`translate(${x} 0) scale(${flip} 1)`}><path d={`M0 560 H${W} V1660 Q${W / 2} 1684 0 1660Z`} fill="#b3163a" />{[0.2, 0.45, 0.7, 0.92].map((q) => <path key={q} d={`M${W * q} 580 V1650`} stroke="#7c0d29" strokeWidth={4 + 6 * shut} opacity=".6" />)}</g>;
  return (
    <AbsoluteFill style={{ background: `repeating-linear-gradient(90deg,${tint(k.accent, 24)} 0 90px,${tint(k.accent, 16)} 90px 180px)` }}>
      <Draw><rect x="-10" y="1640" width="1100" height="300" fill="#d9b48c" /><rect x="180" y="500" width="720" height="1180" rx="20" fill="#fff" /><rect x="216" y="560" width="648" height="1110" fill="#fbeedd" /><path d="M216 1560 H864" /><ellipse cx="540" cy="1650" rx="290" ry="26" fill={tint(k.accent, 45)} />
        {[[80, 700], [80, 900], [1000, 700], [1000, 900]].map(([x, y], j) => <g key={j}><circle cx={x} cy={y} r="42" fill="#ffe9a8" opacity=".6" stroke="none" /><circle cx={x} cy={y} r="25" fill="#fff6d2" /></g>)}</Draw>
      <Doll key={i} k={k} outfit={now.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={1650} size={0.74} {...alive(s, t, f)} />
      <Draw>{drape(216, 1)}{drape(864, -1)}<rect x="160" y="480" width="760" height="86" rx="20" fill={k.gold} />{Array.from({ length: 11 }, (_, j) => <circle key={j} cx={210 + j * 66} cy="523" r="14" fill={(j + Math.floor(t * 4)) % 2 ? "#fff" : "#ff9f43"} strokeWidth="5" />)}</Draw>
      {last && <Burst x={540} y={1000} u={t - now.at} k={k} big={1.2} />}
      {now.score && t >= now.at + 0.2 && shut < 0.5 && <div style={{ position: "absolute", left: 726, top: 590, width: 230, height: 230, transform: `scale(${pop(t, now.at + 0.2, 9, 200)}) rotate(9deg)`, borderRadius: "50%", background: last ? k.gold : "#fff", border: `10px solid ${LINE}`, boxSizing: "border-box", display: "flex", alignItems: "center", justifyContent: "center" }}><div style={{ ...k.font, fontSize: fit(now.score, 160, 88), color: k.ink, whiteSpace: "nowrap" }}>{now.score}</div></div>}
      <Draw>{looks.map((l, j) => <circle key={j} cx={540 + (j - (looks.length - 1) / 2) * 56} cy="1740" r="15" fill={j <= i && t >= looks[0].at ? k.accent : "#fff"} strokeWidth="6" />)}</Draw>
      <Captions words={s.words} t={t} k={k} top={s.title ? 236 : 300} size={s.title ? 72 : 92} />
      {s.title && <Row top={330} move={`scale(${pop(t, s.from + 0.1)})`}><Big k={k} size={fit(s.title, 860, 110)} color={k.accent}>{s.title}</Big></Row>}
    </AbsoluteFill>
  );
};

// A shop: products drop into the trolley at their words and the total goes up, until `at`.
const Shop: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), items = s.items as { item: string; at: number; price: number }[], end = s.at as number | null, halt = end ?? s.to, going = t < halt, walk = stride(k, s.outfit), n = Math.floor((t - s.from) / 0.15), all = Object.keys(PRODUCTS);
  const run = (Math.min(t, halt) - s.from) * 260, total = items.reduce((sum, p) => sum + p.price * ramp(t, p.at + 0.3, p.at + 0.6), 0), done = end !== null && t >= end, big = Number.isInteger(items.reduce((a, p) => a + p.price, 0)) ? total.toFixed(0) : total.toFixed(2).replace(".", s.comma ? "," : ".");
  return (
    <AbsoluteFill style={{ background: "#fdf3f6" }}>
      <Draw>{[640, 900, 1160].map((y, r) => <g key={y}><rect x="-10" y={y - 200} width="1100" height="212" fill={["#e3f0ff", "#fff0d6", "#e4f6ea"][r]} stroke="none" /><rect x="-10" y={y} width="1100" height="34" fill="#fff" /></g>)}<rect x="-10" y="1194" width="1100" height="330" fill="#fff" /><rect x="-10" y="1524" width="1100" height="420" fill="#d5d8e2" /><path d="M-10 1640 H1090" strokeWidth="4" opacity=".25" /></Draw>
      {[640, 900, 1160].map((y, r) => Array.from({ length: 8 }, (_, i) => { const x = ((i * 172 + r * 60 - run) % 1376 + 1376) % 1376 - 180; return <div key={`${r}${i}`} style={{ position: "absolute", left: x, top: y - 140 }}><Product what={all[(i * 3 + r * 2) % all.length]} k={k} n={i} high={150} /></div>; }))}
      {going ? <Doll k={k} outfit={s.outfit} face={f.face} pose={walk[n % walk.length]} x={330} foot={1660 - (n % 2) * 10} size={0.8} tilt={[3, 0, -3, 0][n % 4]} /> : <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={330} foot={1660} size={0.8} {...alive(s, t, f)} />}
      <Draw><path d="M480 1190 H560 L640 1560 H930" fill="none" strokeWidth="26" /><path d="M480 1190 H560 L640 1560 H930" fill="none" stroke="#e5405e" strokeWidth="12" /></Draw>
      {items.map((p, i) => { const q = Math.min(1, Math.max(0, (t - p.at) / 0.38)), x = 672 + (i % 3) * 112, y = 1290 - Math.floor(i / 3) * 104 + (i % 2) * 14; return t >= p.at && <div key={i} style={{ position: "absolute", left: x - 90, top: y - 90 - (1 - q * q) * 900 - (q >= 1 ? 14 * Math.max(0, Math.sin((t - p.at - 0.38) * 14)) * Math.max(0, 1 - (t - p.at - 0.38) * 3) : 0), transform: `rotate(${(i % 2 ? 9 : -9) + (1 - q) * 80}deg)` }}><Product what={p.item} k={k} n={i} high={180} /></div>; })}
      <Draw>
        <path d="M566 1280 H1010 L960 1500 H614Z" fill="#dfe6ee" fillOpacity=".55" />{[0, 1, 2, 3, 4, 5].map((i) => <path key={i} d={`M${634 + i * 63} 1284 L${656 + i * 52} 1496`} strokeWidth="6" />)}<path d="M580 1350 H996 M598 1424 H978" strokeWidth="6" /><path d="M560 1280 H1016" strokeWidth="26" /><path d="M560 1280 H1016" stroke="#e5405e" strokeWidth="12" />
        {[690, 900].map((x) => <g key={x} transform={`translate(${x} 1620) rotate(${run})`}><circle r="38" fill="#3a435c" /><circle r="14" fill="#dfe6ee" /><path d="M0 -30 V-20" stroke="#dfe6ee" /></g>)}
      </Draw>
      <div style={{ position: "absolute", left: 590, top: 860, width: 420, transform: `scale(${1 + (done ? 0.05 * Math.sin(t * 16) : 0)})`, background: "#1c2233", border: `8px solid ${LINE}`, borderRadius: 26, boxSizing: "border-box", padding: "14px 24px 18px", textAlign: "center" }}><div style={{ ...k.font, fontSize: 40, color: "#9fb0d6", lineHeight: 1.1 }}>{s.label}</div><div style={{ ...k.font, fontSize: fit(`${big} ${s.currency}`, 350, 104), color: done ? "#ff6b7d" : "#7df0b0", lineHeight: 1.1, whiteSpace: "nowrap" }}>{s.before ? `${s.currency}${big}` : `${big} ${s.currency}`}</div></div>
      {end !== null && <Bang k={k} text={s.shout} at={end + 0.05} t={t} x={770} y={640} />}
      <Captions words={s.words} t={t} k={k} top={262} size={90} />
    </AbsoluteFill>
  );
};

// A parcel: at `open` it bursts open and what was in it flies out round the face, all together or each at its word.
const Unboxing: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), O = s.open as number, lid = ramp(t, O - 0.05, O + 0.22, Easing.out(Easing.back(1.6))), shake = t < O ? Math.sin(t * 34) * 5 * ramp(t, O - 0.7, O - 0.1) : 0;
  const spots = [[180, 900], [900, 900], [190, 620], [890, 620], [170, 1170], [910, 1170]], items = s.items as { item: string; at: number; text: string }[];
  return (
    <AbsoluteFill>
      <Rays t={t} a={tint(k.gold, 42)} b={tint(k.gold, 26)} />
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={2010} size={0.98} shadow={false} {...alive(s, t, f)} />
      <Draw><g transform={`rotate(${shake * 0.4} 540 1500) translate(${shake} 0)`}>
        <path d="M310 1230 L770 1230 L770 1290 L310 1290Z" fill="#8a5a30" />
        <g transform={`rotate(${-118 * lid} 310 1240)`}><path d="M310 1240 H540 V1262 H310Z" fill="#dba671" /></g><g transform={`rotate(${118 * lid} 770 1240)`}><path d="M770 1240 H540 V1262 H770Z" fill="#dba671" /></g>
        <rect x="300" y="1250" width="480" height="330" rx="12" fill="#c98f5c" /><path d="M496 1250 H584 V1580 H496Z" fill="#e9c9a4" strokeWidth="5" /><path d="M540 1476 C470 1430 488 1378 516 1382 Q534 1384 540 1402 Q546 1384 564 1382 C592 1378 610 1430 540 1476Z" fill={k.accent} strokeWidth="6" />
      </g><rect x="-10" y="1572" width="1100" height="60" fill="#fff" /><rect x="-10" y="1632" width="1100" height="320" fill={tint(k.accent, 40)} /></Draw>
      <Burst x={540} y={1180} u={t - O} k={k} big={1.3} />
      {items.map((p, i) => {
        const q = ramp(t, p.at, p.at + 0.55, Easing.out(Easing.cubic)), [x, y] = spots[i]; if (t < p.at) return null;
        return <div key={i} style={{ position: "absolute", left: 540 + (x - 540) * q - 150, top: 1230 + (y - 1230) * q - Math.sin(q * Math.PI) * 170 - 110 + 10 * Math.sin(t * 2.6 + i), width: 300, display: "flex", flexDirection: "column", alignItems: "center", transform: `scale(${0.3 + 0.7 * q}) rotate(${(1 - q) * 300 + (i % 2 ? 6 : -6)}deg)` }}>
          <div style={{ filter: EDGE }}><Product what={p.item} k={k} n={i} high={200} /></div>{p.text && <div style={{ ...k.font, background: "#fff", border: `6px solid ${LINE}`, borderRadius: 20, padding: "4px 16px", fontSize: fit(p.text, 220, 46), color: k.ink, whiteSpace: "nowrap" }}>{p.text}</div>}</div>;
      })}
      <Captions words={s.words} t={t} k={k} top={250} size={88} />
      <Label k={k} text={s.title} at={O + 0.2} t={t} top={350} />
    </AbsoluteFill>
  );
};

// Before and after, close up: at `at` a line crosses the picture, and it ends half and half.
const Split: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), A = s.at as number, line = t < A ? 1090 : 1090 - 1100 * ramp(t, A, A + 0.6) + 550 * ramp(t, A + 1.25, A + 1.75), size = 1.6, m = { tilt: Math.sin(t * 2) * 1.2 + (speaking(s.words, t) ? Math.sin(t * 11) * 0.9 : 0) };
  const half = (q: { outfit: string; look?: string; label: string }, after: boolean) => (
    <AbsoluteFill style={{ background: after ? `radial-gradient(rgba(255,255,255,.55) 11px, transparent 12px) 0 0/90px 90px, ${tint(k.accent, 34)}` : "repeating-linear-gradient(90deg,#b9c6d8 0 88px,#c8d3e2 88px 176px)", clipPath: after ? `inset(0 0 0 ${Math.max(0, line)}px)` : undefined }}>
      <Doll k={k} outfit={q.outfit} face={q.look ? `${q.look}/${f.face.split("/").pop()}` : f.face} pose="stand" x={540} foot={2830} size={size} shadow={false} {...m} />
    </AbsoluteFill>
  );
  const tag = (text: string, x: number, after: boolean) => text && <div style={{ position: "absolute", left: x - 230, top: 1480, width: 460, display: "flex", justifyContent: "center" }}><div style={{ ...k.font, background: after ? k.accent : "#fff", color: after ? "#fff" : LINE, border: `8px solid ${LINE}`, borderRadius: 24, padding: "10px 30px", fontSize: fit(text, 370, 74), lineHeight: 1.1, whiteSpace: "nowrap" }}>{text}</div></div>;
  const settled = ramp(t, A + 1.25, A + 1.75);
  return (
    <AbsoluteFill>
      {half(s.before, false)}{half(s.after, true)}
      {line > 0 && line < 1080 && <div style={{ position: "absolute", left: line - 8, top: 0, width: 16, height: 1920, background: "#fff", boxShadow: "0 0 26px rgba(40,20,60,.45)" }}><svg width="120" height="120" viewBox="-60 -60 120 120" style={{ position: "absolute", left: -52, top: 1230 }}><circle r="50" fill="#fff" stroke={LINE} strokeWidth="8" /><path d="M-14 -18 L-32 0 L-14 18 M14 -18 L32 0 L14 18" fill="none" stroke={LINE} strokeWidth="9" strokeLinecap="round" strokeLinejoin="round" /></svg></div>}
      {(t < A + 0.3 || settled > 0) && tag(s.before.label, t < A + 0.3 ? 540 : 275, false)}
      {t >= A + 0.3 && tag(s.after.label, 540 + 265 * settled, true)}
      <svg width="1080" height="1920" style={{ position: "absolute" }}>{t > A + 0.3 && Array.from({ length: 12 }, (_, i) => { const q = (t * 0.9 + i * 0.29) % 1, x = 590 + (i * 137) % 450; return x > line && <path key={i} transform={`translate(${x} ${470 + (i * 211) % 900}) scale(${Math.sin(q * Math.PI) * (0.7 + (i % 3) * 0.3)})`} d="M0 -34 L8 -8 L34 0 L8 8 L0 34 L-8 8 L-34 0 L-8 -8Z" fill={i % 2 ? k.gold : "#fff"} />; })}</svg>
      <Captions words={s.words} t={t} k={k} top={262} size={92} />
    </AbsoluteFill>
  );
};

// Coffee: the cup and the battery fill up, and at `wake` it wakes.
const Coffee: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), O = s.wake as number, up = t >= O, q = ramp(t, s.from + 0.35, O - 0.05, Easing.linear), m = alive(s, t, f), hop = up ? Math.abs(Math.sin(Math.min(1, (t - O) / 0.6) * Math.PI * 2)) * 60 : 0, color = q > 0.75 ? "#4fd18b" : q > 0.35 ? k.gold : "#ff5b6e";
  return (
    <AbsoluteFill style={{ backgroundColor: "#ffe9d2", backgroundImage: "linear-gradient(rgba(255,255,255,.7) 5px,transparent 5px),linear-gradient(90deg,rgba(255,255,255,.7) 5px,transparent 5px)", backgroundSize: "108px 108px" }}>
      {up && <AbsoluteFill style={{ opacity: ramp(t, O, O + 0.2) }}><Rays t={t} a={tint(k.gold, 60)} b={tint(k.gold, 34)} /></AbsoluteFill>}
      {!up && <Draw><rect x="60" y="640" width="280" height="26" rx="6" fill="#c98f5c" /><path d="M90 640 v-70 h54 v70Z" fill="#ff8fab" /><path d="M170 640 v-94 h56 v94Z" fill="#8fcdb6" /><path d="M252 640 v-60 h54 v60Z" fill="#ffd45c" /></Draw>}
      <Doll k={k} outfit={s.outfit} face={f.face} pose={up ? f.pose ?? "stand" : "stand"} x={540} foot={2030 - hop} size={1} shadow={false} {...m} tilt={up ? m.tilt : 7 + 5 * Math.sin(t * 1.6)} low={up ? 0 : 10 + 8 * Math.sin(t * 1.6)} />
      <Draw>
        <rect x="-10" y="1440" width="1100" height="60" fill="#fff" /><rect x="-10" y="1500" width="1100" height="460" fill={tint(k.accent, 34)} />{[40, 560].map((x) => <g key={x}><rect x={x} y="1540" width="480" height="330" rx="20" fill="#fff" /><circle cx={x + 240} cy="1590" r="20" fill="#f3cf7a" /></g>)}
        <rect x="70" y="1090" width="270" height="350" rx="24" fill="#e5405e" /><rect x="102" y="1210" width="206" height="196" rx="14" fill="#3a1520" /><rect x="176" y="1190" width="58" height="42" rx="8" fill="#dfe6ee" /><circle cx="130" cy="1150" r="15" fill={Math.floor(t * 4) % 2 ? "#7df0b0" : "#fff"} strokeWidth="5" /><path d="M170 1150 H290" stroke="#fff" />
        {q > 0 && q < 1 && <path d={`M205 1234 V${1392 - 90 * q}`} stroke="#6b3a1e" strokeWidth="13" />}
        <path d="M152 1290 H258 V1382 Q258 1402 238 1402 H172 Q152 1402 152 1382Z" fill="#fff" fillOpacity=".85" /><path d={`M160 ${1392 - 88 * q} H250 V1380 Q250 1394 236 1394 H174 Q160 1394 160 1380Z`} fill="#6b3a1e" stroke="none" /><path d="M258 1312 q38 6 0 58" fill="none" />
        {[0, 1, 2].map((i) => { const z = (t * 0.6 + i / 3) % 1; return <path key={i} d={`M${175 + i * 30} ${1080 - z * 130} q${14 * Math.sin(t * 3 + i)} -28 0 -56`} fill="none" stroke="#fff" strokeWidth="12" opacity={Math.sin(z * Math.PI) * 0.9} />; })}
        <g transform="translate(50 0)"><rect x="838" y="800" width="60" height="30" rx="8" fill={LINE} /><rect x="786" y="826" width="164" height="300" rx="30" fill="#fff" />{[0, 1, 2, 3].map((i) => <rect key={i} x="808" y={1044 - i * 66} width="120" height="54" rx="12" fill={q >= (i + 0.6) / 4 ? color : "#e8e3ec"} stroke="none" opacity={q < 0.15 && i === 0 ? 0.4 + 0.6 * (Math.floor(t * 5) % 2) : 1} />)}</g>
      </Draw>
      {!up && [0, 1, 2].map((i) => { const z = ((t - s.from) * 0.55 + i / 3) % 1; return <div key={i} style={{ position: "absolute", left: 690 + z * 90, top: 720 - z * 190, opacity: Math.sin(z * Math.PI) }}><Big k={k} size={46 + z * 50}>Z</Big></div>; })}
      <Burst x={540} y={900} u={t - O} k={k} big={1.3} />
      <Captions words={s.words} t={t} k={k} top={250} size={88} />
      <Label k={k} text={s.title} at={O + 0.1} t={t} top={350} />
    </AbsoluteFill>
  );
};

// On the treadmill, with a list on the wall that gets a tick at each word.
const Treadmill: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), points = s.points as { text: string; at: number }[], u = t - s.from, end = s.at as number | null, over = end !== null && t >= end, walk = stride(k, s.outfit), n = Math.floor(u / 0.1), run = over ? (end! - s.from) * 700 : u * 700, x = 300;
  return (
    <AbsoluteFill style={{ background: "repeating-linear-gradient(90deg,#cfe3ff 0 90px,#dcebff 90px 180px)" }}>
      <Draw><rect x="-10" y="1500" width="1100" height="440" fill="#5a6480" /><path d="M-10 1640 H1090 M-10 1790 H1090" strokeWidth="4" opacity=".4" /><rect x="556" y="520" width="470" height={70 + points.length * 128 > 460 ? 540 : 70 + points.length * 128} rx="30" fill="#fff" /><rect x="700" y="490" width="180" height="56" rx="16" fill={k.gold} />
        <path d="M740 1590 L800 1110" strokeWidth="44" /><path d="M740 1590 L800 1110" stroke="#dfe6ee" strokeWidth="28" /><path d="M790 1130 H640" strokeWidth="38" /><path d="M790 1130 H640" stroke={k.accent} strokeWidth="22" /><rect x="720" y="1000" width="200" height="126" rx="20" fill="#1c2233" transform="rotate(-6 820 1060)" /></Draw>
      <div style={{ ...k.font, position: "absolute", left: 722, top: 1024, width: 196, textAlign: "center", transform: "rotate(-6deg)", fontSize: 62, color: "#7df0b0" }}>{(over ? 0 : Math.min(15, 6 + u * 1.7)).toFixed(1).replace(".", s.comma ? "," : ".")}</div>
      {over ? <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={x} foot={1590} size={0.78} {...alive(s, t, f)} /> : <Doll k={k} outfit={s.outfit} face={f.face} pose={walk[n % walk.length]} x={x + 14 * Math.sin(t * 2)} foot={1590 - (n % 2) * 24} size={0.78} tilt={[4, 0, -4, 0][n % 4]} lean={4} />}
      {!over && <Draw>{[0, 1, 2, 3].map((i) => { const z = (t * 1.1 + i / 4) % 1; return <path key={i} transform={`translate(${x - 130 - z * 120} ${760 - Math.sin(z * Math.PI) * 90 + z * 90 + i * 24}) rotate(40)`} d="M0 -24 Q22 8 0 22 Q-22 8 0 -24Z" fill="#7cc8f2" strokeWidth="5" opacity={1 - z} />; })}</Draw>}
      <Draw><rect x="70" y="1586" width="740" height="66" rx="33" fill="#2b3147" />{Array.from({ length: 9 }, (_, i) => { const a = ((i * 80 - run) % 720 + 720) % 720; return <path key={i} d={`M${90 + a * 0.97} 1602 l-14 34`} stroke="#8a93a6" strokeWidth="7" />; })}<circle cx="103" cy="1619" r="17" fill="#dfe6ee" /><circle cx="777" cy="1619" r="17" fill="#dfe6ee" /></Draw>
      {points.map((p, i) => t >= p.at && <div key={i} style={{ position: "absolute", left: 584, top: 572 + i * (points.length > 3 ? 116 : 128), width: 420, height: 100, display: "flex", alignItems: "center", gap: 18, transformOrigin: "0 50%", transform: `scale(${pop(t, p.at)})` }}>
        <svg width="78" height="78" viewBox="-52 -52 104 104" style={{ flex: "none" }}><circle r="46" fill="#2fae7b" /><path d={MARKS.yes[1]} fill="none" stroke="#fff" strokeWidth="13" strokeLinecap="round" strokeLinejoin="round" /></svg><div style={{ ...k.font, fontSize: fit(p.text, 312, 66), color: k.ink, whiteSpace: "nowrap" }}>{p.text}</div></div>)}
      {over && <Burst x={x} y={800} u={t - end!} k={k} />}
      <Captions words={s.words} t={t} k={k} top={262} size={90} />
      {end !== null && <Label k={k} text={s.title} at={end + 0.1} t={t} top={350} size={76} />}
    </AbsoluteFill>
  );
};

// Dinner by candlelight, until the bill arrives at `bill`.
const Dinner: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), B = s.bill as number, q = pop(t, B, 11, 130), flame = (i: number) => 1 + 0.12 * Math.sin(t * 13 + i * 2) + 0.06 * Math.sin(t * 29 + i);
  return (
    <AbsoluteFill style={{ background: "repeating-linear-gradient(90deg,#5b2145 0 90px,#662750 90px 180px)" }}>
      <Draw><rect x="60" y="500" width="270" height="400" rx="135" fill="#1c2450" />{[[130, 620], [210, 570], [270, 690], [170, 740], [240, 810]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r={5 + 2 * Math.sin(t * 3 + i)} fill="#fff" stroke="none" />)}<path d="M195 500 V900 M60 700 H330" opacity=".6" /><path d="M540 -10 V400" strokeWidth="10" /><path d="M460 480 Q470 390 540 390 Q610 390 620 480Z" fill={k.gold} /></Draw>
      <AbsoluteFill style={{ background: "radial-gradient(circle at 540px 1150px,rgba(255,196,96,.5),rgba(255,196,96,0) 760px)" }} />
      <Doll k={k} outfit={s.outfit} face={f.face} pose={f.pose ?? "stand"} x={540} foot={2070} size={1} shadow={false} {...alive(s, t, f)} />
      <Draw>
        <path d="M-10 1460 H1090 V1960 H-10Z" fill="#fff" />{Array.from({ length: 10 }, (_, i) => <path key={i} d={`M${i * 122 - 10} 1560 q61 70 122 0`} fill="none" stroke={k.accent} strokeWidth="9" />)}
        <ellipse cx="540" cy="1476" rx="190" ry="34" fill="#f2f4f8" /><ellipse cx="540" cy="1470" rx="120" ry="20" fill="#fff" strokeWidth="5" /><path d="M452 1462 Q470 1396 540 1396 Q610 1396 628 1462 Q540 1488 452 1462Z" fill="#ffd45c" /><path d="M470 1444 q18 -30 36 0 q18 -30 36 0 q18 -30 36 0 q18 -30 36 0" fill="none" stroke="#c98f5c" strokeWidth="7" /><circle cx="520" cy="1400" r="17" fill="#e5405e" strokeWidth="6" /><circle cx="566" cy="1406" r="17" fill="#e5405e" strokeWidth="6" />
        {[150, 930].map((x, i) => <g key={x}><rect x={x - 22} y="1270" width="44" height="180" rx="8" fill="#fff6d2" /><path d={`M${x} 1270 v-16`} strokeWidth="6" /><g transform={`translate(${x} 1252) scale(${2 - flame(i)} ${flame(i)})`}><path d="M0 0 Q-30 -32 0 -86 Q30 -32 0 0Z" fill="#ff9f43" strokeWidth="6" /><path d="M0 -4 Q-13 -20 0 -46 Q13 -20 0 -4Z" fill="#fff3c4" stroke="none" /></g><ellipse cx={x} cy="1456" rx="54" ry="16" fill={k.gold} /></g>)}
        <path d="M318 1452 V1372 M290 1456 H346" strokeWidth="9" /><path d="M282 1270 H354 Q362 1372 318 1372 Q274 1372 282 1270Z" fill="#dff1f6" fillOpacity=".7" /><path d="M281 1306 H355 Q354 1364 318 1364 Q282 1364 281 1306Z" fill="#b3163a" stroke="none" />
      </Draw>
      {t >= B && <div style={{ position: "absolute", left: 716, top: 640 - (1 - q) * 900, width: 300, height: 560, transform: `rotate(${7 + 2 * Math.sin(t * 3)}deg)`, filter: "drop-shadow(0 14px 14px rgba(20,5,20,.4))" }}>
        <svg width="300" height="560" style={{ position: "absolute" }}><path d={`M6 6 H294 V540 ${Array.from({ length: 12 }, (_, i) => `L${294 - (i + 0.5) * 24} ${i % 2 ? 552 : 520} L${294 - (i + 1) * 24} 540`).join(" ")}Z`} fill="#fff" stroke={LINE} strokeWidth="8" strokeLinejoin="round" />{[0, 1, 2, 3, 4].map((i) => <path key={i} d={`M36 ${130 + i * 46} H${150 + (i * 37) % 50} M226 ${130 + i * 46} H264`} stroke="#b9bfcc" strokeWidth="13" strokeLinecap="round" />)}<path d="M30 366 H270" stroke={LINE} strokeWidth="6" strokeDasharray="14 12" /></svg>
        <div style={{ ...k.font, position: "absolute", top: 36, width: 300, textAlign: "center", fontSize: fit(s.label, 220, 52), color: k.ink, whiteSpace: "nowrap" }}>{s.label}</div><div style={{ ...k.font, position: "absolute", top: 398, width: 300, textAlign: "center", fontSize: fit(s.total, 236, 92), color: "#e5405e", whiteSpace: "nowrap", transform: `scale(${pop(t, B + 0.45)})` }}>{s.total}</div></div>}
      <Captions words={s.words} t={t} k={k} top={250} size={88} dark />
      <Label k={k} text={s.title} at={B + 0.6} t={t} top={350} />
    </AbsoluteFill>
  );
};

// On the sofa with the phone: "five more minutes", and the clock runs until `late`.
const Sofa: React.FC<SceneProps> = ({ s, t, k }) => {
  const f = faceNow(s, t), L = s.late as number, q = ramp(t, s.from + 0.4, L, Easing.in(Easing.quad)), mins = Math.round(s.start + (s.end - s.start) * q) % 1440, done = t >= L, [h, m] = [Math.floor(mins / 60), mins % 60], u = t - s.from;
  return (
    <AbsoluteFill style={{ background: "repeating-linear-gradient(90deg,#8d82c4 0 90px,#978ccd 90px 180px)" }}>
      <Draw><path d="M900 1500 V900" strokeWidth="18" /><path d="M820 910 L856 760 H944 L980 910Z" fill={q > 0.6 ? "#a99b86" : "#ffe9a8"} />
        <path d="M110 1700 V1080 Q110 960 240 960 H840 Q970 960 970 1080 V1700Z" fill="#3fa08a" /><path d="M540 970 V1500" opacity=".5" /><path d="M250 1460 L200 1220 Q196 1190 230 1186 L420 1170 L450 1440Z" fill={k.gold} /></Draw>
      <Doll k={k} outfit={s.outfit} face={f.face} pose="stand" x={540} foot={2130} size={1} shadow={false} {...alive(s, t, f)} lean={0} />
      <Draw>
        <path d="M150 1960 V1500 Q360 1440 540 1476 Q720 1440 930 1500 V1960Z" fill={k.accent} />{[0, 1, 2, 3].map((i) => <path key={i} d={`M150 ${1590 + i * 90} Q360 ${1530 + i * 90} 540 ${1566 + i * 90} Q720 ${1530 + i * 90} 930 ${1590 + i * 90}`} fill="none" stroke="#fff" strokeWidth="12" opacity=".5" />)}
        <path d="M30 1960 V1360 Q30 1270 115 1270 Q200 1270 200 1360 V1960Z" fill="#4db49d" /><path d="M880 1960 V1360 Q880 1270 965 1270 Q1050 1270 1050 1360 V1960Z" fill="#4db49d" />
      </Draw>
      <AbsoluteFill style={{ background: "#0d1240", opacity: 0.08 + 0.26 * q }} />
      <AbsoluteFill style={{ background: "radial-gradient(circle at 540px 1330px,rgba(150,205,255,.5),rgba(150,205,255,0) 520px)", mixBlendMode: "screen", opacity: 0.3 + 0.3 * q + 0.06 * Math.sin(t * 9) }} />
      <Draw><g transform={`translate(540 1390) rotate(${2 * Math.sin(t * 2)})`}><rect x="-86" y="-140" width="172" height="290" rx="30" fill="#2b3147" /><rect x="-62" y="-116" width="66" height="66" rx="18" fill="#444c68" strokeWidth="6" /><circle cx="-29" cy="-83" r="15" fill="#9fc4ff" strokeWidth="6" /><path d="M0 60 C-46 30 -34 -6 -14 -2 Q-3 0 0 12 Q3 0 14 -2 C34 -6 46 30 0 60Z" fill={k.accent} strokeWidth="6" /></g></Draw>
      {[0, 1, 2, 3, 4].map((i) => { const z = (u * (0.5 + q * 0.7) + i / 5) % 1, side = i % 2 ? 1 : -1; return <div key={i} style={{ position: "absolute", left: 540 + side * (120 + z * 250) - 50, top: 1300 - z * 520, transform: `scale(${0.55 * Math.sin(z * Math.PI) + 0.1})` }}><Item what="heart" k={k} n={i} /></div>; })}
      <div style={{ position: "absolute", left: 300, top: 420, width: 480, height: 190, borderRadius: 40, background: "#141a30", border: `10px solid ${LINE}`, boxSizing: "border-box", display: "flex", alignItems: "center", justifyContent: "center", transform: done ? `rotate(${Math.sin(t * 40) * 3 * Math.max(0, 1 - (t - L) / 0.8)}deg) scale(${1 + 0.12 * Math.max(0, 1 - (t - L) / 0.5)})` : undefined }}><div style={{ ...k.font, fontSize: 124, lineHeight: 1, color: done ? "#ff6b7d" : "#7dd6ff", whiteSpace: "nowrap" }}>{`${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`}</div></div>
      <Captions words={s.words} t={t} k={k} top={250} size={86} dark />
      <Bang k={k} text={s.shout} at={L + 0.25} t={t} x={850} y={760} r={170} />
    </AbsoluteFill>
  );
};

const DRAW: Record<string, React.FC<SceneProps>> = { hook: Hook, photos: Photos, freeze: Freeze, globe: Globe, chat: Chat, cta: CallToAction, walk: Walk, drive: Drive, lift: Lift, carpet: Carpet, tears: Tears, pile: Pile, vanity: Vanity, folders: Folders, game: Game, change: Change, helicopter: Helicopter, lasers: Lasers, mask: Mask, countdown: Countdown, fuse: Fuse, bed: Bed,
  shower: Shower, call: Call, fitting: Fitting, shop: Shop, unboxing: Unboxing, split: Split, coffee: Coffee, treadmill: Treadmill, dinner: Dinner, sofa: Sofa };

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
