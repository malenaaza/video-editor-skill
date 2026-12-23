// A fast vertical Reel made from a few photos of the presenter and one voice file, with six kinds of scene: a hook in huge
// letters, the photos dropping in, a freeze with the name, a flight round a turning globe, a chat request and a call to action.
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
type Face = { face: string; at: number };
export type PhotoScene = { kind: string; from: number; to: number; words: Word[]; faces?: Face[]; [k: string]: any };
export type PhotoReelProps = {
  scenes: PhotoScene[]; total: number; folder: string; accent: string; gold: string; ink: string; fontFile?: string;
};
type Look = { accent: string; gold: string; ink: string; src: (n: string) => string; font: React.CSSProperties };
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
  const px = fit(shown.join(" "), 960, size);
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
          <Row top={400} move={`scale(${1.5 - 0.5 * ramp(u, 0, 0.16)}) rotate(-5deg)`}><Big k={k} size={fit(s.title, 900, 200)} color={k.accent}>{s.title}</Big></Row>
        ) : (
          <div style={{ position: "absolute", left: 325, top: 265, width: 430, height: 330, transform: `scale(${pop(t, s.until)}) rotate(-6deg)`, filter: EDGE }}>
            {s.icon ? <div style={{ fontSize: 270, lineHeight: "330px", textAlign: "center" }}>{s.icon}</div> : <Camera />}
            <svg width="430" height="330" style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
              {strokes.map(([a, b, c, d, wait], i) => {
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
  const size = fit(s.name, 960, 214), top = Math.max(210, s.hair - 170 - size - (s.handle ? 100 : 0));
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
      <Row top={262} move={`scale(${pop(t, one.at - 0.05)})`}><Big k={k} size={fit(one.text, 900, 104)} color="#fff" edge={NIGHT}>{one.text}</Big></Row>
      <Row top={398}>
        <div style={{ position: "relative", background: "#fff", borderRadius: 60, padding: "26px 70px 30px", boxShadow: "0 24px 44px rgba(80,0,40,.35)", transform: `scale(${pop(t, two.at - 0.04, 9, 170) * beat}) rotate(-3deg)` }}>
          <Big k={k} size={fit(two.text, 740, 198)} color={k.accent} edge="transparent">{two.text}</Big>
          <svg width="90" height="70" style={{ position: "absolute", left: 120, bottom: -56 }}><path d="M0 0 L84 0 L16 66Z" fill="#fff" /></svg>
        </div>
      </Row>
      <Row top={745} move={`scale(${pop(t, three.at - 0.05)})`}><Big k={k} size={fit(three.text, 900, 96)} color={k.gold} edge={NIGHT}>{three.text}</Big></Row>
      <Presenter s={s} t={t} k={k} hair={905} />
    </AbsoluteFill>
  );
};

const DRAW: Record<string, React.FC<SceneProps>> = { hook: Hook, photos: Photos, freeze: Freeze, globe: Globe, chat: Chat, cta: CallToAction };

export const PhotoReel: React.FC<PhotoReelProps> = ({ scenes, folder, accent, gold, ink, fontFile }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps + 1e-4;
  useBrandFont("PhotoReelFont", fontFile);
  // a heavy brand font file is used as it is: asking for a bolder weight would make the browser thicken it
  const font: React.CSSProperties = fontFile
    ? { fontFamily: "PhotoReelFont, 'Segoe UI Emoji', 'Apple Color Emoji', sans-serif", fontWeight: 400 }
    : { fontFamily: "'Arial Black', 'Segoe UI Black', 'Segoe UI Emoji', 'Apple Color Emoji', sans-serif", fontWeight: 900 };
  const k: Look = { accent, gold, ink, font, src: (n) => staticFile(`${folder}/${n}`) };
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
