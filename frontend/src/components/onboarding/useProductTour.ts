import { useCallback, useEffect, useRef } from "react";
import type { Role } from "../../types/api";
import {
  FEATURE_TOURS,
  getRoleWalkthroughSteps,
  type AppTabId,
  type GuidedTourStep,
} from "./tourDefinitions";

interface UseProductTourOptions {
  onNavigateTab: (tab: AppTabId) => void;
  onProgress: (stepIndex: number, status: "IN_PROGRESS" | "COMPLETED" | "SKIPPED") => void;
}

async function waitForSelector(selector: string, timeoutMs = 900): Promise<HTMLElement | null> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const el = document.querySelector<HTMLElement>(selector);
    if (el && el.offsetParent !== null) {
      return el;
    }
    await new Promise((r) => setTimeout(r, 60));
  }
  return document.querySelector<HTMLElement>(selector);
}

export function useProductTour({ onNavigateTab, onProgress }: UseProductTourOptions) {
  const driverCleanupRef = useRef<(() => void) | null>(null);

  const stopActiveTour = useCallback(() => {
    if (driverCleanupRef.current) {
      driverCleanupRef.current();
      driverCleanupRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => stopActiveTour();
  }, [stopActiveTour]);

  const runSteps = useCallback(
    async (steps: GuidedTourStep[], startIndex = 0, trackCompletion = true) => {
      if (steps.length === 0) return;
      stopActiveTour();

      const { driver } = await import("driver.js");
      let currentIdx = Math.min(Math.max(0, startIndex), steps.length - 1);
      let destroyed = false;

      onNavigateTab(steps[currentIdx].tab);
      await waitForSelector(steps[currentIdx].targetSelector);

      const drv = driver({
        showProgress: true,
        allowClose: true,
        animate: false,
        nextBtnText: "Next",
        prevBtnText: "Back",
        doneBtnText: "Finish",
        popoverOffset: 10,
        steps: steps.map((s) => ({
          element: s.targetSelector,
          popover: {
            title: s.title,
            description: s.description,
            side: "bottom" as const,
            align: "start" as const,
          },
        })),
        onNextClick: async () => {
          if (currentIdx >= steps.length - 1) {
            destroyed = true;
            drv.destroy();
            if (trackCompletion) onProgress(steps.length, "COMPLETED");
            return;
          }
          currentIdx += 1;
          onNavigateTab(steps[currentIdx].tab);
          await waitForSelector(steps[currentIdx].targetSelector);
          if (trackCompletion) onProgress(currentIdx, "IN_PROGRESS");
          drv.moveNext();
        },
        onPrevClick: async () => {
          if (currentIdx <= 0) return;
          currentIdx -= 1;
          onNavigateTab(steps[currentIdx].tab);
          await waitForSelector(steps[currentIdx].targetSelector);
          if (trackCompletion) onProgress(currentIdx, "IN_PROGRESS");
          drv.movePrevious();
        },
        onCloseClick: () => {
          destroyed = true;
          drv.destroy();
          if (trackCompletion) onProgress(currentIdx, "SKIPPED");
        },
        onDestroyed: () => {
          if (!destroyed && trackCompletion) {
            onProgress(currentIdx, "IN_PROGRESS");
          }
        },
      });

      driverCleanupRef.current = () => {
        destroyed = true;
        drv.destroy();
      };
      drv.drive(currentIdx);
    },
    [onNavigateTab, onProgress, stopActiveTour],
  );

  const startRoleTour = useCallback(
    (role: Role, startStep = 0) => {
      void runSteps(getRoleWalkthroughSteps(role), startStep, true);
    },
    [runSteps],
  );

  const startFeatureTour = useCallback(
    (tourId: string) => {
      const steps = FEATURE_TOURS[tourId];
      if (steps) {
        void runSteps(steps, 0, false);
      }
    },
    [runSteps],
  );

  return { startRoleTour, startFeatureTour, stopActiveTour };
}
