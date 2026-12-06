import React from 'react';
import {CalculateMetadataFunction, Composition} from 'remotion';
import {Film, FilmProps} from './Film';

// durée de la composition = durée du film (props.duree, 10-15 s)
const meta: CalculateMetadataFunction<FilmProps> = ({props}) => ({durationInFrames: Math.round((props.duree ?? 12) * 30)});

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Vertical" component={Film} calculateMetadata={meta} durationInFrames={360} fps={30} width={1080} height={1920} defaultProps={{format: 'v' as const}} />
    <Composition id="Horizontal" component={Film} calculateMetadata={meta} durationInFrames={360} fps={30} width={1920} height={1080} defaultProps={{format: 'h' as const}} />
    <Composition id="Carre" component={Film} calculateMetadata={meta} durationInFrames={360} fps={30} width={1080} height={1080} defaultProps={{format: 'c' as const}} />
    {(['h', 'v', 'c'] as const).map((f) => (
      <Composition key={f} id={`Surcouche-${f}`} component={Film} calculateMetadata={meta} durationInFrames={360} fps={30}
        width={f === 'h' ? 1920 : 1080} height={f === 'v' ? 1920 : 1080} defaultProps={{format: f, overlay: true}} />
    ))}
  </>
);
