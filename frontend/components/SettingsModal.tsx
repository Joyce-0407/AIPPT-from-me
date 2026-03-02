"use client";
import { useState } from "react";
import {
  BASE_URL_PRESETS,
  STAGE_LABELS,
  STAGE_RECOMMENDATIONS,
  type StageName,
  type ModelRecommendation,
} from "@/lib/providers";
import { saveSettings, type MultiStageSettings, type StageSettings } from "@/lib/api";

const STORAGE_KEY = "aippt_model_settings_v2";

export function loadSavedSettings(): MultiStageSettings | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function persistSettings(s: MultiStageSettings) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(s));
}

const DEFAULT_STAGE: StageSettings = {
  api_key: "",
  model: "deepseek-chat",
  base_url: "https://api.deepseek.com/v1",
};

const DEFAULT_SETTINGS: MultiStageSettings = {
  classifier: { api_key: "", model: "glm-4-flash", base_url: "https://open.bigmodel.cn/api/paas/v4" },
  storyline: { ...DEFAULT_STAGE },
  designer: { ...DEFAULT_STAGE },
};

interface Props {
  open: boolean;
  onClose: () => void;
}

const STAGE_ORDER: StageName[] = ["classifier", "storyline", "designer"];

export default function SettingsModal({ open, onClose }: Props) {
  const saved = loadSavedSettings();

  // 简单模式状态：共享 api_key + base_url，各阶段独立 model
  const [simpleApiKey, setSimpleApiKey] = useState(saved?.storyline.api_key ?? "");
  const [simpleBaseUrl, setSimpleBaseUrl] = useState(saved?.storyline.base_url ?? "https://api.deepseek.com/v1");
  const [stageModels, setStageModels] = useState<Record<StageName, string>>({
    classifier: saved?.classifier.model ?? "glm-4-flash",
    storyline: saved?.storyline.model ?? "deepseek-chat",
    designer: saved?.designer.model ?? "deepseek-chat",
  });

  // 高级模式状态：每阶段完全独立
  const [advancedStages, setAdvancedStages] = useState<MultiStageSettings>(
    saved ?? DEFAULT_SETTINGS
  );
  const [expandedStage, setExpandedStage] = useState<StageName | null>("classifier");

  const [advancedMode, setAdvancedMode] = useState(false);
  const [showKeys, setShowKeys] = useState<Record<StageName, boolean>>({
    classifier: false,
    storyline: false,
    designer: false,
  });
  const [showSimpleKey, setShowSimpleKey] = useState(false);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  function buildSettings(): MultiStageSettings {
    if (advancedMode) return advancedStages;
    return {
      classifier: { api_key: simpleApiKey, model: stageModels.classifier, base_url: simpleBaseUrl },
      storyline:  { api_key: simpleApiKey, model: stageModels.storyline,  base_url: simpleBaseUrl },
      designer:   { api_key: simpleApiKey, model: stageModels.designer,   base_url: simpleBaseUrl },
    };
  }

  function switchToAdvanced() {
    setAdvancedStages(buildSettings());
    setAdvancedMode(true);
  }

  function switchToSimple() {
    setSimpleApiKey(advancedStages.storyline.api_key);
    setSimpleBaseUrl(advancedStages.storyline.base_url);
    setStageModels({
      classifier: advancedStages.classifier.model,
      storyline: advancedStages.storyline.model,
      designer: advancedStages.designer.model,
    });
    setAdvancedMode(false);
  }

  function updateAdvanced(stage: StageName, field: keyof StageSettings, value: string) {
    setAdvancedStages((prev) => ({ ...prev, [stage]: { ...prev[stage], [field]: value } }));
  }

  function applyRec(stage: StageName, rec: ModelRecommendation) {
    if (advancedMode) {
      updateAdvanced(stage, "model", rec.model);
      updateAdvanced(stage, "base_url", rec.base_url);
    } else {
      setStageModels((prev) => ({ ...prev, [stage]: rec.model }));
      setSimpleBaseUrl(rec.base_url);
    }
  }

  async function handleSave() {
    const settings = buildSettings();
    const allKeys = [settings.classifier.api_key, settings.storyline.api_key, settings.designer.api_key];
    if (allKeys.some((k) => !k.trim())) {
      setFeedback({ type: "err", msg: "所有阶段的 API Key 都必须填写" });
      return;
    }
    setSaving(true);
    setFeedback(null);
    try {
      await saveSettings(settings);
      persistSettings(settings);
      setFeedback({ type: "ok", msg: "保存成功，三个 Agent 已热更新" });
      setTimeout(() => onClose(), 900);
    } catch (e: unknown) {
      setFeedback({
        type: "err",
        msg: e instanceof Error ? e.message : "保存失败，请重试",
      });
    } finally {
      setSaving(false);
    }
  }

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center">
      <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />

      <div className="relative z-10 w-full sm:max-w-lg bg-white rounded-t-2xl sm:rounded-2xl shadow-2xl overflow-y-auto max-h-[92vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-6 pt-6 pb-4 border-b border-gray-100">
          <div>
            <h2 className="text-base font-bold text-gray-900">模型配置</h2>
            <p className="text-xs text-gray-400 mt-0.5">为三个处理阶段分别选择模型</p>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-lg flex items-center justify-center text-gray-400 hover:bg-gray-100 transition-colors"
          >
            ✕
          </button>
        </div>

        <div className="px-6 py-5 space-y-5">
          {/* Mode Toggle */}
          <div className="flex items-center gap-3 bg-gray-50 rounded-xl p-1">
            <button
              onClick={switchToSimple}
              className={`flex-1 py-2 rounded-lg text-sm font-semibold transition-all ${
                !advancedMode ? "bg-white shadow text-gray-900" : "text-gray-500 hover:text-gray-700"
              }`}
            >
              简单模式
            </button>
            <button
              onClick={switchToAdvanced}
              className={`flex-1 py-2 rounded-lg text-sm font-semibold transition-all ${
                advancedMode ? "bg-white shadow text-gray-900" : "text-gray-500 hover:text-gray-700"
              }`}
            >
              高级模式
            </button>
          </div>

          {/* ── 简单模式 ── */}
          {!advancedMode && (
            <div className="space-y-4">
              <p className="text-xs text-gray-400">共享同一个 Key 和 Base URL，三个阶段可分别指定模型。</p>

              {/* API Key */}
              <Field label="API Key" required>
                <KeyInput
                  value={simpleApiKey}
                  onChange={setSimpleApiKey}
                  show={showSimpleKey}
                  onToggle={() => setShowSimpleKey((v) => !v)}
                  placeholder="sk-..."
                />
              </Field>

              {/* Base URL */}
              <Field label="Base URL">
                <UrlInput
                  value={simpleBaseUrl}
                  onChange={setSimpleBaseUrl}
                />
              </Field>

              {/* Per-stage models */}
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">各阶段模型</label>
                <div className="space-y-2">
                  {STAGE_ORDER.map((stage) => (
                    <div key={stage} className="border border-gray-200 rounded-xl p-3 bg-gray-50/50">
                      <div className="flex items-center justify-between mb-2">
                        <div>
                          <span className="text-sm font-semibold text-gray-800">{STAGE_LABELS[stage].label}</span>
                          <span className="text-xs text-gray-400 ml-2">{STAGE_LABELS[stage].desc}</span>
                        </div>
                        <div className="flex gap-1">
                          {STAGE_RECOMMENDATIONS[stage].map((rec, i) => (
                            <button
                              key={i}
                              onClick={() => applyRec(stage, rec)}
                              title={rec.reason}
                              className="text-[10px] px-2 py-0.5 rounded-full border border-violet-200 text-violet-600 bg-violet-50 hover:bg-violet-100 transition-colors"
                            >
                              {rec.label}
                            </button>
                          ))}
                        </div>
                      </div>
                      <input
                        type="text"
                        value={stageModels[stage]}
                        onChange={(e) => setStageModels((prev) => ({ ...prev, [stage]: e.target.value }))}
                        placeholder="模型名称，如 deepseek-chat"
                        className="w-full text-sm bg-white border border-gray-200 rounded-lg px-3 py-2 font-mono focus:border-violet-300 focus:outline-none transition-all"
                      />
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ── 高级模式 ── */}
          {advancedMode && (
            <div className="space-y-3">
              <p className="text-xs text-gray-400">每个阶段可使用不同的 Key、Base URL 和模型。</p>
              {STAGE_ORDER.map((stage, idx) => {
                const isExpanded = expandedStage === stage;
                const stageCfg = advancedStages[stage];

                return (
                  <div key={stage} className="border border-gray-200 rounded-xl overflow-hidden">
                    {/* Accordion Header */}
                    <button
                      onClick={() => setExpandedStage(isExpanded ? null : stage)}
                      className="w-full flex items-center justify-between px-4 py-3 bg-gray-50 hover:bg-gray-100 transition-colors"
                    >
                      <div className="flex items-center gap-3">
                        <span className="w-6 h-6 rounded-full bg-violet-100 text-violet-600 text-xs font-bold flex items-center justify-center">
                          {idx + 1}
                        </span>
                        <div className="text-left">
                          <div className="text-sm font-semibold text-gray-800">{STAGE_LABELS[stage].label}</div>
                          <div className="text-xs text-gray-400 font-mono truncate max-w-[240px]">
                            {stageCfg.model || "未填模型"}
                            {stageCfg.api_key ? " · Key 已填" : " · 未填 Key"}
                          </div>
                        </div>
                      </div>
                      <span className="text-gray-400 text-xs">{isExpanded ? "▲" : "▼"}</span>
                    </button>

                    {/* Accordion Body */}
                    {isExpanded && (
                      <div className="px-4 py-4 space-y-3 border-t border-gray-100">
                        {/* Recommendations */}
                        <div className="flex flex-wrap gap-1.5">
                          {STAGE_RECOMMENDATIONS[stage].map((rec, i) => (
                            <button
                              key={i}
                              onClick={() => applyRec(stage, rec)}
                              title={rec.reason}
                              className="text-xs px-2.5 py-1 rounded-lg border border-violet-200 text-violet-600 bg-violet-50 hover:bg-violet-100 transition-colors"
                            >
                              {rec.label} — {rec.reason}
                            </button>
                          ))}
                        </div>

                        {/* Model */}
                        <Field label="模型">
                          <input
                            type="text"
                            value={stageCfg.model}
                            onChange={(e) => updateAdvanced(stage, "model", e.target.value)}
                            placeholder="如 deepseek-chat, glm-4-flash"
                            className="w-full text-sm bg-gray-50 border border-gray-200 rounded-lg px-3 py-2 font-mono focus:border-violet-300 focus:bg-white focus:outline-none transition-all"
                          />
                        </Field>

                        {/* Base URL */}
                        <Field label="Base URL">
                          <UrlInput
                            value={stageCfg.base_url}
                            onChange={(v) => updateAdvanced(stage, "base_url", v)}
                          />
                        </Field>

                        {/* API Key */}
                        <Field label="API Key" required>
                          <div className="space-y-1.5">
                            <KeyInput
                              value={stageCfg.api_key}
                              onChange={(v) => updateAdvanced(stage, "api_key", v)}
                              show={showKeys[stage]}
                              onToggle={() => setShowKeys((prev) => ({ ...prev, [stage]: !prev[stage] }))}
                              placeholder="sk-..."
                            />
                            {idx > 0 && (
                              <button
                                onClick={() => {
                                  const prev = advancedStages[STAGE_ORDER[idx - 1]].api_key;
                                  updateAdvanced(stage, "api_key", prev);
                                }}
                                className="text-xs text-violet-600 hover:text-violet-800 underline"
                              >
                                同上（复用上一阶段 Key）
                              </button>
                            )}
                          </div>
                        </Field>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {/* Feedback */}
          {feedback && (
            <div
              className={`px-4 py-3 rounded-xl text-sm ${
                feedback.type === "ok"
                  ? "bg-green-50 text-green-700 border border-green-200"
                  : "bg-red-50 text-red-700 border border-red-200"
              }`}
            >
              {feedback.type === "ok" ? "✓ " : "✗ "}
              {feedback.msg}
            </div>
          )}

          {/* Save */}
          <div className="pb-2">
            <button
              onClick={handleSave}
              disabled={saving}
              className="w-full py-3 rounded-xl bg-[#6C47FF] text-white text-sm font-semibold
                hover:bg-violet-700 transition-all disabled:opacity-40 shadow-lg shadow-violet-200"
            >
              {saving ? "保存中…" : "保存并使用"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── 小型子组件 ───────────────────────────────────────────────

function Field({ label, required, children }: { label: string; required?: boolean; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-sm font-semibold text-gray-700 mb-1.5">
        {label}
        {required && <span className="text-red-400 ml-1">*</span>}
      </label>
      {children}
    </div>
  );
}

function KeyInput({
  value, onChange, show, onToggle, placeholder,
}: {
  value: string;
  onChange: (v: string) => void;
  show: boolean;
  onToggle: () => void;
  placeholder?: string;
}) {
  return (
    <div className="relative">
      <input
        type={show ? "text" : "password"}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder ?? "sk-..."}
        autoComplete="off"
        className="w-full text-sm bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 pr-12 font-mono
          focus:border-violet-300 focus:bg-white focus:outline-none transition-all"
      />
      <button
        type="button"
        onClick={onToggle}
        className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-gray-400 hover:text-gray-600"
      >
        {show ? "隐藏" : "显示"}
      </button>
    </div>
  );
}

function UrlInput({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <div className="space-y-1.5">
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="https://api.example.com/v1  （空 = Claude 原生）"
        className="w-full text-sm bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 font-mono
          focus:border-violet-300 focus:bg-white focus:outline-none transition-all"
      />
      <div className="flex flex-wrap gap-1.5">
        {BASE_URL_PRESETS.map((p) => (
          <button
            key={p.label}
            onClick={() => onChange(p.url)}
            className={`text-xs px-2 py-1 rounded-lg border transition-colors ${
              value === p.url
                ? "border-violet-400 bg-violet-50 text-violet-700"
                : "border-gray-200 text-gray-500 hover:border-gray-300 hover:bg-gray-50"
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>
    </div>
  );
}
