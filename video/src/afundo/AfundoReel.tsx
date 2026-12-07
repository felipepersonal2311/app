import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  continueRender,
  delayRender,
  Img,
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
export const VERMELHO = "#E8343A";
export const VERDE = "#1FA855";
const CAIXA = "rgba(0,0,0,0.62)";
const sans = theme.fonts.apoio;
const TOPO_LEGENDA = 1385; // abaixo dos pés (y ≈ 1310) e acima da interface do Instagram

export type Congela = {
  img: string;
  cor: string;
  selo: string;
  som: string;
  zoom: { x: number; y: number; escala: number };
  regiao: string; // path SVG (coordenadas do quadro 1080x1920)
};
export type Corte = { ini: number; dur: number; de?: number; congela?: Congela; zoom?: [number, number]; troca?: boolean };

export const ERRADO: Congela = {
  img: "afundo/congela-errado.png",
  cor: VERMELHO,
  selo: "Errado para o glúteo",
  som: "sfx/erro.wav",
  zoom: { x: 330, y: 1100, escala: 1.18 },
  // glúteo + coxa da frente
  regiao: "M 40 965 C 70 905 160 895 300 900 C 400 902 470 915 525 975 C 545 1030 535 1095 470 1115 C 380 1120 300 1090 200 1075 C 120 1065 55 1040 40 965 Z",
};
export const CERTO: Congela = {
  img: "afundo/congela-certo.png",
  cor: VERDE,
  selo: "Certo para o glúteo",
  som: "sfx/ok.wav",
  zoom: { x: 520, y: 1100, escala: 1.18 },
  // glúteo
  regiao: "M 470 885 C 540 860 615 870 650 945 C 670 1010 650 1090 590 1118 C 530 1130 480 1095 462 1030 C 450 975 450 915 470 885 Z",
};

// Cortes e ordem iguais à versão anterior; congelamentos de 1 s no ponto mais baixo do afundo
const CORTES: Corte[] = [
  // Bloco 1 (gancho, 0–8 s): alterna conforme a frase. Cada troca entra na mesma fase do
  // movimento do trecho anterior (mesma altura do tronco e mesma direção), medida quadro a quadro.
  { ini: 0.0, dur: 1.4, de: 33.0 },
  { ini: 1.4, dur: 0.8, de: 15.0, troca: true },
  { ini: 2.2, dur: 1.0, de: 38.17, troca: true },
  { ini: 3.2, dur: 0.6, de: 10.47, troca: true },
  { ini: 3.8, dur: 0.8, de: 11.07 },
  { ini: 4.6, dur: 0.8, de: 35.97, troca: true },
  { ini: 5.4, dur: 1.3, de: 12.63, troca: true },
  { ini: 6.7, dur: 1.3, de: 31.07, troca: true },
  // Bloco 2 (errado, 8–17 s): trecho 8–17 s com congelamento em 11,7 s
  { ini: 8.0, dur: 3.7, de: 8.0 },
  { ini: 11.7, dur: 1.0, congela: ERRADO },
  { ini: 12.7, dur: 4.3, de: 11.7 },
  // Bloco 3 (certo, 17–29 s): trecho 30–41 s com congelamento em 38,3 s
  { ini: 17.0, dur: 8.7, de: 29.6 },
  { ini: 25.7, dur: 1.0, congela: CERTO },
  { ini: 26.7, dur: 2.3, de: 38.3 },
  // Blocos 4 e 5 (29–50 s): continua aberto e inclinado
  { ini: 29.0, dur: 11.0, de: 30.4, zoom: [1.02, 1.05] },
  { ini: 40.0, dur: 10.0, de: 31.0, zoom: [1.0, 1.05] },
];
export const AFUNDO_DURACAO = 50 * 30;

