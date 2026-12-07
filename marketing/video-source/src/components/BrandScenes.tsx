import React from 'react';
import {
  AbsoluteFill,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { ApertureMark } from './ApertureMark';
import { COLORS, FONT_MONO, FONT_SANS } from '../theme';

interface SceneLayoutProps {
  isVertical: boolean;
}

export const AtmosphericBackdrop: React.FC<{
  orangeGlowOpacity?: number;
  blueGlowOpacity?: number;
}> = ({ orangeGlowOpacity = 0.14, blueGlowOpacity = 0.18 }) => {
  const frame = useCurrentFrame();
  const gridShift = (frame * 0.35) % 64;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.bgDeep,
        overflow: 'hidden',
      }}
    >
      {/* Subtle architectural telemetry coordinate grid */}
      <div
        style={{
          position: 'absolute',
          inset: -64,
          backgroundImage: `linear-gradient(to right, rgba(53, 74, 107, 0.18) 1px, transparent 1px),
                            linear-gradient(to bottom, rgba(53, 74, 107, 0.18) 1px, transparent 1px)`,
          backgroundSize: '64px 64px',
          transform: `translate3d(${-gridShift * 0.4}px, ${gridShift * 0.25}px, 0)`,
          opacity: 0.55,
        }}
      />

      {/* Deep navy calibrated radial glow */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background: `radial-gradient(circle at 24% 24%, rgba(59, 130, 246, ${blueGlowOpacity}) 0%, transparent 52%),
                       radial-gradient(circle at 78% 72%, rgba(249, 115, 22, ${orangeGlowOpacity}) 0%, transparent 50%),
                       radial-gradient(circle at 50% 50%, transparent 35%, rgba(9, 14, 23, 0.92) 100%)`,
        }}
      />
    </AbsoluteFill>
  );
};

interface NetworkNode {
  id: string;
  x: number;
  y: number;
  r: number;
  anomalous?: boolean;
  label?: string;
}

const NODES_16_9: NetworkNode[] = [
  { id: 'n1', x: 240, y: 310, r: 7 },
  { id: 'n2', x: 520, y: 220, r: 9 },
  { id: 'n3', x: 720, y: 200, r: 11, anomalous: true, label: 'VEL +4.2σ' },
  { id: 'n4', x: 1020, y: 260, r: 10, anomalous: true, label: 'WASH 0.68' },
  { id: 'n5', x: 1300, y: 360, r: 12, anomalous: true, label: 'OFFSHORE' },
  { id: 'n6', x: 1640, y: 280, r: 8 },
  { id: 'n7', x: 420, y: 690, r: 8 },
  { id: 'n8', x: 860, y: 740, r: 9 },
  { id: 'n9', x: 1200, y: 650, r: 10, anomalous: true, label: 'DRIFT +17%' },
  { id: 'n10', x: 1580, y: 720, r: 7 },
];

const EDGES = [
  [0, 1, false],
  [1, 2, true],
  [2, 3, true],
  [3, 4, true],
  [4, 5, false],
  [0, 6, false],
  [6, 7, false],
  [2, 8, true],
  [3, 8, true],
  [8, 9, false],
  [7, 8, false],
  [1, 7, false],
] as const;

