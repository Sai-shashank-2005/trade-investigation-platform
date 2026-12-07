export const FPS = 30;
export const TOTAL_DURATION_FRAMES = 1290; // 43.0s @ 30fps

export const SCENES = {
  problem: { from: 0, durationInFrames: 180 },       // 0.0s - 6.0s
  hiddenRisks: { from: 180, durationInFrames: 180 }, // 6.0s - 12.0s
  reveal: { from: 360, durationInFrames: 180 },      // 12.0s - 18.0s
  detection: { from: 540, durationInFrames: 240 },   // 18.0s - 26.0s
  investigation: { from: 780, durationInFrames: 270 }, // 26.0s - 35.0s
  closing: { from: 1050, durationInFrames: 240 },    // 35.0s - 43.0s
} as const;

export const COLORS = {
  bgDeep: '#090E17',
  bgSurface: '#111927',
  bgCard: '#162235',
  borderSubtle: '#24334B',
  borderStrong: '#354A6B',
  orange: '#F97316',
  orangeBright: '#FB923C',
  orangeDeep: '#EA580C',
  blue: '#3B82F6',
  blueSoft: '#60A5FA',
  emerald: '#22C55E',
  inkPrimary: '#EDF3FA',
  inkSecondary: '#93A6BE',
  inkMuted: '#64748B',
} as const;

export const FONT_SANS =
  '"Inter", "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif';
export const FONT_MONO =
  '"JetBrains Mono", "Fira Code", ui-monospace, SFMono-Regular, Menlo, monospace';
