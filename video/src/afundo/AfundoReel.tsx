import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  continueRender,
  delayRender,
  interpolate,
  OffthreadVideo,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { fontesProntas } from "../fontes";
import { clamp, theme } from "../theme";

// Reel 1 — Afundo aberto/inclinado x fechado/ereto. Versão legendada SEM voz:
// o Felipe narra lendo a legenda e depois a narração é sincronizada.
const VIDEO = "brutos/afundo.mp4";
const AMARELO = "#FFD400";
const VERMELHO = "#E8343A";
const VERDE = "#1FA855";
const CAIXA = "rgba(0,0,0,0.66)";
const sans = theme.fonts.apoio;

type Tipo = "aberto" | "fechado";
type Corte = { ini: number; dur: number; de: number; tipo: Tipo; etiqueta?: boolean; zoom?: [number, number] };

// Linha do tempo das imagens (segundos no vídeo final → trecho do bruto)
const CORTES: Corte[] = [
  // Bloco 1 (gancho, 0–8 s): alterna conforme a frase
  { ini: 0.0, dur: 1.4, de: 33.0, tipo: "aberto", etiqueta: true },
  { ini: 1.4, dur: 0.8, de: 12.0, tipo: "fechado", etiqueta: true },
  { ini: 2.2, dur: 1.0, de: 34.4, tipo: "aberto", etiqueta: true },
  { ini: 3.2, dur: 0.6, de: 12.8, tipo: "fechado", etiqueta: true },
  { ini: 3.8, dur: 0.8, de: 13.4, tipo: "fechado", etiqueta: true },
  { ini: 4.6, dur: 0.8, de: 36.4, tipo: "aberto", etiqueta: true },
  { ini: 5.4, dur: 1.3, de: 14.2, tipo: "fechado", etiqueta: true },
  { ini: 6.7, dur: 1.3, de: 37.2, tipo: "aberto", etiqueta: true },
  // Bloco 2 (errado, 8–17 s): fechado e ereto, trecho 8–17 s
  { ini: 8.0, dur: 9.0, de: 8.0, tipo: "fechado" },
  // Bloco 3 (certo, 17–29 s): aberto e inclinado, trecho 30–41 s
  { ini: 17.0, dur: 12.0, de: 29.6, tipo: "aberto" },
  // Blocos 4 e 5 (29–50 s): continua aberto e inclinado, repetindo o trecho em movimento
  { ini: 29.0, dur: 11.0, de: 30.4, tipo: "aberto", zoom: [1.04, 1.08] },
  { ini: 40.0, dur: 10.0, de: 31.0, tipo: "aberto", zoom: [1.0, 1.1] },
];
export const AFUNDO_DURACAO = 50 * 30;

// Legendas: uma frase por vez, tempo proporcional ao tamanho da frase dentro de cada bloco
const BLOCOS: { ini: number; dur: number; frases: string[] }[] = [
  {
    ini: 0,
    dur: 8,
    frases: [
      "Afundo com *base aberta* ou *fechada*, corpo *inclinado* ou *ereto*: qual pega mais *glúteo*?",
      "Fica até o final que eu te mostro a diferença.",
    ],
  },
  {
    ini: 8,
    dur: 9,
    frases: [
      "Aqui, base fechada e corpo ereto.",
      "Esse é o *errado* para o glúteo.",
      "Quem trabalha mais é a *perna da frente*, e o glúteo alonga menos.",
    ],
  },
  {
    ini: 17,
    dur: 12,
    frases: [
      "Agora *base aberta* e *tronco inclinado* para frente, descendo com controle.",
      "O quadril flexiona mais e o *glúteo alonga mais*.",
      "Esse é o *certo*, é essa versão que pega mais glúteo.",
    ],
  },
  {
    ini: 29,
    dur: 12,
    frases: [
      "E não precisa de *uma hora e meia* de treino.",
      "Um afundo bem feito, no lugar certo do seu treino de perna e glúteo, vale mais do que *três exercícios* feitos de qualquer jeito.",
    ],
  },
  {
    ini: 41,
    dur: 9,
    frases: [
      "Para ter barriga, pernas e glúteos definidos, treinando apenas *40 minutos* por dia, comenta *MÉTODO* que eu te mando no direct como funciona.",
    ],
  },
];
const FRASES = BLOCOS.flatMap((b) => {
  const total = b.frases.reduce((s, f) => s + f.replace(/\*/g, "").length, 0);
  let t = b.ini;
  return b.frases.map((f) => {
    const d = (b.dur * f.replace(/\*/g, "").length) / total;
    const r = { texto: f, ini: t, dur: d };
    t += d;
    return r;
  });
});