// Legendas: frases curtas, no máximo 2 linhas; tempo proporcional ao tamanho dentro de cada bloco
const BLOCOS: { ini: number; dur: number; frases: string[] }[] = [
  {
    ini: 0,
    dur: 8,
    frases: [
      "Afundo com base *aberta* ou *fechada*,",
      "corpo *inclinado* ou *ereto*:",
      "qual pega mais *glúteo*?",
      "Fica até o final que eu te mostro a *diferença*.",
    ],
  },
  {
    ini: 8,
    dur: 9,
    frases: [
      "Aqui, base *fechada* e corpo ereto.",
      "Esse é o *errado* para o glúteo.",
      "Quem trabalha mais é a *perna* da frente,",
      "e o glúteo *alonga menos*.",
    ],
  },
  {
    ini: 17,
    dur: 12,
    frases: [
      "Agora base *aberta* e tronco *inclinado* para frente,",
      "descendo com *controle*.",
      "O quadril flexiona mais e o glúteo *alonga mais*.",
      "Esse é o *certo*, é essa versão que pega mais glúteo.",
    ],
  },
  {
    ini: 29,
    dur: 12,
    frases: [
      "E não precisa de uma hora e meia de *treino*.",
      "Um afundo *bem feito*, no lugar certo do seu treino de perna e glúteo,",
      "vale mais do que *três exercícios* feitos de qualquer jeito.",
    ],
  },
  {
    // termina em 49 s: o último segundo fica só com "Comenta MÉTODO" grande
    ini: 41,
    dur: 8,
    frases: [
      "Para ter barriga, pernas e glúteos *definidos*,",
      "treinando apenas *40 minutos* por dia,",
      "comenta *MÉTODO* que eu te mando no direct como funciona.",
    ],
  },
];
const FRASES = BLOCOS.flatMap((b) => {
  const tam = (f: string) => f.replace(/\*/g, "").length;
  const total = b.frases.reduce((s, f) => s + tam(f), 0);
  let t = b.ini;
  return b.frases.map((f) => {
    const d = (b.dur * tam(f)) / total;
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

export const Clip: React.FC<{ c: Corte; d: number }> = ({ c, d }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const z = c.zoom ? interpolate(frame, [0, d], c.zoom, { ...clamp }) : 1;
  // troca no gancho: zoom bem rápido (0,2 s) entrando, sem fade
  const zt = c.troca ? interpolate(frame, [0, Math.round(fps * 0.2)], [1.1, 1], { easing: theme.ease.out, ...clamp }) : 1;
  return (
    <AbsoluteFill style={{ transform: `scale(${z * zt})`, transformOrigin: "50% 45%" }}>
      <OffthreadVideo src={staticFile(VIDEO)} trimBefore={Math.round((c.de ?? 0) * fps)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};

// Imagem congelada com zoom leve no quadril/perna e região destacada semitransparente
export const Congelado: React.FC<{ k: Congela; d: number }> = ({ k, d }) => {
  const frame = useCurrentFrame();
  const z = interpolate(frame, [0, 8, d - 6, d], [1, k.zoom.escala, k.zoom.escala, 1], { easing: theme.ease.inOut, ...clamp });
  const a = interpolate(frame, [2, 8, d - 6, d], [0, 1, 1, 0], { ...clamp });
  return (
    <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: `${k.zoom.x}px ${k.zoom.y}px` }}>
      <Img src={staticFile(k.img)} style={{ width: "100%", height: "100%" }} />
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: a }}>
        <defs>
          <filter id="suave" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="14" />
          </filter>
        </defs>
        <path d={k.regiao} fill={k.cor} opacity={0.5} filter="url(#suave)" />
      </svg>
    </AbsoluteFill>
  );
};

export const Selo: React.FC<{ cor: string; texto: string; icone: "x" | "v"; direita?: boolean }> = ({ cor, texto, icone, direita }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame, fps, config: theme.spring.bouncy });
  return (
    <div style={{ position: "absolute", left: 0, right: direita ? 40 : 0, top: 240, display: "flex", justifyContent: direita ? "flex-end" : "center" }}>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 14,
          background: cor,
          color: "#fff",
          fontFamily: sans,
          fontWeight: 800,
          fontSize: 48,
          padding: "12px 30px",
          borderRadius: 20,
          boxShadow: "0 12px 30px rgba(0,0,0,0.35)",
          opacity: p,
          transform: `scale(${interpolate(p, [0, 1], [0.6, 1])})`,
        }}
      >
        <svg width={42} height={42} viewBox="0 0 46 46">
          <circle cx={23} cy={23} r={21} fill="#fff" />
          {icone === "x" ? (
            <path d="M15 15 L31 31 M31 15 L15 31" stroke={cor} strokeWidth={6} strokeLinecap="round" />
          ) : (
            <path d="M13 24 L20 31 L33 16" stroke={cor} strokeWidth={6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
          )}
        </svg>
        {texto}
      </div>
    </div>
  );
};

