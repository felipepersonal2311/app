import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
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

// Treino em vídeo com legenda para você ler e gravar a narração depois.
// Cada trecho: um exercício, com nome, séries, descanso e a frase a ser lida.
// Sem tratamento de cor e sem o áudio original (a narração entra por cima).
export type Trecho = {
  video: string; // em public/
  de: number; // segundo do vídeo original onde começa
  dur: number; // segundos na tela
  legenda: string; // *asteriscos* = amarelo
  numero?: number;
  nome?: string;
  series?: string;
  descanso?: string; // ex.: "Descanso 1:30" ou "Sem descanso entre os dois"
  biset?: boolean;
  titulo?: boolean; // abertura com título grande
  resumo?: boolean; // fechamento com o resumo do treino
};
export type TreinoProps = {
  titulo: string;
  subtitulo: string;
  trechos: Trecho[];
  resumo: { nome: string; series: string; descanso: string }[];
};

const AMARELO = "#FFD400";
const CAIXA = "rgba(0,0,0,0.66)";
const sans = theme.fonts.apoio;

const Destacado: React.FC<{ texto: string }> = ({ texto }) => (
  <>
    {texto.split("*").map((t, i) => (
      <span key={i} style={{ color: i % 2 ? AMARELO : "#fff" }}>
        {t}
      </span>
    ))}
  </>
);

const Relogio: React.FC = () => (
  <svg width={30} height={30} viewBox="0 0 30 30" style={{ marginRight: 10, flexShrink: 0 }}>
    <circle cx={15} cy={15} r={12} stroke="#fff" strokeWidth={3.5} fill="none" />
    <path d="M15 8 V15 L20 18" stroke="#fff" strokeWidth={3.5} fill="none" strokeLinecap="round" />
  </svg>
);

const Chip: React.FC<{ children: React.ReactNode; amarelo?: boolean }> = ({ children, amarelo }) => (
  <div
    style={{
      display: "flex",
      alignItems: "center",
      background: amarelo ? AMARELO : CAIXA,
      color: amarelo ? "#111" : "#fff",
      fontFamily: sans,
      fontWeight: 800,
      fontSize: 34,
      padding: "10px 20px",
      borderRadius: 40,
      whiteSpace: "nowrap",
    }}
  >
    {children}
  </div>
);

const Cabecalho: React.FC<{ t: Trecho }> = ({ t }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = (d: number) => spring({ frame: frame - d, fps, config: theme.spring.snappy });
  return (
    <div style={{ position: "absolute", left: 70, right: 70, top: 250, display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 14 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 16, opacity: p(0), transform: `translateX(${(1 - p(0)) * -60}px)` }}>
        {t.biset ? <Chip amarelo>BI-SET</Chip> : null}
        <div style={{ display: "flex", alignItems: "center", gap: 16, background: CAIXA, borderRadius: 20, padding: "12px 24px 12px 14px" }}>
          <div style={{ width: 56, height: 56, borderRadius: "50%", background: AMARELO, color: "#111", fontFamily: sans, fontWeight: 800, fontSize: 34, display: "flex", alignItems: "center", justifyContent: "center" }}>
            {t.numero}
          </div>
          <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 46, color: "#fff", whiteSpace: "nowrap" }}>{t.nome}</div>
        </div>
      </div>
      <div style={{ display: "flex", gap: 12, opacity: p(5), transform: `translateX(${(1 - p(5)) * -60}px)` }}>
        {t.series ? <Chip>{t.series}</Chip> : null}
        {t.descanso ? (
          <Chip>
            <Relogio />
            {t.descanso}
          </Chip>
        ) : null}
      </div>
    </div>
  );
};

const Legenda: React.FC<{ texto: string; top: number }> = ({ texto, top }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - 2, fps, config: theme.spring.smooth });
  return (
    <div style={{ position: "absolute", left: 80, right: 80, top, display: "flex", justifyContent: "center" }}>
      <div
        style={{
          opacity: p,
          transform: `translateY(${(1 - p) * 24}px)`,
          background: CAIXA,
          borderRadius: 22,
          padding: "20px 30px",
          maxWidth: 920,
          textAlign: "center",
          fontFamily: sans,
          fontWeight: 800,
          fontSize: 54,
          lineHeight: 1.18,
          textWrap: "balance",
        }}
      >
        <Destacado texto={texto} />
      </div>
    </div>
  );
};