const NetworkCanvas: React.FC<{
  anomalyHighlight: number; // 0 in Scene 1, 0 -> 1 in Scene 2
  isVertical: boolean;
}> = ({ anomalyHighlight, isVertical }) => {
  const frame = useCurrentFrame();

  const scaleX = isVertical ? 1080 / 1920 : 1;
  const scaleY = isVertical ? 960 / 1080 : 1;
  const offsetY = isVertical ? 470 : 0;

  return (
    <svg
      width={isVertical ? 1080 : 1920}
      height={isVertical ? 1920 : 1080}
      viewBox={`0 0 ${isVertical ? 1080 : 1920} ${isVertical ? 1920 : 1080}`}
      style={{ position: 'absolute', inset: 0 }}
    >
      {EDGES.map(([aIdx, bIdx, isAnomEdge], i) => {
        const a = NODES_16_9[aIdx];
        const b = NODES_16_9[bIdx];
        const ax = a.x * scaleX;
        const ay = a.y * scaleY + offsetY;
        const bx = b.x * scaleX;
        const by = b.y * scaleY + offsetY;
        const mx = (ax + bx) / 2;
        const my = (ay + by) / 2 - (i % 2 === 0 ? 38 : -38);

        const activeOrange = isAnomEdge ? anomalyHighlight : 0;
        const strokeColor =
          activeOrange > 0.35
            ? `rgba(249, 115, 22, ${0.28 + activeOrange * 0.55})`
            : 'rgba(96, 165, 250, 0.24)';

        const t = ((frame * 0.015 + i * 0.23) % 1 + 1) % 1;
        const px = (1 - t) * (1 - t) * ax + 2 * (1 - t) * t * mx + t * t * bx;
        const py = (1 - t) * (1 - t) * ay + 2 * (1 - t) * t * my + t * t * by;

        return (
          <g key={`edge-${i}`}>
            <path
              d={`M ${ax} ${ay} Q ${mx} ${my} ${bx} ${by}`}
              fill="none"
              stroke={strokeColor}
              strokeWidth={activeOrange > 0.35 ? 2.8 : 1.6}
            />
            <circle
              cx={px}
              cy={py}
              r={activeOrange > 0.35 ? 4.8 : 3.2}
              fill={activeOrange > 0.35 ? COLORS.orangeBright : COLORS.blueSoft}
              opacity={0.9}
            />
          </g>
        );
      })}

      {/* Self-trade loop arc illuminated during Hidden Risks */}
      {anomalyHighlight > 0.05 && (
        <ellipse
          cx={NODES_16_9[3].x * scaleX}
          cy={NODES_16_9[3].y * scaleY + offsetY}
          rx={56}
          ry={32}
          fill="none"
          stroke={COLORS.orange}
          strokeWidth={2}
          strokeDasharray="6 6"
          strokeDashoffset={-frame * 1.4}
          opacity={anomalyHighlight * 0.72}
        />
      )}

      {NODES_16_9.map((node, i) => {
        const nx = node.x * scaleX;
        const ny = node.y * scaleY + offsetY;
        const pulsePhase = ((frame * 0.03 + i * 0.3) % 1 + 1) % 1;
        const isHot = Boolean(node.anomalous) && anomalyHighlight > 0.25;

        return (
          <g key={node.id}>
            {isHot && (
              <circle
                cx={nx}
                cy={ny}
                r={node.r + 28 * pulsePhase}
                fill="none"
                stroke={COLORS.orange}
                strokeWidth={2}
                opacity={(1 - pulsePhase) * 0.65 * anomalyHighlight}
              />
            )}
            <circle
              cx={nx}
              cy={ny}
              r={node.r}
              fill={isHot ? COLORS.orange : COLORS.bgCard}
              stroke={isHot ? COLORS.orangeBright : COLORS.blueSoft}
              strokeWidth={2.5}
            />
            {isHot && node.label && anomalyHighlight > 0.45 && (
              <g
                transform={`translate(${nx + 16}, ${ny - 18})`}
                opacity={interpolate(anomalyHighlight, [0.45, 0.85], [0, 1], {
                  extrapolateLeft: 'clamp',
                  extrapolateRight: 'clamp',
                })}
              >
                <rect
                  width={isVertical ? 96 : 112}
                  height={28}
                  rx={6}
                  fill="rgba(17, 25, 39, 0.92)"
                  stroke="rgba(249, 115, 22, 0.6)"
                  strokeWidth={1.2}
                />
                <text
                  x={isVertical ? 48 : 56}
                  y={18}
                  textAnchor="middle"
                  fill={COLORS.orangeBright}
                  fontSize={isVertical ? 11 : 12}
                  fontWeight={700}
                  fontFamily={FONT_MONO}
                >
                  {node.label}
                </text>
              </g>
            )}
          </g>
        );
      })}
    </svg>
  );
};

