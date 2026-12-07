import { useId } from "react";

interface BrandMarkProps {
  size?: number;
}

/** Original Trade Sentinel AI "Aperture Pulse Hex" brand emblem. */
export function BrandMark({ size = 28 }: BrandMarkProps) {
  const uid = useId().replace(/:/g, "");
  const bezelGradId = `ts-bezel-${uid}`;
  const orangeGradId = `ts-orange-${uid}`;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 128 128"
      fill="none"
      aria-hidden="true"
      focusable="false"
      style={{ flexShrink: 0 }}
    >
      <defs>
        <linearGradient
          id={bezelGradId}
          x1="16"
          y1="12"
          x2="112"
          y2="116"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor="#273954" />
          <stop offset="100%" stopColor="#0f172a" />
        </linearGradient>
        <linearGradient
          id={orangeGradId}
          x1="36"
          y1="88"
          x2="96"
          y2="32"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor="#ea580c" />
          <stop offset="100%" stopColor="#fb923c" />
        </linearGradient>
      </defs>
      <path
        d="M40 14H88L114 40V88L88 114H40L14 88V40L40 14Z"
        fill={`url(#${bezelGradId})`}
        stroke="#354a6b"
        strokeWidth="4"
      />
      <path d="M44 26H84L102 44V84L84 102H44L26 84V44L44 26Z" stroke="#24334b" strokeWidth="2" />
      <line
        x1="34"
        y1="90"
        x2="94"
        y2="90"
        stroke="#60a5fa"
        strokeWidth="3"
        strokeLinecap="round"
        opacity="0.7"
      />
      <rect x="38" y="68" width="9" height="16" rx="2" fill="#93a6be" />
      <rect x="53" y="56" width="9" height="28" rx="2" fill="#edf3fa" />
      <path
        d="M36 60L53 45L67 54L86 35"
        stroke={`url(#${orangeGradId})`}
        strokeWidth="5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <rect x="68" y="42" width="9" height="42" rx="2" fill={`url(#${orangeGradId})`} />
      <rect x="83" y="50" width="9" height="34" rx="2" fill="#3b82f6" opacity="0.9" />
      <circle cx="87.5" cy="34.5" r="6.5" fill="#f97316" stroke="#090e17" strokeWidth="2.5" />
    </svg>
  );
}
