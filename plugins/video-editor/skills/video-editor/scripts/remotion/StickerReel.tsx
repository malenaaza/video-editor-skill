// A scrapbook-style Reel: a paper background per scene, the presenter cut out with a white sticker outline at the
// bottom, a sticker or card for each idea, and word captions. Made from images of the presenter (cutout.py), not filmed.
// Every position, text and time comes from props written by `stickerreel.py build`, so this file only draws: never edit
// it for one video. The size is 1080x1920 (coordinates are pixels of that frame); the top 210 px and the bottom 320 px
// are kept free of text for the apps' own buttons.
//
// Copy this file into the Remotion project's src folder and register it in src/Root.tsx:
//   import { StickerReelComposition } from "./StickerReel";
//   ... <StickerReelComposition />
// Render: npx remotion render src/index.ts StickerReel out/reel.mp4 --props=stickerreel-props.json --codec=h264 --crf=14
// (the video comes out silent: mix `audio.m4a` from the same build with FFmpeg, see references/cutout-presenter.md)
import React from "react";
import { AbsoluteFill, Composition, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

type Word = { w: string; s: number; e: number };
type Item = { kind: string; at: number; x?: number; y?: number; rot?: number; [k: string]: any };
export type Scene = {
  from: number; to: number; bg: string; face?: string; faceRot?: number; faceDx?: number; faceWidth?: number;
  capColor?: string; captions?: boolean; items: Item[];
};
export type StickerReelProps = { scenes: Scene[]; words: Word[]; total: number; handle?: string; captionTop?: number };

const SERIF = "Georgia, 'Times New Roman', serif";
const SANS = "'Segoe UI', Arial, sans-serif";
const EMOJI = "'Segoe UI Emoji', 'Apple Color Emoji', sans-serif";
const INK = "#1d2a4d";
const OUTLINE =
  "drop-shadow(6px 0 0 #fff) drop-shadow(-6px 0 0 #fff) drop-shadow(0 6px 0 #fff) drop-shadow(0 -6px 0 #fff) drop-shadow(0 12px 14px rgba(0,0,0,.28))";

const BG: Record<string, React.CSSProperties> = {
  lilac: {
    backgroundColor: "#d3c0ee",
    backgroundImage: "linear-gradient(rgba(255,255,255,.35) 2px, transparent 2px), linear-gradient(90deg, rgba(255,255,255,.35) 2px, transparent 2px)",
    backgroundSize: "70px 70px",
  },
  pink: { backgroundImage: "repeating-linear-gradient(90deg, #fbd3de 0 56px, #fff2f5 56px 112px)" },
  green: { backgroundImage: "repeating-linear-gradient(90deg, #c4c96f 0 56px, #aeb356 56px 112px)" },
  blue: { backgroundColor: "#bfe3ec", backgroundImage: "radial-gradient(rgba(255,255,255,.9) 5px, transparent 6px)", backgroundSize: "56px 56px" },
  navy: { backgroundColor: "#17345f", backgroundImage: "radial-gradient(rgba(255,255,255,.22) 3px, transparent 4px)", backgroundSize: "48px 48px" },
};

const popScale = (t: number, at: number, fps: number) =>
  t < at ? 0 : spring({ frame: Math.round((t - at) * fps), fps, config: { damping: 11, stiffness: 140, mass: 0.7 } });

const Pop: React.FC<{ t: number; at: number; rot?: number; style?: React.CSSProperties; children: React.ReactNode }> = ({ t, at, rot = 0, style, children }) => {
  const { fps } = useVideoConfig();
  const s = popScale(t, at, fps);
  return <div style={{ position: "absolute", transform: `scale(${s}) rotate(${rot}deg)`, opacity: s > 0 ? 1 : 0, ...style }}>{children}</div>;
};

const Card: React.FC<{ style?: React.CSSProperties; children: React.ReactNode }> = ({ style, children }) => (
  <div style={{ position: "relative", background: "#fff", borderRadius: 44, boxShadow: "0 16px 30px rgba(0,0,0,.22)", ...style }}>{children}</div>
);

const draw = (it: Item, t: number, fps: number): React.ReactNode => {
  const at = it.at;
  const pos = { left: it.x ?? 0, top: it.y ?? 0 };
  const rot = it.rot ?? 0;
  switch (it.kind) {
    case "emoji":
      return <Pop t={t} at={at} rot={rot} style={pos}><div style={{ fontFamily: EMOJI, fontSize: it.size ?? 200, lineHeight: 1, filter: OUTLINE }}>{it.e}</div></Pop>;
    case "tape":
      return (
        <Pop t={t} at={at} rot={rot} style={pos}>
          <div style={{ display: "inline-block", padding: `${(it.size ?? 64) * 0.18}px ${(it.size ?? 64) * 0.5}px`, background: it.color ?? "#ffe27a", color: INK, fontFamily: SERIF, fontWeight: 900, fontSize: it.size ?? 64, boxShadow: "0 8px 14px rgba(0,0,0,.25)", clipPath: "polygon(2% 0, 98% 3%, 100% 50%, 97% 100%, 3% 97%, 0 50%)" }}>{it.text}</div>
        </Pop>
      );
    case "pill": {
      const size = it.size ?? 72;
      return (
        <Pop t={t} at={at} rot={rot} style={pos}>
          <Card style={{ padding: "14px 40px", borderRadius: 80, display: "flex", alignItems: "center", gap: 22, background: it.color ?? "#fff" }}>
            {it.emoji && <span style={{ fontFamily: EMOJI, fontSize: size * 0.95 }}>{it.emoji}</span>}
            <span style={{ fontFamily: SERIF, fontWeight: 900, fontSize: size, color: INK }}>{it.text}</span>
          </Card>
        </Pop>
      );
    }
    case "text":
      return (
        <Pop t={t} at={at} rot={rot} style={pos}>
          <div style={{ fontFamily: SERIF, fontWeight: 900, fontSize: it.size ?? 80, lineHeight: 1.0, color: INK, whiteSpace: "nowrap", WebkitTextStroke: "12px #fff", paintOrder: "stroke fill" as any }}>
            {(it.lines ?? [it.text]).map((l: string, i: number, all: string[]) => (
              <div key={i} style={{ color: it.accent && i === all.length - 1 ? it.accent : INK }}>{l}</div>
            ))}
          </div>
        </Pop>
      );
    case "cross": {
      const k = (d: number) => interpolate(t, [at + d, at + d + 0.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      const [x1, y1, x2, y2] = [it.x1, it.y1, it.x2, it.y2];
      return (
        <svg width="1080" height="1920" style={{ position: "absolute", left: 0, top: 0 }}>
          <line x1={x1} y1={y1} x2={x1 + (x2 - x1) * k(0)} y2={y1 + (y2 - y1) * k(0)} stroke="#e5383b" strokeWidth={it.width ?? 36} strokeLinecap="round" style={{ filter: OUTLINE }} />
          <line x1={x2} y1={y1} x2={x2 + (x1 - x2) * k(0.25)} y2={y1 + (y2 - y1) * k(0.25)} stroke="#e5383b" strokeWidth={it.width ?? 36} strokeLinecap="round" style={{ filter: OUTLINE }} />
        </svg>
      );
    }
    case "checklist":
      return (
        <Pop t={t} at={at} rot={rot} style={pos}>
          <Card style={{ width: it.w ?? 820, padding: "28px 44px 20px", borderRadius: 30 }}>
            <div style={{ position: "absolute", top: -26, left: 300, width: 220, height: 56, background: "#f6a6c1", opacity: 0.9, transform: "rotate(-3deg)" }} />
            <div style={{ fontFamily: SERIF, fontWeight: 900, fontSize: 60, color: INK, marginBottom: 6 }}>{it.title}</div>
            {(it.rows ?? []).map((r: any) => {
              const k = popScale(t, r.at, fps);
              return (
                <div key={r.text} style={{ display: "flex", alignItems: "center", gap: 28, height: 98, borderTop: "3px dashed #d8d8e6" }}>
                  <div style={{ width: 58, height: 58, borderRadius: 16, border: `5px solid ${INK}`, display: "flex", alignItems: "center", justifyContent: "center", background: k > 0.05 ? "#8fd694" : "#fff" }}>
                    <span style={{ fontFamily: SANS, fontWeight: 900, fontSize: 48, color: INK, transform: `scale(${k})` }}>✓</span>
                  </div>
                  <div style={{ fontFamily: SERIF, fontWeight: 800, fontSize: 56, color: INK }}>{r.text}</div>
                </div>
              );
            })}
          </Card>
        </Pop>
      );
    case "chat": {
      const msg: string = it.user ?? "";
      const t0 = at + 0.5;
      const n = Math.max(0, Math.min(msg.length, Math.floor((t - t0) / 0.04)));
      const typedAt = t0 + msg.length * 0.04;
      const reply = popScale(t, it.replyAt ?? typedAt + 0.5, fps);
      return (
        <Pop t={t} at={at} rot={rot} style={pos}>
          <Card style={{ width: it.w ?? 880, padding: 36, borderRadius: 48 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 18, marginBottom: 26 }}>
              <div style={{ width: 22, height: 22, borderRadius: 11, background: "#ff7a59" }} />
              <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 36, color: INK }}>{it.name ?? "Claude"}</div>
            </div>
            <div style={{ background: "#e9e4fb", borderRadius: 34, padding: "26px 32px", fontFamily: SANS, fontSize: 44, lineHeight: 1.25, color: INK, minHeight: 190, fontWeight: 600 }}>
              {msg.slice(0, n)}{t < typedAt + 0.3 && <span style={{ opacity: Math.floor(t * 3) % 2 }}>|</span>}
            </div>
            {it.reply && (
              <div style={{ marginTop: 26, transform: `scale(${reply})`, transformOrigin: "left top", opacity: reply > 0 ? 1 : 0, background: "#d9f5e1", borderRadius: 34, padding: "22px 30px", fontFamily: SANS, fontSize: 42, color: "#1f6b3a", fontWeight: 700 }}>{it.reply}</div>
            )}
          </Card>
        </Pop>
      );
    }
    case "phone":
      return (
        <Pop t={t} at={at} rot={rot} style={pos}>
          <Card style={{ width: 400, height: 640, borderRadius: 50, background: "#2a2a44", padding: 18 }}>
            <div style={{ width: "100%", height: "100%", borderRadius: 36, background: "linear-gradient(160deg,#8b6cff,#ff8fb1)", display: "flex", alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 30 }}>
              <div style={{ width: 130, height: 130, borderRadius: 65, background: "rgba(255,255,255,.9)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 70, color: INK, paddingLeft: 12 }}>▶</div>
              <div style={{ fontFamily: SERIF, fontWeight: 900, fontSize: 56, color: "#fff" }}>{it.text}</div>
            </div>
          </Card>
        </Pop>
      );
    case "button": {
      const done = it.doneAt !== undefined && t >= it.doneAt;
      return (
        <Pop t={t} at={at} rot={rot} style={pos}>
          <div style={{ padding: "22px 60px", background: done ? "#8fd694" : it.color ?? INK, color: done ? INK : it.textColor ?? "#fff", borderRadius: 70, fontFamily: SANS, fontWeight: 800, fontSize: it.size ?? 56, boxShadow: "0 12px 22px rgba(0,0,0,.28)", whiteSpace: "nowrap" }}>
            {done ? it.doneText ?? it.text : it.text}
          </div>
        </Pop>
      );
    }
    default:
      return null;
  }
};

const Captions: React.FC<{ words: Word[]; t: number; color: string; top: number }> = ({ words, t, color, top }) => {
  const chunks: { s: number; e: number; text: string }[] = [];
  let cur: Word[] = [];
  const flush = () => { if (cur.length) { chunks.push({ s: cur[0].s, e: cur[cur.length - 1].e, text: cur.map((x) => x.w).join(" ") }); cur = []; } };
  words.forEach((w, i) => {
    if (cur.length && w.s - cur[cur.length - 1].e > 0.4) flush();
    cur.push(w);
    if (cur.length >= 4 || /[.,;:!?]$/.test(w.w)) flush();
  });
  flush();
  const i = chunks.findIndex((k, j) => t >= k.s - 0.02 && t < Math.max(k.e + 0.25, k.s + 0.6) && (j === chunks.length - 1 || t < chunks[j + 1].s - 0.02));
  if (i < 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top, height: 170, display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center" }}>
      <div style={{ fontFamily: SERIF, fontWeight: 900, fontSize: 72, lineHeight: 1.08, color, WebkitTextStroke: "12px #fff", paintOrder: "stroke fill" as any }}>{chunks[i].text}</div>
    </div>
  );
};

const SceneView: React.FC<{ scene: Scene; words: Word[]; handle?: string; captionTop: number }> = ({ scene, words, handle, captionTop }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = scene.from + f / fps; // seconds of the whole video
  const drift = f * 0.6;
  const speaking = words.some((w) => t >= w.s - 0.05 && t <= w.e + 0.12);
  const enter = spring({ frame: f, fps, config: { damping: 13, stiffness: 110 } });
  const fw = scene.faceWidth ?? 760;
  return (
    <AbsoluteFill style={{ ...BG[scene.bg], backgroundPosition: scene.bg === "pink" || scene.bg === "green" ? `${drift}px 0` : `${drift}px ${drift}px` }}>
      {handle && <div style={{ position: "absolute", top: 220, right: 44, fontFamily: SANS, fontWeight: 700, fontSize: 26, color: INK, opacity: 0.55 }}>{handle}</div>}
      {scene.items.map((it, i) => <React.Fragment key={i}>{draw(it, t, fps)}</React.Fragment>)}
      {scene.face && (
        <Img src={staticFile(scene.face)} style={{
          position: "absolute", left: 540 - fw / 2 + (scene.faceDx ?? 0), bottom: -150, width: fw, filter: OUTLINE, transformOrigin: "50% 100%",
          transform: `translateY(${(1 - enter) * 520 + (speaking ? Math.sin(t * 19) * 7 : 0)}px) rotate(${scene.faceRot ?? 0}deg) scale(${1 + (speaking ? Math.abs(Math.sin(t * 9.5)) * 0.018 : 0)})`,
        }} />
      )}
      {scene.captions !== false && <Captions words={words.filter((w) => w.s >= scene.from - 0.05 && w.s < scene.to)} t={t} color={scene.capColor ?? INK} top={captionTop} />}
    </AbsoluteFill>
  );
};

export const StickerReel: React.FC<StickerReelProps> = ({ scenes, words, handle, captionTop = 1010 }) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill>
      {scenes.map((s, i) => (
        <Sequence key={i} from={Math.round(s.from * fps)} durationInFrames={Math.max(1, Math.round(s.to * fps) - Math.round(s.from * fps))}>
          <SceneView scene={s} words={words} handle={handle} captionTop={captionTop} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

export const StickerReelComposition: React.FC = () => (
  <Composition
    id="StickerReel" component={StickerReel} durationInFrames={900} fps={30} width={1080} height={1920}
    defaultProps={{ scenes: [], words: [], total: 30 }}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(1, Math.round(props.total * 30)) })}
  />
);