export const SceneProblem: React.FC<SceneLayoutProps> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const opacity = interpolate(frame, [0, 16, 164, 180], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const textSpring = spring({
    frame: Math.max(0, frame - 8),
    fps,
    config: { damping: 18, stiffness: 90 },
  });
  const translateY = interpolate(textSpring, [0, 1], [32, 0]);

  return (
    <AbsoluteFill style={{ opacity }}>
      <AtmosphericBackdrop orangeGlowOpacity={0.07} blueGlowOpacity={0.22} />
      <NetworkCanvas anomalyHighlight={0} isVertical={isVertical} />

      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          padding: isVertical ? '0 72px' : '0 140px',
          textAlign: 'center',
        }}
      >
        <div
          style={{
            transform: `translateY(${translateY}px)`,
            background: 'rgba(9, 14, 23, 0.94)',
            border: `1px solid ${COLORS.borderSubtle}`,
            borderRadius: 20,
            padding: isVertical ? '42px 36px' : '48px 64px',
            boxShadow: '0 24px 70px rgba(0, 0, 0, 0.65)',
          }}
        >
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: isVertical ? 18 : 16,
              letterSpacing: '0.2em',
              color: COLORS.blueSoft,
              fontWeight: 600,
              marginBottom: 18,
            }}
          >
            MARKET TELEMETRY STREAM
          </div>
          <h1
            style={{
              fontFamily: FONT_SANS,
              fontSize: isVertical ? 64 : 74,
              fontWeight: 700,
              lineHeight: 1.12,
              letterSpacing: '-0.025em',
              color: COLORS.inkPrimary,
              margin: 0,
            }}
          >
            Every transaction
            <br />
            tells a story.
          </h1>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const SceneHiddenRisks: React.FC<SceneLayoutProps> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const opacity = interpolate(frame, [0, 14, 166, 180], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const anomalyHighlight = interpolate(frame, [10, 95], [0.15, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const reveal = spring({
    frame: Math.max(0, frame - 10),
    fps,
    config: { damping: 18, stiffness: 90 },
  });

  const pills = [
    'Velocity Burst',
    'Self-Trade Ratio',
    'Offshore Jurisdiction',
    'Reference Price Drift',
  ];

  return (
    <AbsoluteFill style={{ opacity }}>
      <AtmosphericBackdrop orangeGlowOpacity={0.25} blueGlowOpacity={0.12} />
      <NetworkCanvas anomalyHighlight={anomalyHighlight} isVertical={isVertical} />

      <AbsoluteFill
        style={{
          justifyContent: isVertical ? 'space-between' : 'center',
          alignItems: 'center',
          padding: isVertical ? '210px 64px 250px' : '0 120px',
          textAlign: 'center',
        }}
      >
        <div
          style={{
            transform: `translateY(${interpolate(reveal, [0, 1], [28, 0])}px)`,
            background: 'rgba(9, 14, 23, 0.94)',
            border: '1px solid rgba(249, 115, 22, 0.42)',
            borderRadius: 20,
            padding: isVertical ? '40px 34px' : '44px 60px',
            boxShadow: '0 24px 80px rgba(0, 0, 0, 0.72)',
          }}
        >
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: isVertical ? 17 : 15,
              letterSpacing: '0.2em',
              color: COLORS.orangeBright,
              fontWeight: 700,
              marginBottom: 16,
            }}
          >
            HIDDEN RISK PATTERNS
          </div>
          <h2
            style={{
              fontFamily: FONT_SANS,
              fontSize: isVertical ? 58 : 66,
              fontWeight: 700,
              lineHeight: 1.14,
              letterSpacing: '-0.02em',
              color: COLORS.inkPrimary,
              margin: '0 0 28px 0',
            }}
          >
            But some patterns
            <br />
            deserve a{' '}
            <span style={{ color: COLORS.orangeBright }}>closer look.</span>
          </h2>

          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              justifyContent: 'center',
              gap: 12,
            }}
          >
            {pills.map((label, idx) => {
              const pOpacity = interpolate(frame, [28 + idx * 10, 44 + idx * 10], [0, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
              });
              return (
                <div
                  key={label}
                  style={{
                    opacity: pOpacity,
                    padding: '9px 16px',
                    borderRadius: 999,
                    backgroundColor: 'rgba(249, 115, 22, 0.12)',
                    border: '1px solid rgba(249, 115, 22, 0.4)',
                    color: COLORS.inkPrimary,
                    fontFamily: FONT_MONO,
                    fontSize: isVertical ? 17 : 15,
                    fontWeight: 600,
                  }}
                >
                  {label}
                </div>
              );
            })}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const SceneProductReveal: React.FC<SceneLayoutProps> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const opacity = interpolate(frame, [0, 14, 166, 180], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const drawProgress = interpolate(frame, [6, 95], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const titleReveal = spring({
    frame: Math.max(0, frame - 42),
    fps,
    config: { damping: 18, stiffness: 95 },
  });
  const pulse = ((frame * 0.025) % 1 + 1) % 1;

  return (
    <AbsoluteFill style={{ opacity }}>
      <AtmosphericBackdrop orangeGlowOpacity={0.2} blueGlowOpacity={0.2} />

      {/* Precision concentric calibration ring behind emblem */}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <svg
          width={isVertical ? 540 : 620}
          height={isVertical ? 540 : 620}
          viewBox="0 0 600 600"
          style={{
            position: 'absolute',
            transform: `rotate(${frame * 0.18}deg)`,
            opacity: 0.28,
          }}
        >
          <circle
            cx={300}
            cy={300}
            r={240}
            fill="none"
            stroke={COLORS.borderStrong}
            strokeWidth={1.5}
            strokeDasharray="6 14"
          />
          <circle
            cx={300}
            cy={300}
            r={280}
            fill="none"
            stroke={COLORS.orange}
            strokeWidth={1}
            strokeDasharray="2 24"
          />
        </svg>

        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            textAlign: 'center',
            padding: isVertical ? '0 64px' : '0 100px',
            marginBottom: isVertical ? 60 : 30,
          }}
        >
          <div style={{ marginBottom: 34 }}>
            <ApertureMark
              size={isVertical ? 200 : 210}
              progress={drawProgress}
              pulse={pulse}
              idSuffix="reveal"
            />
          </div>

          <div
            style={{
              opacity: titleReveal,
              transform: `translateY(${interpolate(titleReveal, [0, 1], [24, 0])}px)`,
            }}
          >
            <div
              style={{
                display: 'inline-block',
                padding: '7px 18px',
                borderRadius: 999,
                backgroundColor: 'rgba(249, 115, 22, 0.14)',
                border: '1px solid rgba(249, 115, 22, 0.45)',
                color: COLORS.orangeBright,
                fontFamily: FONT_MONO,
                fontSize: isVertical ? 17 : 15,
                fontWeight: 700,
                letterSpacing: '0.16em',
                marginBottom: 18,
              }}
            >
              EXPLAINABLE TRADE SURVEILLANCE
            </div>

            <h2
              style={{
                fontFamily: FONT_SANS,
                fontSize: isVertical ? 66 : 74,
                fontWeight: 800,
                letterSpacing: '-0.025em',
                color: COLORS.inkPrimary,
                margin: '0 0 16px 0',
              }}
            >
              Meet Trade Sentinel{' '}
              <span style={{ color: COLORS.orange }}>AI.</span>
            </h2>

            <p
              style={{
                fontFamily: FONT_SANS,
                fontSize: isVertical ? 28 : 26,
                color: COLORS.inkSecondary,
                margin: 0,
                fontWeight: 500,
              }}
            >
              Offline Isolation Forest · Deterministic Policy D4 · Built Local-First
            </p>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const SceneFinalReveal: React.FC<SceneLayoutProps> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const opacity = interpolate(frame, [0, 18, 224, 240], [0, 1, 1, 0.96], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const lockup = spring({
    frame: Math.max(0, frame - 8),
    fps,
    config: { damping: 20, stiffness: 88 },
  });
  const taglineSpring = spring({
    frame: Math.max(0, frame - 26),
    fps,
    config: { damping: 20, stiffness: 88 },
  });
  const urlSpring = spring({
    frame: Math.max(0, frame - 46),
    fps,
    config: { damping: 20, stiffness: 88 },
  });
  const pulse = ((frame * 0.025) % 1 + 1) % 1;

  return (
    <AbsoluteFill style={{ opacity }}>
      <AtmosphericBackdrop orangeGlowOpacity={0.22} blueGlowOpacity={0.14} />

      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          padding: isVertical ? '0 58px 90px' : '0 120px 60px',
          textAlign: 'center',
        }}
      >
        {/* Horizontal/Vertical Brand Lockup */}
        <div
          style={{
            display: 'flex',
            flexDirection: isVertical ? 'column' : 'row',
            alignItems: 'center',
            gap: isVertical ? 22 : 28,
            marginBottom: isVertical ? 36 : 32,
            opacity: lockup,
            transform: `translateY(${interpolate(lockup, [0, 1], [20, 0])}px)`,
          }}
        >
          <ApertureMark
            size={isVertical ? 120 : 96}
            progress={1}
            pulse={pulse}
            idSuffix="closing"
          />
          <div style={{ textAlign: isVertical ? 'center' : 'left' }}>
            <div
              style={{
                fontFamily: FONT_SANS,
                fontSize: isVertical ? 56 : 54,
                fontWeight: 800,
                letterSpacing: '-0.02em',
                color: COLORS.inkPrimary,
                lineHeight: 1.05,
              }}
            >
              Trade Sentinel <span style={{ color: COLORS.orange }}>AI</span>
            </div>
            <div
              style={{
                fontFamily: FONT_MONO,
                fontSize: isVertical ? 18 : 16,
                letterSpacing: '0.18em',
                color: COLORS.inkSecondary,
                marginTop: 6,
                fontWeight: 600,
              }}
            >
              FROM TRANSACTIONS TO INTELLIGENCE
            </div>
          </div>
        </div>

        {/* Tagline */}
        <div
          style={{
            opacity: taglineSpring,
            transform: `translateY(${interpolate(taglineSpring, [0, 1], [22, 0])}px)`,
            marginBottom: isVertical ? 42 : 36,
          }}
        >
          <h2
            style={{
              fontFamily: FONT_SANS,
              fontSize: isVertical ? 52 : 58,
              fontWeight: 700,
              lineHeight: 1.18,
              letterSpacing: '-0.02em',
              color: COLORS.inkPrimary,
              margin: 0,
            }}
          >
            See Beyond Transactions.
            <br />
            <span style={{ color: COLORS.orangeBright }}>Uncover Hidden Risks.</span>
          </h2>
        </div>

        {/* Verified GitHub CTA & License */}
        <div
          style={{
            opacity: urlSpring,
            transform: `translateY(${interpolate(urlSpring, [0, 1], [16, 0])}px)`,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: 14,
          }}
        >
          <div
            style={{
              padding: isVertical ? '16px 28px' : '15px 34px',
              borderRadius: 12,
              backgroundColor: 'rgba(17, 25, 39, 0.92)',
              border: `1.5px solid ${COLORS.borderStrong}`,
              color: COLORS.inkPrimary,
              fontFamily: FONT_MONO,
              fontSize: isVertical ? 20 : 21,
              fontWeight: 600,
              boxShadow: '0 12px 36px rgba(0, 0, 0, 0.45)',
            }}
          >
            github.com/Sai-shashank-2005/trade-investigation-platform
          </div>
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: isVertical ? 16 : 14,
              letterSpacing: '0.12em',
              color: COLORS.inkSecondary,
            }}
          >
            MIT OPEN SOURCE · FASTAPI + REACT · STATELESS HYBRID AI
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
