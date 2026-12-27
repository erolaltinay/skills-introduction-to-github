import React from "react";
import { Composition } from "remotion";
import { Puzzle, Reto, timeline } from "./Reto";
import { Leccion, LeccionT } from "./Leccion";
import ejemplo from "../public/puzzles/reto_001.json";
import leccion1 from "../public/lecciones/leccion_01.json";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="Reto"
        component={Reto}
        durationInFrames={timeline(ejemplo as unknown as Puzzle).total}
        calculateMetadata={({ props }) => ({ durationInFrames: timeline(props).total })}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={ejemplo as unknown as Puzzle}
      />
      <Composition
        id="Leccion"
        component={Leccion}
        durationInFrames={(leccion1 as unknown as LeccionT).total}
        calculateMetadata={({ props }) => ({ durationInFrames: props.total })}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={leccion1 as unknown as LeccionT}
      />
    </>
  );
};
