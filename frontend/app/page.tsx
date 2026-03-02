"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import StepBar from "@/components/StepBar";
import SceneCard from "@/components/SceneCard";
import SettingsModal, { loadSavedSettings } from "@/components/SettingsModal";
import { classifyScene, createStoryline, SceneProfile, SCENE_LABELS } from "@/lib/api";

const SCENES = Object.keys(SCENE_LABELS) as SceneProfile[];

export default function InputPage() {
  const router = useRouter();
  const [content, setContent] = useState("");
  const [userIntent, setUserIntent] = useState("");
  const [audience, setAudience] = useState("");
  const [scene, setScene] = useState<SceneProfile | null>(null);
  const [step, setStep] = useState<"input" | "scene">("input");
  const [loading, setLoading] = useState(false);
  const [classifyHint, setClassifyHint] = useState<{ basis: string; alt: SceneProfile | null } | null>(null);
  const [error, setError] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);

  // 首次访问时，若无配置则自动弹出设置弹窗
  useEffect(() => {
    const saved = loadSavedSettings();
    if (!saved) {
      setSettingsOpen(true);
    }
  }, []);

  async function handleDetectScene() {
    if (content.trim().length < 20) {
      setError("请至少输入 20 个字符的内容描述");
      return;
    }
    setError("");
    setLoading(true);
    try {
      const result = await classifyScene(content, userIntent || undefined);
      setScene(result.detected_scene);
      setClassifyHint({ basis: result.detection_basis, alt: result.alternative_scene });
      setStep("scene");
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "识别失败，请重试");
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerateStoryline() {
    if (!scene) return;
    setLoading(true);
    setError("");
    try {
      const result = await createStoryline({
        scene_profile: scene,
        content,
        user_intent: userIntent || undefined,
        audience: audience || undefined,
      });
      sessionStorage.setItem("aippt_task_id", result.task_id);
      sessionStorage.setItem("aippt_storyline", JSON.stringify(result.storyline));
      sessionStorage.setItem("aippt_scene", scene);
      router.push("/generate");
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "生成失败，请重试");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen flex flex-col items-center px-4 py-12">
      <SettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
      />

      {/* 品牌头部 */}
      <div className="mb-8 w-full max-w-2xl flex items-start justify-between animate-fade-up">
        <div className="text-center flex-1">
          <div className="inline-flex items-center gap-2 mb-3">
            <div className="w-8 h-8 rounded-lg bg-[#6C47FF] flex items-center justify-center text-white text-sm font-bold">A</div>
            <span className="text-xl font-bold text-gray-900">AIPPT</span>
          </div>
          <p className="text-gray-500 text-sm">输入你的内容，AI 理解意图，生成专业级演示文稿</p>
        </div>
        <button
          onClick={() => setSettingsOpen(true)}
          title="模型配置"
          className="mt-1 w-9 h-9 rounded-xl border border-gray-200 flex items-center justify-center text-gray-400
            hover:bg-gray-100 hover:text-gray-600 transition-all shrink-0"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="12" cy="12" r="3"/>
            <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33
              1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06
              a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09
              A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68
              a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06
              a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09
              a1.65 1.65 0 0 0-1.51 1z"/>
          </svg>
        </button>
      </div>

      <div className="w-full max-w-2xl">
        <StepBar current={1} />

        {step === "input" && (
          <div className="space-y-5 animate-fade-up">
            <div className="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm">
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                你的内容 / 大纲 / 草稿
                <span className="text-red-400 ml-1">*</span>
              </label>
              <textarea
                className="w-full h-44 text-sm text-gray-700 bg-gray-50 rounded-xl p-3 resize-none border border-transparent
                  focus:border-violet-300 focus:bg-white focus:outline-none transition-all leading-relaxed"
                placeholder={"可以是：\n• 一段话描述：「帮我做一个Q3下沉市场的汇报，核心是增速超过了预期……」\n• Markdown 大纲\n• 会议记录 / 论文摘要 / 课程大纲\n\n内容越具体，生成质量越高"}
                value={content}
                onChange={(e) => setContent(e.target.value)}
              />
              <div className="flex justify-between items-center mt-2">
                <span className="text-xs text-gray-400">{content.length} 字</span>
                {content.length > 0 && content.length < 20 && (
                  <span className="text-xs text-amber-500">再输入 {20 - content.length} 字</span>
                )}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm">
              <p className="text-xs font-semibold text-gray-500 mb-3 uppercase tracking-wide">补充信息（可选）</p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-gray-600 mb-1.5">我的目标是…</label>
                  <input
                    className="w-full text-sm bg-gray-50 rounded-lg px-3 py-2 border border-transparent
                      focus:border-violet-300 focus:bg-white focus:outline-none transition-all"
                    placeholder="说服老板批预算"
                    value={userIntent}
                    onChange={(e) => setUserIntent(e.target.value)}
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-600 mb-1.5">受众是…</label>
                  <input
                    className="w-full text-sm bg-gray-50 rounded-lg px-3 py-2 border border-transparent
                      focus:border-violet-300 focus:bg-white focus:outline-none transition-all"
                    placeholder="CEO、投资人、答辩委员"
                    value={audience}
                    onChange={(e) => setAudience(e.target.value)}
                  />
                </div>
              </div>
            </div>

            {error && <p className="text-sm text-red-500 text-center">{error}</p>}

            <button
              onClick={handleDetectScene}
              disabled={loading || content.trim().length < 20}
              className="w-full py-3.5 rounded-xl bg-[#6C47FF] text-white font-semibold text-sm
                hover:bg-violet-700 active:scale-[0.98] transition-all disabled:opacity-40 disabled:cursor-not-allowed
                flex items-center justify-center gap-2 shadow-lg shadow-violet-200"
            >
              {loading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin-slow" />
                  识别场景中…
                </>
              ) : "继续 →"}
            </button>
          </div>
        )}

        {step === "scene" && (
          <div className="space-y-5 animate-fade-up">
            {classifyHint && (
              <div className="bg-violet-50 border border-violet-200 rounded-xl px-4 py-3">
                <p className="text-sm text-violet-700">
                  <span className="font-semibold">AI 判断：</span>{classifyHint.basis}
                </p>
                {classifyHint.alt && (
                  <p className="text-xs text-violet-500 mt-1">
                    备选：{SCENE_LABELS[classifyHint.alt].label}
                  </p>
                )}
              </div>
            )}

            <div className="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm">
              <p className="text-sm font-semibold text-gray-700 mb-3">确认或选择你的场景</p>
              <div className="space-y-2.5">
                {SCENES.map((s) => (
                  <SceneCard key={s} scene={s} selected={scene === s} onClick={() => setScene(s)} />
                ))}
              </div>
            </div>

            {error && <p className="text-sm text-red-500 text-center">{error}</p>}

            <div className="flex gap-3">
              <button
                onClick={() => setStep("input")}
                className="px-5 py-3 rounded-xl border border-gray-200 text-sm text-gray-600 hover:bg-gray-50 transition-all"
              >
                ← 返回
              </button>
              <button
                onClick={handleGenerateStoryline}
                disabled={!scene || loading}
                className="flex-1 py-3 rounded-xl bg-[#6C47FF] text-white font-semibold text-sm
                  hover:bg-violet-700 active:scale-[0.98] transition-all disabled:opacity-40 disabled:cursor-not-allowed
                  flex items-center justify-center gap-2 shadow-lg shadow-violet-200"
              >
                {loading ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin-slow" />
                    生成叙事大纲…
                  </>
                ) : "生成叙事大纲 →"}
              </button>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
