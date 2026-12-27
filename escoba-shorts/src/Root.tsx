import React from "react";
import { Composition } from "remotion";
import { Puzzle, Reto, T } from "./Reto";
import ejemplo from "../public/puzzles/reto_001.json";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Reto"
      component={Reto}
      durationInFrames={T.total}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={ejemplo as unknown as Puzzle}
    />
  );
};