const Destacado: React.FC<{ texto: string }> = ({ texto }) => (
  <>
    {texto.split("*").map((t, i) => (
      <span key={i} style={{ color: i % 2 ? AMARELO : "#fff" }}>
        {t}
      </span>
    ))}
  </>
);

const Clip: React.FC<{ c: Corte; d: number }> = ({ c, d }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const z = c.zoom ? interpolate(frame, [0, d], c.zoom, { ...clamp }) : 1;
  return (
    <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: "50% 45%" }}>
      <OffthreadVideo src={staticFile(VIDEO)} trimBefore={Math.round(c.de * fps)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};

const Etiqueta: React.FC<{ tipo: Tipo }> = ({ tipo }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame, fps, config: theme.spring.snappy });
  const texto = tipo === "aberto" ? "BASE ABERTA · INCLINADO" : "BASE FECHADA · ERETO";
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 240, display: "flex", justifyContent: "center" }}>
      <div style={{ background: CAIXA, color: "#fff", fontFamily: sans, fontWeight: 800, fontSize: 44, padding: "12px 28px", borderRadius: 40, opacity: p, transform: `scale(${interpolate(p, [0, 1], [0.85, 1])})` }}>
        {texto}
      </div>
    </div>
  );
};

// Destaque do músculo (brilho pulsando) + selo "Errado"/"Certo"
const Destaque: React.FC<{ cor: string; x: number; y: number; w: number; h: number; selo: string; icone: "x" | "v" }> = ({ cor, x, y, w, h, selo, icone }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - 6, fps, config: theme.spring.bouncy });
  const pulso = 0.75 + Math.sin(frame / 6) * 0.25;
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: x - w / 2,
          top: y - h / 2,
          width: w,
          height: h,
          borderRadius: "50%",
          background: `radial-gradient(ellipse at center, ${cor}AA 0%, ${cor}55 45%, transparent 72%)`,
          opacity: p * pulso,
          mixBlendMode: "screen",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: x - w / 2,
          top: y - h / 2,
          width: w,
          height: h,
          borderRadius: "50%",
          border: `5px solid ${cor}`,
          opacity: p * 0.9,
          transform: `scale(${0.9 + pulso * 0.08})`,
        }}
      />
      <div style={{ position: "absolute", left: 0, right: 0, top: 240, display: "flex", justifyContent: "center" }}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 16,
            background: cor,
            color: "#fff",
            fontFamily: sans,
            fontWeight: 800,
            fontSize: 54,
            padding: "14px 34px",
            borderRadius: 22,
            boxShadow: "0 12px 30px rgba(0,0,0,0.35)",
            opacity: p,
            transform: `scale(${interpolate(p, [0, 1], [0.6, 1])})`,
          }}
        >
          <svg width={46} height={46} viewBox="0 0 46 46">
            <circle cx={23} cy={23} r={21} fill="#fff" />
            {icone === "x" ? (
              <path d="M15 15 L31 31 M31 15 L15 31" stroke={cor} strokeWidth={6} strokeLinecap="round" />
            ) : (
              <path d="M13 24 L20 31 L33 16" stroke={cor} strokeWidth={6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
            )}
          </svg>
          {selo}
        </div>
      </div>
    </>
  );
};

