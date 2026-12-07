import React from 'react';
import { Composition, Still } from 'remotion';
import { TradeSentinelPromo } from './TradeSentinelPromo';
import { ThumbnailStill } from './components/ThumbnailStill';
import { FPS, TOTAL_DURATION_FRAMES } from './theme';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="TradeSentinelPromo"
        component={TradeSentinelPromo}
        durationInFrames={TOTAL_DURATION_FRAMES}
        fps={FPS}
        width={1920}
        height={1080}
        defaultProps={{ orientation: 'landscape' as const }}
      />
      <Composition
        id="TradeSentinelPromoVertical"
        component={TradeSentinelPromo}
        durationInFrames={TOTAL_DURATION_FRAMES}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={{ orientation: 'vertical' as const }}
      />
      <Still
        id="TradeSentinelThumbnail"
        component={ThumbnailStill}
        width={1920}
        height={1080}
      />
    </>
  );
};