export const Frase: React.FC<{ texto: string; centroY?: number; estatica?: boolean }> = ({ texto, centroY, estatica }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = estatica ? 1 : spring({ frame, fps, config: theme.spring.smooth });
  const n = texto.replace(/\*/g, "").length;
  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        right: 60,
        top: centroY ?? TOPO_LEGENDA,
        display: "flex",
        justifyContent: "center",
        transform: centroY ? "translateY(-50%)" : undefined,
      }}
    >
      <div
        style={{
          opacity: p,
          transform: `translateY(${(1 - p) * 16}px)`,
          background: CAIXA,
          borderRadius: 18,
          padding: "14px 24px",
          maxWidth: 960,
          textAlign: "center",
          fontFamily: sans,
          fontWeight: 800,
          fontSize: n > 58 ? 40 : 46,
          lineHeight: 1.2,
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
  const b = spring({ frame, fps, config: theme.spring.bouncy });
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", paddingBottom: 300 }}>
      <div style={{ textAlign: "center", opacity: b, transform: `scale(${interpolate(b, [0, 1], [0.6, 1])})` }}>
        <div style={{ display: "inline-block", background: CAIXA, color: "#fff", fontFamily: sans, fontWeight: 800, fontSize: 84, padding: "12px 40px", borderRadius: 24 }}>Comenta</div>
        <div style={{ marginTop: 14 }}>
          <span style={{ display: "inline-block", background: AMARELO, color: "#111", fontFamily: sans, fontWeight: 800, fontSize: 150, lineHeight: 1, padding: "18px 50px", borderRadius: 28, boxShadow: "0 18px 40px rgba(0,0,0,0.4)" }}>
            MÉTODO
          </span>
        </div>
      </div>
    </AbsoluteFill>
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
            {c.congela ? <Congelado k={c.congela} d={d} /> : <Clip c={c} d={d} />}
            {c.congela ? <Audio src={staticFile(c.congela.som)} volume={0.25} /> : null}
          </Sequence>
        );
      })}

      {/* Selos: aparecem no congelamento e ficam até o fim do bloco */}
      <Sequence from={f(11.7)} durationInFrames={f(17) - f(11.7)} layout="none">
        <Selo cor={VERMELHO} texto="Errado para o glúteo" icone="x" />
      </Sequence>
      <Sequence from={f(25.7)} durationInFrames={f(29) - f(25.7)} layout="none">
        <Selo cor={VERDE} texto="Certo para o glúteo" icone="v" />
      </Sequence>

      {FRASES.map((fr, i) => (
        <Sequence key={"f" + i} from={f(fr.ini)} durationInFrames={f(fr.ini + fr.dur) - f(fr.ini)} layout="none">
          <Frase texto={fr.texto} />
        </Sequence>
      ))}

      {/* Último segundo: só "Comenta MÉTODO" grande (sem legenda junto) */}
      <Sequence from={f(49)} layout="none">
        <ComentaMetodo />
        <Audio src={staticFile("sfx/pop.wav")} volume={0.2} />
      </Sequence>
    </AbsoluteFill>
  );
};