const Titulo: React.FC<{ titulo: string; subtitulo: string }> = ({ titulo, subtitulo }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const a = spring({ frame, fps, config: theme.spring.smooth });
  const b = spring({ frame: frame - 6, fps, config: theme.spring.bouncy });
  return (
    <div style={{ position: "absolute", left: 70, right: 70, top: 260, textAlign: "center" }}>
      <div style={{ display: "inline-block", background: CAIXA, borderRadius: 24, padding: "22px 34px", opacity: a, transform: `translateY(${(1 - a) * 30}px)` }}>
        <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 66, lineHeight: 1.1, color: "#fff" }}>
          <Destacado texto={titulo} />
        </div>
      </div>
      <div style={{ marginTop: 18, opacity: b, transform: `scale(${interpolate(b, [0, 1], [0.6, 1])})` }}>
        <span style={{ display: "inline-block", background: AMARELO, color: "#111", fontFamily: sans, fontWeight: 800, fontSize: 70, padding: "8px 34px", borderRadius: 18 }}>
          {subtitulo}
        </span>
      </div>
    </div>
  );
};

const Resumo: React.FC<{ itens: TreinoProps["resumo"]; titulo: string }> = ({ itens, titulo }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const fundo = interpolate(frame, [0, 10], [0, 0.55], { ...clamp });
  return (
    <>
      <AbsoluteFill style={{ background: `rgba(0,0,0,${fundo})` }} />
      <div style={{ position: "absolute", left: 60, right: 60, top: 240 }}>
        <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 50, color: "#fff", textAlign: "center", marginBottom: 20 }}>
          <Destacado texto={titulo} />
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {itens.map((it, i) => {
            const p = spring({ frame: frame - 4 - i * 4, fps, config: theme.spring.snappy });
            return (
              <div
                key={it.nome}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 16,
                  background: "rgba(0,0,0,0.72)",
                  borderLeft: `8px solid ${AMARELO}`,
                  borderRadius: 16,
                  padding: "14px 20px",
                  opacity: p,
                  transform: `translateX(${(1 - p) * 80}px)`,
                }}
              >
                <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 34, color: "#fff", flex: 1 }}>{it.nome}</div>
                <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 32, color: AMARELO, whiteSpace: "nowrap" }}>{it.series}</div>
                <div style={{ fontFamily: sans, fontWeight: 800, fontSize: 28, color: "#ddd", whiteSpace: "nowrap", width: 120, textAlign: "right" }}>{it.descanso}</div>
              </div>
            );
          })}
        </div>
      </div>
    </>
  );
};

export const treinoDuracao = (p: TreinoProps) => Math.round(p.trechos.reduce((s, t) => s + t.dur, 0) * 30);

export const TreinoLegenda: React.FC<TreinoProps> = (p) => {
  const { fps } = useVideoConfig();
  const [handle] = useState(() => delayRender("fontes"));
  useEffect(() => {
    fontesProntas.then(() => continueRender(handle));
  }, [handle]);
  let cursor = 0;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {p.trechos.map((t, i) => {
        const from = Math.round(cursor * fps);
        const d = Math.round(t.dur * fps);
        cursor += t.dur;
        return (
          <Sequence key={i} from={from} durationInFrames={d} layout="none">
            <Clip t={t} d={d} />
            {t.titulo ? <Titulo titulo={p.titulo} subtitulo={p.subtitulo} /> : null}
            {t.nome ? <Cabecalho t={t} /> : null}
            {t.resumo ? <Resumo itens={p.resumo} titulo={p.titulo} /> : null}
            <Legenda texto={t.legenda} top={t.resumo ? 1330 : 1400} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

// Vídeo do trecho com aproximação lenta (dá ritmo sem efeito exagerado)
const Clip: React.FC<{ t: Trecho; d: number }> = ({ t, d }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const z = interpolate(frame, [0, d], [1, 1.06], { ...clamp });
  return (
    <AbsoluteFill style={{ transform: `scale(${z})` }}>
      <OffthreadVideo src={staticFile(t.video)} trimBefore={Math.round(t.de * fps)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};
