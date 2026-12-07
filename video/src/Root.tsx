import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import exemplo from "../projetos/exemplo.json";
import { Explicativo } from "./explicativo/Explicativo";
import { T } from "./explicativo/roteiro";
import cafe from "../projetos/cafe-energetico.json";
import treinoMes from "../projetos/treino-todo-mes.json";
import reactFalha from "../projetos/react-falha.json";
import { ReactVideo, type ReactProps } from "./react/React";
import reactFoto from "../projetos/react-falha-foto.json";
import { ReactFoto, type ReactFotoProps } from "./react/ReactFoto";
import { KA_DURACAO, KaFitness } from "./ka/KaFitness";
import { KA_DIALOGO_DURACAO, KaDialogo } from "./ka/KaDialogo";
import { BF_DURACAO, BlackFelipe } from "./bf/BlackFelipe";
import treinoPeito from "../projetos/treino-peito.json";
import { TreinoLegenda, treinoDuracao, type TreinoProps } from "./treino/TreinoLegenda";
import { AFUNDO_DURACAO, AfundoReel } from "./afundo/AfundoReel";
import { AFUNDO_FINAL_DURACAO, AfundoFinal } from "./afundo/AfundoFinal";
import { AFUNDO_SPLIT_DURACAO, AfundoSplit } from "./afundo/AfundoSplit";
import { AFUNDO_V3_DURACAO, AfundoV3 } from "./afundo/AfundoV3";
import { Educativo, type EducativoProps } from "./educativo/Educativo";
import { TextoSobreVideo, type TextoSobreVideoProps } from "./texto/TextoSobreVideo";
import { Molde } from "./Molde";
import { linhaDoTempo, type Projeto } from "./tipos";

// Duração e fps vêm do próprio projeto (preenchidos pelo scripts/preparar.py).
const metadados: CalculateMetadataFunction<Projeto> = ({ props }) => ({
  durationInFrames: Math.max(1, Math.round(linhaDoTempo(props).duracaoFinal * props.fps)),
  fps: props.fps,
});

export const Root: React.FC = () => (
  <>
  <Composition
    id="Reel"
    component={Molde}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={exemplo as Projeto}
    calculateMetadata={metadados}
  />
  <Composition
    id="Explicativo"
    component={Explicativo}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={Math.ceil(T.fim * 30)}
  />
  <Composition
    id="TextoSobreVideo"
    component={TextoSobreVideo}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={150}
    defaultProps={cafe as TextoSobreVideoProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.duracao * 30) })}
  />
  <Composition
    id="Educativo"
    component={Educativo}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={treinoMes as EducativoProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.duracao * props.fps), fps: props.fps })}
  />
  <Composition
    id="React"
    component={ReactVideo}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={reactFalha as ReactProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.duracao * 30) })}
  />
  <Composition
    id="ReactFoto"
    component={ReactFoto}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={reactFoto as ReactFotoProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.duracao * 30) })}
  />
  <Composition id="KaFitness" component={KaFitness} width={1080} height={1920} fps={30} durationInFrames={KA_DURACAO} />
  <Composition id="KaDialogo" component={KaDialogo} width={1080} height={1920} fps={30} durationInFrames={KA_DIALOGO_DURACAO} />
  <Composition id="BlackFelipe" component={BlackFelipe} width={1080} height={1920} fps={30} durationInFrames={BF_DURACAO} />
  <Composition
    id="TreinoLegenda"
    component={TreinoLegenda}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={treinoPeito as TreinoProps}
    calculateMetadata={({ props }) => ({ durationInFrames: treinoDuracao(props) })}
  />
  <Composition id="AfundoReel" component={AfundoReel} width={1080} height={1920} fps={30} durationInFrames={AFUNDO_DURACAO} />
  <Composition id="AfundoFinal" component={AfundoFinal} width={1080} height={1920} fps={30} durationInFrames={AFUNDO_FINAL_DURACAO} />
  <Composition id="AfundoSplit" component={AfundoSplit} width={1080} height={1920} fps={30} durationInFrames={AFUNDO_SPLIT_DURACAO} />
  <Composition id="AfundoV3" component={AfundoV3} width={1080} height={1920} fps={30} durationInFrames={AFUNDO_V3_DURACAO} />
  </>
);
