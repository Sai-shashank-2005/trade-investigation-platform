import React from 'react';
import {
  AbsoluteFill,
  OffthreadVideo,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { AtmosphericBackdrop } from './BrandScenes';
import { ApertureMark } from './ApertureMark';
import { COLORS, FONT_MONO, FONT_SANS } from '../theme';

interface ShowcaseSceneProps {
  isVertical: boolean;
}

const ProductWindowFrame: React.FC<{
  videoSrc: string;
  playbackRate: number;
  urlLabel: string;
  isVertical: boolean;
  frameDuration: number;
}> = ({ videoSrc, playbackRate, urlLabel, isVertical, frameDuration }) => {
  const frame = useCurrentFrame();

  const scale = interpolate(frame, [0, frameDuration], [1.0, 1.028], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const boxWidth = isVertical ? 996 : 1540;
  const videoHeight = Math.round((boxWidth * 9) / 16);

  return (
    <div
      style={{
        width: boxWidth,
        borderRadius: 16,
        overflow: 'hidden',
        backgroundColor: COLORS.bgSurface,
        border: `1.5px solid ${COLORS.borderStrong}`,
        boxShadow:
          '0 32px 90px rgba(0, 0, 0, 0.72), 0 0 0 1px rgba(249, 115, 22, 0.16)',
      }}
    >
      {/* Clean dark browser top bar */}
      <div
        style={{
          height: 38,
          backgroundColor: '#0E1624',
          borderBottom: `1px solid ${COLORS.borderSubtle}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 16px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span
            style={{
              width: 10,
              height: 10,
              borderRadius: '50%',
              backgroundColor: '#475569',
            }}
          />
          <span
            style={{
              width: 10,
              height: 10,
              borderRadius: '50%',
              backgroundColor: '#475569',
            }}
          />
          <span
            style={{
              width: 10,
              height: 10,
              borderRadius: '50%',
              backgroundColor: COLORS.orange,
            }}
          />
        </div>
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 13,
            color: COLORS.inkSecondary,
            letterSpacing: '0.02em',
          }}
        >
          {urlLabel}
        </div>
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 12,
            color: COLORS.emerald,
            fontWeight: 700,
          }}
        >
          LIVE CAPTURE
        </div>
      </div>

      {/* Real recorded 1080p application stream */}
      <div
        style={{
          width: boxWidth,
          height: videoHeight,
          overflow: 'hidden',
          backgroundColor: COLORS.bgDeep,
        }}
      >
        <OffthreadVideo
          src={staticFile(videoSrc)}
          playbackRate={playbackRate}
          muted
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            transform: `scale(${scale})`,
            transformOrigin: 'center center',
          }}
        />
      </div>
    </div>
  );
};

export const SceneAIDetection: React.FC<ShowcaseSceneProps> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const opacity = interpolate(frame, [0, 12, 228, 240], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const headerSpring = spring({
    frame: Math.max(0, frame - 4),
    fps,
    config: { damping: 20, stiffness: 95 },
  });

  const tags = [
    '61,423 Production Trades',
    'Offline Isolation Forest',
    '8 Policy D4 Rules',
    'Stateless Hybrid Scoring',
  ];

  return (
    <AbsoluteFill style={{ opacity }}>
      <AtmosphericBackdrop orangeGlowOpacity={0.14} blueGlowOpacity={0.18} />

      <AbsoluteFill
        style={{
          boxSizing: 'border-box',
          padding: isVertical ? '120px 42px' : '38px 72px 72px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: isVertical ? 'center' : 'flex-start',
          gap: isVertical ? 48 : 18,
        }}
      >
        {/* Top editorial bar */}
        <div
          style={{
            width: isVertical ? 996 : 1540,
            display: 'flex',
            flexDirection: isVertical ? 'column' : 'row',
            alignItems: isVertical ? 'flex-start' : 'flex-end',
            justifyContent: 'space-between',
            gap: 12,
            transform: `translateY(${interpolate(headerSpring, [0, 1], [18, 0])}px)`,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <ApertureMark size={40} progress={1} pulse={0.4} idSuffix="det" />
            <div>
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 13,
                  letterSpacing: '0.18em',
                  color: COLORS.orangeBright,
                  fontWeight: 700,
                }}
              >
                01 · INGESTION & ML SCORING
              </div>
              <h2
                style={{
                  fontFamily: FONT_SANS,
                  fontSize: isVertical ? 40 : 34,
                  fontWeight: 700,
                  color: COLORS.inkPrimary,
                  margin: 0,
                  letterSpacing: '-0.02em',
                }}
              >
                AI-assisted anomaly detection.
              </h2>
            </div>
          </div>

          {!isVertical && (
            <div style={{ display: 'flex', gap: 10 }}>
              {tags.slice(0, 3).map((tag) => (
                <div
                  key={tag}
                  style={{
                    padding: '7px 13px',
                    borderRadius: 8,
                    backgroundColor: 'rgba(17, 25, 39, 0.9)',
                    border: `1px solid ${COLORS.borderSubtle}`,
                    color: COLORS.inkSecondary,
                    fontFamily: FONT_MONO,
                    fontSize: 13,
                    fontWeight: 600,
                  }}
                >
                  {tag}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Crisp real application recording */}
        <ProductWindowFrame
          videoSrc="footage/detection_flow.mp4"
          playbackRate={0.96}
          urlLabel="Trade Sentinel AI — Overview & Synthetic Test Lab"
          isVertical={isVertical}
          frameDuration={240}
        />

        {/* Vertical-only bottom summary grid so 9:16 canvas is richly balanced */}
        {isVertical && (
          <div
            style={{
              position: 'relative',
              zIndex: 5,
              flexShrink: 0,
              width: 996,
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: 16,
              transform: 'translate3d(0, 0, 0)',
            }}
          >
            {tags.map((tag) => (
              <div
                key={tag}
                style={{
                  padding: '16px 20px',
                  borderRadius: 12,
                  backgroundColor: 'rgba(17, 25, 39, 0.9)',
                  border: `1px solid ${COLORS.borderSubtle}`,
                  color: COLORS.inkPrimary,
                  fontFamily: FONT_MONO,
                  fontSize: 17,
                  fontWeight: 600,
                  textAlign: 'center',
                }}
              >
                {tag}
              </div>
            ))}
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const SceneInvestigation: React.FC<ShowcaseSceneProps> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const opacity = interpolate(frame, [0, 12, 258, 270], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const headerSpring = spring({
    frame: Math.max(0, frame - 4),
    fps,
    config: { damping: 20, stiffness: 95 },
  });

  const tags = [
    'Triggered Policy Rules',
    'Baseline Z-Score Explainability',
    'Case Escalation Workflow',
    'Immutable Audit Trail',
  ];

  return (
    <AbsoluteFill style={{ opacity }}>
      <AtmosphericBackdrop orangeGlowOpacity={0.18} blueGlowOpacity={0.14} />

      <AbsoluteFill
        style={{
          boxSizing: 'border-box',
          padding: isVertical ? '120px 42px' : '38px 72px 72px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: isVertical ? 'center' : 'flex-start',
          gap: isVertical ? 48 : 18,
        }}
      >
        {/* Top editorial bar */}
        <div
          style={{
            width: isVertical ? 996 : 1540,
            display: 'flex',
            flexDirection: isVertical ? 'column' : 'row',
            alignItems: isVertical ? 'flex-start' : 'flex-end',
            justifyContent: 'space-between',
            gap: 12,
            transform: `translateY(${interpolate(headerSpring, [0, 1], [18, 0])}px)`,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <ApertureMark size={40} progress={1} pulse={0.7} idSuffix="inv" />
            <div>
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 13,
                  letterSpacing: '0.18em',
                  color: COLORS.orangeBright,
                  fontWeight: 700,
                }}
              >
                02 · EXPLAINABILITY & CASE MANAGEMENT
              </div>
              <h2
                style={{
                  fontFamily: FONT_SANS,
                  fontSize: isVertical ? 36 : 32,
                  fontWeight: 700,
                  color: COLORS.inkPrimary,
                  margin: 0,
                  letterSpacing: '-0.02em',
                }}
              >
                Turn suspicious activity into structured investigations.
              </h2>
            </div>
          </div>

          {!isVertical && (
            <div style={{ display: 'flex', gap: 10 }}>
              {tags.slice(0, 3).map((tag) => (
                <div
                  key={tag}
                  style={{
                    padding: '7px 13px',
                    borderRadius: 8,
                    backgroundColor: 'rgba(17, 25, 39, 0.9)',
                    border: `1px solid ${COLORS.borderSubtle}`,
                    color: COLORS.inkSecondary,
                    fontFamily: FONT_MONO,
                    fontSize: 13,
                    fontWeight: 600,
                  }}
                >
                  {tag}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Crisp real application recording */}
        <ProductWindowFrame
          videoSrc="footage/investigation_flow.mp4"
          playbackRate={0.77}
          urlLabel="Trade Sentinel AI — Anomaly Explanation & Case Lifecycle"
          isVertical={isVertical}
          frameDuration={270}
        />

        {isVertical && (
          <div
            style={{
              position: 'relative',
              zIndex: 5,
              flexShrink: 0,
              width: 996,
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: 16,
              transform: 'translate3d(0, 0, 0)',
            }}
          >
            {tags.map((tag) => (
              <div
                key={tag}
                style={{
                  padding: '16px 20px',
                  borderRadius: 12,
                  backgroundColor: 'rgba(17, 25, 39, 0.9)',
                  border: `1px solid ${COLORS.borderSubtle}`,
                  color: COLORS.inkPrimary,
                  fontFamily: FONT_MONO,
                  fontSize: 17,
                  fontWeight: 600,
                  textAlign: 'center',
                }}
              >
                {tag}
              </div>
            ))}
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