const Frase: React.FC<{ texto: string }> = ({ texto }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame, fps, config: theme.spring.smooth });
  const longa = texto.replace(/\*/g, "").length > 95;
  return (
    <div style={{ position: "absolute", left: 70, right: 70, top: 1330, display: "flex", justifyContent: "center" }}>
      <div
        style={{
          opacity: p,
          transform: `translateY(${(1 - p) * 20}px)`,
          background: CAIXA,
          borderRadius: 24,
          padding: "22px 30px",
          maxWidth: 940,
          textAlign: "center",
          fontFamily: sans,
          fontWeight: 800,
          fontSize: longa ? 52 : 60,
          lineHeight: 1.18,
          textWrap: "balance",
        }}
      >
        <Destacado texto={texto} />
      </div>
    </div>
  );
};

const ComentaMetodo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const a = spring({ frame, fps, config: theme.spring.smooth });
  const b = spring({ frame: frame - 6, fps, config: theme.spring.bouncy });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 520, textAlign: "center" }}>
      <div style={{ display: "inline-block", background: CAIXA, color: "#fff", fontFamily: sans, fontWeight: 800, fontSize: 84, padding: "14px 40px", borderRadius: 24, opacity: a, transform: `translateY(${(1 - a) * 30}px)` }}>
        Comenta
      </div>
      <div style={{ marginTop: 16, opacity: b, transform: `scale(${interpolate(b, [0, 1], [0.5, 1]) * (1 + Math.sin(frame / 9) * 0.015)})` }}>
        <span style={{ display: "inline-block", background: AMARELO, color: "#111", fontFamily: sans, fontWeight: 800, fontSize: 150, lineHeight: 1, padding: "18px 50px", borderRadius: 28, boxShadow: "0 18px 40px rgba(0,0,0,0.4)" }}>
          MÉTODO
        </span>
      </div>
    </div>
  );
};

export const AfundoReel: React.FC = () => {
  const { fps } = useVideoConfig();
  const [handle] = useState(() => delayRender("fontes"));
  useEffect(() => {
    fontesProntas.then(() => continueRender(handle));
  }, [handle]);
  const f = (s: number) => Math.round(s * fps);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {CORTES.map((c, i) => {
        const d = f(c.ini + c.dur) - f(c.ini);
        return (
          <Sequence key={i} from={f(c.ini)} durationInFrames={d} layout="none">
            <Clip c={c} d={d} />
            {c.etiqueta ? <Etiqueta tipo={c.tipo} /> : null}
          </Sequence>
        );
      })}

      {/* Bloco 2: perna da frente (quadríceps) em vermelho */}
      <Sequence from={f(8)} durationInFrames={f(9)} layout="none">
        <Destaque cor={VERMELHO} x={285} y={880} w={330} h={230} selo="Errado para o glúteo" icone="x" />
        <Audio src={staticFile("sfx/erro.wav")} volume={0.3} />
      </Sequence>
      {/* Bloco 3: glúteo em verde */}
      <Sequence from={f(17)} durationInFrames={f(12)} layout="none">
        <Destaque cor={VERDE} x={600} y={830} w={290} h={270} selo="Certo para o glúteo" icone="v" />
        <Audio src={staticFile("sfx/ok.wav")} volume={0.3} />
      </Sequence>

      {FRASES.map((fr, i) => (
        <Sequence key={"f" + i} from={f(fr.ini)} durationInFrames={f(fr.ini + fr.dur) - f(fr.ini)} layout="none">
          <Frase texto={fr.texto} />
        </Sequence>
      ))}

      {/* Fechamento */}
      <Sequence from={f(46)} layout="none">
        <ComentaMetodo />
        <Audio src={staticFile("sfx/pop.wav")} volume={0.25} />
      </Sequence>
    </AbsoluteFill>
  );
};
