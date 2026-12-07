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
import { CERTO, Clip, Congelado, Corte, ERRADO, Frase, Selo, VERDE, VERMELHO } from "./AfundoReel";

// Reel 1 — versão final com a narração real do Felipe (gravada no carro).
// Legendas = fala transcrita palavra por palavra (só pontuação ajustada).
// Cortes do afundo seguem o sentido da fala; no CTA aparece só o Felipe no carro.
export const CARRO = "brutos/afundo-carro.mp4";
export const AFUNDO_FINAL_DURACAO = Math.round(52.18 * 30);

// Demonstração (tempos em segundos no vídeo final). Trocas entre aberto e fechado entram
// na mesma fase do movimento (medida quadro a quadro); emendas do mesmo tipo: em cima com em cima.
export const DEMO: (Corte & { tipo?: "aberto" | "fechado" })[] = [
  // Gancho
  { ini: 0.0, dur: 1.66, de: 31.6 }, // "Afundo com base aberta"
  { ini: 1.66, dur: 1.86, de: 14.0, troca: true }, // "ou fechada"
  { ini: 3.52, dur: 1.0, de: 38.6, troca: true }, // "corpo inclinado"
  { ini: 4.52, dur: 1.12, de: 12.6, troca: true }, // "ou ereto"
  { ini: 5.64, dur: 1.36, de: 33.53, troca: true }, // "qual pega mais glúteo?"
  { ini: 7.0, dur: 1.56, de: 10.4, troca: true }, // "Fica até o final desse vídeo que eu te mostro"
  { ini: 8.56, dur: 1.72, de: 36.07, troca: true }, // "a diferença."
  // Errado: fechado e ereto, chega no ponto mais baixo e congela em "errado"
  { ini: 10.28, dur: 2.92, de: 8.81, troca: true },
  { ini: 13.2, dur: 1.2, congela: ERRADO },
  { ini: 14.4, dur: 3.2, de: 11.73 },
  { ini: 17.6, dur: 2.24, de: 10.63 },
  // Certo: aberto e inclinado, chega no ponto mais baixo e congela em "certo"
  { ini: 19.84, dur: 7.0, de: 29.87, troca: true },
  { ini: 26.84, dur: 3.98, de: 34.45 },
  { ini: 30.82, dur: 1.18, congela: CERTO },
  // Treino curto: continua aberto e inclinado
  { ini: 32.0, dur: 2.5, de: 38.43 },
  { ini: 34.5, dur: 9.96, de: 30.97 },
  { ini: 44.46, dur: 0.52, de: 33.4 },
];
export const CTA_INI = 44.98; // "E para barriga, pernas e glúteos definidos…"
export const COMENTE = 49.34; // "comente método"

// Legendas com as palavras reais, na ordem falada (início = 1ª palavra de cada frase)
export const LEGENDAS: [number, string][] = [
  [0.08, "Afundo com base *aberta* ou *fechada*,"],
  [3.52, "corpo *inclinado* ou *ereto*,"],
  [5.64, "qual pega mais *glúteo*?"],
  [7.0, "Fica até o final desse vídeo"],
  [7.88, "que eu te mostro a *diferença*."],
  [10.28, "Aqui, com base *fechada* e corpo ereto,"],
  [13.06, "esse é o *errado* para os glúteos."],
  [14.78, "Quem trabalha mais é a *perna* da frente,"],
  [17.12, "o glúteo, ele *alonga menos* nessa posição."],
  [19.84, "Agora, com base *aberta*"],
  [21.58, "e tronco levemente *inclinado* à frente,"],
  [24.88, "descendo com *controle*,"],
  [26.2, "o quadril *flexiona mais*"],
  [28.08, "e o glúteo *alonga mais*."],
  [30.22, "Esse é o *certo*,"],
  [30.8, "e essa é a versão que pega *muito mais* glúteo."],
  [33.6, "Ah, e não precisa de uma hora e meia de *treino*."],
  [37.04, "Um afundo *bem feito*, no lugar certo"],
  [38.78, "do seu treino de perna e glúteo,"],
  [41.04, "vale mais do que *três exercícios*"],
  [42.92, "feitos de qualquer forma."],
  [44.98, "E para barriga, pernas e glúteos *definidos*,"],
  [47.18, "treinando apenas *40 minutos* por dia,"],
  [49.34, "comente *MÉTODO* que eu te mando no direct como funciona."],
];

// Felipe no carro em tela cheia: zoom leve e zoom mais forte em "comente método"
export const Carro: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps + CTA_INI;
  const leve = interpolate(t, [CTA_INI, COMENTE], [1.0, 1.06], { ...clamp });
  const forte = interpolate(t, [COMENTE - 0.05, COMENTE + 0.25, 52.18], [0, 0.18, 0.22], { easing: theme.ease.out, ...clamp });
  return (
    <AbsoluteFill style={{ transform: `scale(${leve + forte})`, transformOrigin: "700px 1100px" }}>
      <OffthreadVideo src={staticFile(CARRO)} trimBefore={Math.round(CTA_INI * fps)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};

export const AfundoFinal: React.FC = () => {
  const { fps } = useVideoConfig();
  const [handle] = useState(() => delayRender("fontes"));
  useEffect(() => {
    fontesProntas.then(() => continueRender(handle));
  }, [handle]);
  const f = (s: number) => Math.round(s * fps);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {DEMO.map((c, i) => {
        const d = f(c.ini + c.dur) - f(c.ini);
        return (
          <Sequence key={i} from={f(c.ini)} durationInFrames={d} layout="none">
            {c.congela ? <Congelado k={c.congela} d={d} /> : <Clip c={c} d={d} />}
            {c.congela ? <Audio src={staticFile(c.congela.som)} volume={0.22} /> : null}
          </Sequence>
        );
      })}
      <Sequence from={f(CTA_INI)} layout="none">
        <Carro />
      </Sequence>

      {/* Selos */}
      <Sequence from={f(13.2)} durationInFrames={f(19.84) - f(13.2)} layout="none">
        <Selo cor={VERMELHO} texto="Errado para o glúteo" icone="x" />
      </Sequence>
      <Sequence from={f(30.82)} durationInFrames={f(33.6) - f(30.82)} layout="none">
        <Selo cor={VERDE} texto="Certo para o glúteo" icone="v" />
      </Sequence>

      {/* Legendas */}
      {LEGENDAS.map(([ini, texto], i) => {
        const fim = i + 1 < LEGENDAS.length ? LEGENDAS[i + 1][0] : 52.18;
        return (
          <Sequence key={"l" + i} from={f(ini)} durationInFrames={f(fim) - f(ini)} layout="none">
            <Frase texto={texto} />
          </Sequence>
        );
      })}

      {/* Narração */}
      <Audio src={staticFile(CARRO)} />
    </AbsoluteFill>
  );
};
