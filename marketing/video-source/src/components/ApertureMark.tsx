import React from 'react';
import { Easing, interpolate } from 'remotion';

interface ApertureMarkProps {
  size: number;
  progress?: number; // 0 -> 1 draw-on reveal
  pulse?: number;    // 0 -> 1 ambient focal pulse
  idSuffix?: string;
}

/**
 * Animated vector version of Trade Sentinel AI's original Aperture Pulse Hex mark.
 */
export const ApertureMark: React.FC<ApertureMarkProps> = ({
  size,
  progress = 1,
  pulse = 0.5,
  idSuffix = 'main',
}) => {
  const outerDraw = interpolate(progress, [0, 0.45], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const innerDraw = interpolate(progress, [0.15, 0.55], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const barsGrow = interpolate(progress, [0.3, 0.72], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.back(1.2)),
  });
  const lineDraw = interpolate(progress, [0.48, 0.88], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const nodeScale = interpolate(progress, [0.76, 1.0], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.back(1.8)),
  });

  const outerPerim = 340;
  const innerPerim = 280;
  const trendLength = 90;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 128 128"
      fill="none"
      role="img"
      aria-label="Trade Sentinel AI Emblem"
      style={{ overflow: 'visible' }}
    >
      <defs>
        <linearGradient
          id={`ts-bezel-${idSuffix}`}
          x1="16"
          y1="12"
          x2="112"
          y2="116"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor="#273954" />
          <stop offset="100%" stopColor="#111927" />
        </linearGradient>
        <linearGradient
          id={`ts-orange-${idSuffix}`}
          x1="36"
          y1="88"
          x2="96"
          y2="32"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor="#EA580C" />
          <stop offset="100%" stopColor="#FB923C" />
        </linearGradient>
      </defs>

      {/* Outer chamfered surveillance bezel */}
      <path
        d="M40 14H88L114 40V88L88 114H40L14 88V40L40 14Z"
        fill={`url(#ts-bezel-${idSuffix})`}
        fillOpacity={outerDraw * 0.96}
        stroke="#354A6B"
        strokeWidth="4"
        strokeDasharray={outerPerim}
        strokeDashoffset={outerPerim * (1 - outerDraw)}
      />

      {/* Inner containment octagon */}
      <path
        d="M44 26H84L102 44V84L84 102H44L26 84V44L44 26Z"
        stroke="#24334B"
        strokeWidth="2"
        strokeDasharray={innerPerim}
        strokeDashoffset={innerPerim * (1 - innerDraw)}
      />

      {/* Calibration baseline rail */}
      <line
        x1="34"
        y1="90"
        x2={34 + 60 * barsGrow}
        y2="90"
        stroke="#60A5FA"
        strokeWidth="3"
        strokeLinecap="round"
        opacity={0.65 * barsGrow}
      />

      {/* Ascending baseline & anomaly telemetry bars */}
      <rect
        x="38"
        y={84 - 16 * barsGrow}
        width="9"
        height={16 * barsGrow}
        rx="2"
        fill="#93A6BE"
      />
      <rect
        x="53"
        y={84 - 28 * barsGrow}
        width="9"
        height={28 * barsGrow}
        rx="2"
        fill="#EDF3FA"
      />
      <rect
        x="68"
        y={84 - 42 * barsGrow}
        width="9"
        height={42 * barsGrow}
        rx="2"
        fill={`url(#ts-orange-${idSuffix})`}
      />
      <rect
        x="83"
        y={84 - 34 * barsGrow}
        width="9"
        height={34 * barsGrow}
        rx="2"
        fill="#3B82F6"
        opacity="0.85"
      />

      {/* Signal Orange vector pulse */}
      <path
        d="M36 60L53 45L67 54L86 35"
        stroke={`url(#ts-orange-${idSuffix})`}
        strokeWidth="5"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={trendLength}
        strokeDashoffset={trendLength * (1 - lineDraw)}
      />

      {/* Pulsing iris halo */}
      {nodeScale > 0.05 && (
        <circle
          cx="87.5"
          cy="34.5"
          r={6.5 + 11 * pulse}
          fill="none"
          stroke="#F97316"
          strokeWidth="2"
          opacity={(1 - pulse) * 0.55 * nodeScale}
        />
      )}

      {/* Iris focal node */}
      <circle
        cx="87.5"
        cy="34.5"
        r={6.5 * nodeScale}
        fill="#F97316"
        stroke="#090E17"
        strokeWidth="2.5"
      />
    </svg>
  );
};
