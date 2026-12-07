import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {
  SceneFinalReveal,
  SceneHiddenRisks,
  SceneProblem,
  SceneProductReveal,
} from './components/BrandScenes';
import { SceneAIDetection, SceneInvestigation } from './components/AppShowcaseScenes';
import { COLORS, SCENES, TOTAL_DURATION_FRAMES } from './theme';

export type PromoProps = Record<string, unknown> & {
  orientation?: 'landscape' | 'vertical';
};

export const TradeSentinelPromo: React.FC<PromoProps> = ({
  orientation = 'landscape',
}) => {
  const frame = useCurrentFrame();
  const { width } = useVideoConfig();
  const isVertical = orientation === 'vertical' || width < 1200;

  const progressPct = Math.min(
    100,
    Math.max(0, (frame / (TOTAL_DURATION_FRAMES - 1)) * 100),
  );

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bgDeep }}>
      <Audio src={staticFile('audio/master_mix.wav')} />

      <Sequence
        from={SCENES.problem.from}
        durationInFrames={SCENES.problem.durationInFrames}
      >
        <SceneProblem isVertical={isVertical} />
      </Sequence>

      <Sequence
        from={SCENES.hiddenRisks.from}
        durationInFrames={SCENES.hiddenRisks.durationInFrames}
      >
        <SceneHiddenRisks isVertical={isVertical} />
      </Sequence>

      <Sequence
        from={SCENES.reveal.from}
        durationInFrames={SCENES.reveal.durationInFrames}
      >
        <SceneProductReveal isVertical={isVertical} />
      </Sequence>

      <Sequence
        from={SCENES.detection.from}
        durationInFrames={SCENES.detection.durationInFrames}
      >
        <SceneAIDetection isVertical={isVertical} />
      </Sequence>

      <Sequence
        from={SCENES.investigation.from}
        durationInFrames={SCENES.investigation.durationInFrames}
      >
        <SceneInvestigation isVertical={isVertical} />
      </Sequence>

      <Sequence
        from={SCENES.closing.from}
        durationInFrames={SCENES.closing.durationInFrames}
      >
        <SceneFinalReveal isVertical={isVertical} />
      </Sequence>

      {/* Subtle Signal Orange timeline rail at top edge */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: 4,
          backgroundColor: 'rgba(36, 51, 75, 0.45)',
        }}
      >
        <div
          style={{
            width: `${progressPct}%`,
            height: '100%',
            background: `linear-gradient(90deg, ${COLORS.orangeDeep}, ${COLORS.orangeBright})`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
