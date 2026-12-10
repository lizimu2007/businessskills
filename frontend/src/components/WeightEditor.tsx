import { RotateCcw } from "lucide-react";
import type { Weights } from "../types";
import { DEFAULT_WEIGHTS, WEIGHT_KEYS, WEIGHT_LABELS } from "../types";
import { normalizeWeights } from "../lib/utils";

interface WeightEditorProps {
  weights: Weights;
  onChange: (weights: Weights) => void;
  showReset?: boolean;
  disabled?: boolean;
  compact?: boolean;
}

export function WeightEditor({ weights, onChange, showReset = true, disabled = false, compact = false }: WeightEditorProps) {
  const handleChange = (key: keyof Weights, raw: number) => {
    const target = Math.max(0, Math.min(100, raw)) / 100;
    const others = WEIGHT_KEYS.filter((item) => item !== key);
    const otherTotal = others.reduce((sum, item) => sum + Number(weights[item] || 0), 0);
    const next = {} as Weights;
    next[key] = target;
    if (otherTotal <= 0) {
      others.forEach((item) => {
        next[item] = (1 - target) / others.length;
      });
    } else {
      others.forEach((item) => {
        next[item] = Number(weights[item] || 0) * ((1 - target) / otherTotal);
      });
    }
    onChange(normalizeWeights(next));
  };

  return (
    <div className={compact ? "space-y-3" : "space-y-4"}>
      <div className="flex items-center justify-between">
        <p className="text-xs text-ink-400">
          拖动调整相对权重，系统自动归一化为 100%（8 项指标）
        </p>
        {showReset ? (
          <button
            type="button"
            className="inline-flex items-center gap-1 text-[11px] text-ink-400 transition hover:text-clay-600"
            onClick={() => onChange(normalizeWeights(DEFAULT_WEIGHTS))}
            disabled={disabled}
          >
            <RotateCcw className="h-3 w-3" />
            恢复默认
          </button>
        ) : null}
      </div>

      <div className={compact ? "space-y-2.5" : "space-y-3.5"}>
        {WEIGHT_KEYS.map((key) => {
          const normalized = Number(weights[key] || 0);
          const sliderValue = Math.round(normalized * 100);
          return (
            <div key={key}>
              <div className="mb-1 flex items-center justify-between text-xs">
                <span className="font-medium text-ink-600">{WEIGHT_LABELS[key]}</span>
                <span className="tabular-nums text-ink-400">
                  {sliderValue}
                  <span className="ml-1 text-[10px]">→ {(normalized * 100).toFixed(1)}%</span>
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={100}
                step={1}
                value={sliderValue}
                disabled={disabled}
                onChange={(event) => handleChange(key, Number(event.target.value))}
                className="h-1.5 w-full cursor-pointer appearance-none rounded-full bg-ink-900/10 accent-clay-500 disabled:cursor-not-allowed"
                aria-label={`${WEIGHT_LABELS[key]}权重`}
              />
            </div>
          );
        })}
      </div>

      <div className="flex items-center justify-between rounded-lg bg-ink-900/[0.035] px-3 py-2 text-[11px] text-ink-500">
        <span>归一化权重合计</span>
        <span className="font-mono text-ink-800">
          {(WEIGHT_KEYS.reduce((sum, key) => sum + Number(weights[key] || 0), 0) * 100).toFixed(1)}%
        </span>
      </div>
    </div>
  );
}
