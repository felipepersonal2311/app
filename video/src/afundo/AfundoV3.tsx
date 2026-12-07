import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  continueRender,
  delayRender,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { fontesProntas } from "../fontes";
import { clamp, theme } from "../theme";
import { CARRO, COMENTE, DEMO, LEGENDAS } from "./AfundoFinal";
import { Clip, Congelado, Frase, Selo, VERDE, VERMELHO } from "./AfundoReel";

// Reel 1 — v3: 0–9 s tela dividida; 9–33 s só o afundo em tela cheia;
// 33 s até o fim só o Felipe no carro em tela cheia, com cortes de zoom a cada frase.
const SPLIT_FIM = 9;
const CARRO_INI = 33;
const FIM = 52.18;
const ALT_DEMO = 1152;
const DEMO_Y = 200;
const CARRO_Y = 620;
export const AFUNDO_V3_DURACAO = Math.round(FIM * 30);

// Enquadramentos do carro: muda a cada frase (corte seco com zoom), forte em "comente MÉTODO"
const ZOOMS: [number, number][] = [
  [33.0, 1.0],
  [37.04, 1.12],
  [38.78, 1.05],
  [41.04, 1.15],
  [42.92, 1.06],
  [44.98, 1.0],
  [47.18, 1.1],
  [COMENTE, 1.28],
];

const Painel: React.FC<{ top: number; altura: number; desloc: number; children: React.ReactNode }> = ({ top, altura, desloc, children }) => (
  <div style={{ position: "absolute", left: 0, top, width: 1080, height: altura, overflow: "hidden" }}>
    <div style={{ position: "absolute", left: 0, top: -desloc, width: 1080, height: 1920 }}>{children}</div>
  </div>
);

// Escolhe o layout pelo tempo absoluto: painel de cima até 9 s, tela cheia depois
const Layout: React.FC<{ inicio: number; children: React.ReactNode }> = ({ inicio, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (frame + inicio < Math.round(SPLIT_FIM * fps)) {
    return (
      <Painel top={0} altura={ALT_DEMO} desloc={DEMO_Y}>
        {children}
      </Painel>
    );
  }
  return <AbsoluteFill>{children}</AbsoluteFill>;
};

const CarroCheio: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps + CARRO_INI;
  let i = 0;
  while (i + 1 < ZOOMS.length && t >= ZOOMS[i + 1][0]) i++;
  const [ini, alvo] = ZOOMS[i];
  const antes = i > 0 ? ZOOMS[i - 1][1] : alvo;
  // corte rápido (0,15 s) para o novo enquadramento + deriva leve dentro da frase
  const salto = interpolate(t, [ini, ini + 0.15], [antes, alvo], { easing: theme.ease.out, ...clamp });
  const fimFrase = i + 1 < ZOOMS.length ? ZOOMS[i + 1][0] : FIM;
  const deriva = interpolate(t, [ini, fimFrase], [0, 0.03], { ...clamp });
  return (
    <AbsoluteFill style={{ transform: `scale(${salto + deriva})`, transformOrigin: "690px 820px" }}>
      <OffthreadVideo src={staticFile(CARRO)} trimBefore={Math.round(CARRO_INI * fps)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};

export const AfundoV3: React.FC = () => {
  const { fps } = useVideoConfig();
  const [handle] = useState(() => delayRender("fontes"));
  useEffect(() => {
    fontesProntas.then(() => continueRender(handle));
  }, [handle]);
  const f = (s: number) => Math.round(s * fps);

  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {/* Demonstração até 33 s: no painel de cima até 9 s, depois em tela cheia */}
      {DEMO.filter((c) => c.ini < CARRO_INI).map((c, i) => {
        const d = f(Math.min(c.ini + c.dur, CARRO_INI)) - f(c.ini);
        return (
          <Sequence key={i} from={f(c.ini)} durationInFrames={d} layout="none">
            <Layout inicio={f(c.ini)}>
              {c.congela ? <Congelado k={c.congela} d={f(c.ini + c.dur) - f(c.ini)} /> : <Clip c={c} d={d} />}
            </Layout>
            {c.congela ? <Audio src={staticFile(c.congela.som)} volume={0.22} /> : null}
          </Sequence>
        );
      })}

      {/* Felipe no carro: painel de baixo até 9 s */}
      <Sequence durationInFrames={f(SPLIT_FIM)} layout="none">
        <Painel top={ALT_DEMO} altura={1920 - ALT_DEMO} desloc={CARRO_Y}>
          <OffthreadVideo src={staticFile(CARRO)} muted style={{ width: 1080, height: 1920 }} />
        </Painel>
        <div style={{ position: "absolute", left: 0, right: 0, top: ALT_DEMO - 2, height: 4, background: "rgba(255,255,255,0.85)" }} />
      </Sequence>

      {/* Felipe no carro em tela cheia a partir de 33 s */}
      <Sequence from={f(CARRO_INI)} layout="none">
        <CarroCheio />
      </Sequence>

      <Sequence from={f(13.2)} durationInFrames={f(19.84) - f(13.2)} layout="none">
        <Selo cor={VERMELHO} texto="Errado para o glúteo" icone="x" />
      </Sequence>
      <Sequence from={f(30.82)} durationInFrames={f(CARRO_INI) - f(30.82)} layout="none">
        <Selo cor={VERDE} texto="Certo para o glúteo" icone="v" />
      </Sequence>

      {/* Legendas: na divisão até 9 s; depois embaixo. Se uma frase atravessa os 9 s, ela continua sem reanimar */}
      {LEGENDAS.map(([ini, texto], i) => {
        const fim = i + 1 < LEGENDAS.length ? LEGENDAS[i + 1][0] : FIM;
        if (ini < SPLIT_FIM && fim > SPLIT_FIM) {
          return (
            <React.Fragment key={"l" + i}>
              <Sequence from={f(ini)} durationInFrames={f(SPLIT_FIM) - f(ini)} layout="none">
                <Frase texto={texto} centroY={ALT_DEMO} />
              </Sequence>
              <Sequence from={f(SPLIT_FIM)} durationInFrames={f(fim) - f(SPLIT_FIM)} layout="none">
                <Frase texto={texto} estatica />
              </Sequence>
            </React.Fragment>
          );
        }
        return (
          <Sequence key={"l" + i} from={f(ini)} durationInFrames={f(fim) - f(ini)} layout="none">
            <Frase texto={texto} centroY={ini < SPLIT_FIM ? ALT_DEMO : undefined} />
          </Sequence>
        );
      })}

      <Audio src={staticFile(CARRO)} />
    </AbsoluteFill>
  );
};
