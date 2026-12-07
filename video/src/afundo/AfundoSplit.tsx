import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  continueRender,
  delayRender,
  OffthreadVideo,
  Sequence,
  staticFile,
  useVideoConfig,
} from "remotion";
import { fontesProntas } from "../fontes";
import { CARRO, Carro, CTA_INI, DEMO, LEGENDAS } from "./AfundoFinal";
import { Clip, Congelado, Frase, Selo, VERDE, VERMELHO } from "./AfundoReel";

// Reel 1 — tela dividida até o CTA: demonstração em cima (60%), Felipe no carro embaixo (40%).
// No CTA, só o Felipe no carro em tela cheia (igual à versão anterior).
const ALT_DEMO = 1152; // 60% de 1920
const DEMO_Y = 200; // recorte vertical da demonstração: corpo inteiro + pés com folga
const CARRO_Y = 620; // recorte vertical do carro: rosto no painel de baixo
export const AFUNDO_SPLIT_DURACAO = Math.round(52.18 * 30);

const Painel: React.FC<{ top: number; altura: number; desloc: number; children: React.ReactNode }> = ({ top, altura, desloc, children }) => (
  <div style={{ position: "absolute", left: 0, top, width: 1080, height: altura, overflow: "hidden" }}>
    <div style={{ position: "absolute", left: 0, top: -desloc, width: 1080, height: 1920 }}>{children}</div>
  </div>
);

export const AfundoSplit: React.FC = () => {
  const { fps } = useVideoConfig();
  const [handle] = useState(() => delayRender("fontes"));
  useEffect(() => {
    fontesProntas.then(() => continueRender(handle));
  }, [handle]);
  const f = (s: number) => Math.round(s * fps);
  const ctaF = f(CTA_INI);

  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {/* Parte de cima: demonstração (cortes sincronizados com a fala) */}
      {DEMO.map((c, i) => {
        const d = f(c.ini + c.dur) - f(c.ini);
        return (
          <Sequence key={i} from={f(c.ini)} durationInFrames={d} layout="none">
            <Painel top={0} altura={ALT_DEMO} desloc={DEMO_Y}>
              {c.congela ? <Congelado k={c.congela} d={d} /> : <Clip c={c} d={d} />}
            </Painel>
            {c.congela ? <Audio src={staticFile(c.congela.som)} volume={0.22} /> : null}
          </Sequence>
        );
      })}

      {/* Parte de baixo: Felipe no carro */}
      <Sequence durationInFrames={ctaF} layout="none">
        <Painel top={ALT_DEMO} altura={1920 - ALT_DEMO} desloc={CARRO_Y}>
          <OffthreadVideo src={staticFile(CARRO)} muted style={{ width: 1080, height: 1920 }} />
        </Painel>
        <div style={{ position: "absolute", left: 0, right: 0, top: ALT_DEMO - 2, height: 4, background: "rgba(255,255,255,0.85)" }} />
      </Sequence>

      {/* CTA: só o Felipe no carro em tela cheia, zoom em "comente método" */}
      <Sequence from={ctaF} layout="none">
        <Carro />
      </Sequence>

      {/* Selos no canto direito (não cobrem a cabeça na demonstração) */}
      <Sequence from={f(13.2)} durationInFrames={f(19.84) - f(13.2)} layout="none">
        <Selo cor={VERMELHO} texto="Errado para o glúteo" icone="x" direita />
      </Sequence>
      <Sequence from={f(30.82)} durationInFrames={f(33.6) - f(30.82)} layout="none">
        <Selo cor={VERDE} texto="Certo para o glúteo" icone="v" direita />
      </Sequence>

      {/* Legendas: na divisão enquanto a tela está dividida; no CTA, embaixo como antes */}
      {LEGENDAS.map(([ini, texto], i) => {
        const fim = i + 1 < LEGENDAS.length ? LEGENDAS[i + 1][0] : 52.18;
        return (
          <Sequence key={"l" + i} from={f(ini)} durationInFrames={f(fim) - f(ini)} layout="none">
            <Frase texto={texto} centroY={ini < CTA_INI ? ALT_DEMO : undefined} />
          </Sequence>
        );
      })}

      <Audio src={staticFile(CARRO)} />
    </AbsoluteFill>
  );
};
