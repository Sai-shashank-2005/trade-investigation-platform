import React from 'react';
import { AbsoluteFill, OffthreadVideo, staticFile } from 'remotion';
import { ApertureMark } from './ApertureMark';
import { AtmosphericBackdrop } from './BrandScenes';
import { COLORS, FONT_MONO, FONT_SANS } from '../theme';

export const ThumbnailStill: React.FC = () => {
  return (
    <AbsoluteFill>
      <AtmosphericBackdrop orangeGlowOpacity={0.28} blueGlowOpacity={0.22} />

      <AbsoluteFill
        style={{
          padding: '84px 96px',
          display: 'flex',
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 56,
        }}
      >
        {/* Left editorial column */}
        <div
          style={{
            flex: '0 0 840px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-start',
          }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 22,
              marginBottom: 34,
            }}
          >
            <ApertureMark size={108} progress={1} pulse={0.5} idSuffix="thumb" />
            <div>
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 17,
                  letterSpacing: '0.2em',
                  color: COLORS.orangeBright,
                  fontWeight: 700,
                  marginBottom: 6,
                }}
              >
                FROM TRANSACTIONS TO INTELLIGENCE
              </div>
              <div
                style={{
                  fontFamily: FONT_SANS,
                  fontSize: 52,
                  fontWeight: 800,
                  letterSpacing: '-0.025em',
                  color: COLORS.inkPrimary,
                  lineHeight: 1.05,
                }}
              >
                Trade Sentinel <span style={{ color: COLORS.orange }}>AI</span>
              </div>
            </div>
          </div>

          <h1
            style={{
              fontFamily: FONT_SANS,
              fontSize: 68,
              fontWeight: 800,
              lineHeight: 1.1,
              letterSpacing: '-0.025em',
              color: COLORS.inkPrimary,
              margin: '0 0 28px 0',
            }}
          >
            See Beyond Transactions.
            <br />
            <span style={{ color: COLORS.orangeBright }}>
              Uncover Hidden Risks.
            </span>
          </h1>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14 }}>
            {[
              'Offline Isolation Forest',
              '8 Policy D4 Rules',
              'Explainable Z-Scores',
              'Case Audit Trail',
            ].map((item) => (
              <div
                key={item}
                style={{
                  padding: '11px 18px',
                  borderRadius: 10,
                  backgroundColor: 'rgba(17, 25, 39, 0.92)',
                  border: `1.5px solid ${COLORS.borderStrong}`,
                  color: COLORS.inkPrimary,
                  fontFamily: FONT_MONO,
                  fontSize: 17,
                  fontWeight: 600,
                }}
              >
                {item}
              </div>
            ))}
          </div>
        </div>

        {/* Right product preview frame */}
        <div
          style={{
            flex: 1,
            display: 'flex',
            justifyContent: 'flex-end',
            alignItems: 'center',
          }}
        >
          <div
            style={{
              width: 820,
              borderRadius: 18,
              overflow: 'hidden',
              backgroundColor: COLORS.bgSurface,
              border: `2px solid ${COLORS.borderStrong}`,
              boxShadow:
                '0 34px 100px rgba(0, 0, 0, 0.8), 0 0 60px rgba(249, 115, 22, 0.16)',
            }}
          >
            <div
              style={{
                height: 36,
                backgroundColor: '#0E1624',
                borderBottom: `1px solid ${COLORS.borderSubtle}`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '0 16px',
              }}
            >
              <div style={{ display: 'flex', gap: 7 }}>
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
                  fontSize: 12,
                  color: COLORS.inkSecondary,
                }}
              >
                Trade Sentinel AI — Live Surveillance
              </div>
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 11,
                  color: COLORS.emerald,
                  fontWeight: 700,
                }}
              >
                v1.2
              </div>
            </div>
            <div style={{ width: 820, height: 462 }}>
              <OffthreadVideo
                src={staticFile('footage/detection_flow.mp4')}
                muted
                style={{ width: '100%', height: '100%', objectFit: 'cover' }}
              />
            </div>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
