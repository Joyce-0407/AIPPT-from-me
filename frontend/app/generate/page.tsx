"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import StepBar from "@/components/StepBar";
import NarrativeCard from "@/components/NarrativeCard";
import { generatePPTX, StorylineCard, NarrativeNode, SCENE_LABELS, SceneProfile } from "@/lib/api";

export default function GeneratePage() {
  const router = useRouter();
  const [taskId, setTaskId] = useState("");
  const [storyline, setStoryline] = useState<StorylineCard | null>(null);
  const [scene, setScene] = useState<SceneProfile>("professional_report");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const id = sessionStorage.getItem("aippt_task_id");
    const raw = sessionStorage.getItem("aippt_storyline");
    const sc = sessionStorage.getItem("aippt_scene") as SceneProfile;
    if (!id || !raw) { router.replace("/"); return; }
    setTaskId(id);
    setStoryline(JSON.parse(raw));
    if (sc) setScene(sc);
  }, [router]);

  function updateNode(index: number, updated: NarrativeNode) {
    if (!storyline) return;
    const arc = [...storyline.narrative_arc];
    arc[index] = updated;
    setStoryline({ ...storyline, narrative_arc: arc });
  }

  async function handleGenerate() {
    if (!storyline) return;
    setLoading(true);
    setError("");
    try {
      const result = await generatePPTX({ task_id: taskId, confirmed_storyline: storyline });
      sessionStorage.setItem("aippt_result_task_id", result.task_id);
      sessionStorage.setItem("aippt_pptx_url", result.pptx_url);
      sessionStorage.setItem("aippt_slide_count", String(result.slide_count));
      router.push("/result");
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "生成失败，请重试");
      setLoading(false);
    }
  }

  if (!storyline) {
    return (
      <main className="min-h-screen flex items-center justify-center">
        <div className="w-6 h-6 border-2 border-violet-300 border-t-[#6C47FF] rounded-full animate-spin-slow" />
      </main>
    );
  }

  const sceneInfo = SCENE_LABELS[scene];
  const hasFlags =
    (storyline.flags?.information_gaps?.length ?? 0) > 0 ||
    (storyline.flags?.user_review_required?.length ?? 0) > 0;

  return (
    <main className="min-h-screen flex flex-col items-center px-4 py-12">
      <div className="mb-8 text-center animate-fade-up">
        <div className="inline-flex items-center gap-2 mb-3">
          <div className="w-8 h-8 rounded-lg bg-[#6C47FF] flex items-center justify-center text-white text-sm font-bold">A</div>
          <span className="text-xl font-bold text-gray-900">AIPPT</span>
        </div>
      </div>

      <div className="w-full max-w-2xl">
        <StepBar current={2} />

        {/* 核心结论 */}
        <div className="bg-gradient-to-r from-violet-600 to-violet-500 rounded-2xl p-5 text-white mb-5 animate-fade-up shadow-lg shadow-violet-200">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-lg">{sceneInfo.icon}</span>
            <span className="text-xs font-semibold opacity-80 uppercase tracking-wide">{sceneInfo.label}</span>
            <span className="ml-auto text-xs opacity-70">{storyline.storyline_framework}</span>
          </div>
          <p className="font-semibold text-base leading-relaxed">{storyline.core_message}</p>
          <div className="flex items-center gap-3 mt-3 pt-3 border-t border-white/20">
            <span className="text-xs opacity-70">预计 {storyline.estimated_slides} 页</span>
            <span className="text-xs opacity-70">· {storyline.narrative_arc.length} 个章节</span>
          </div>
        </div>

        {/* 警告信息 */}
        {hasFlags && (
          <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 mb-4 animate-fade-up">
            <p className="text-xs font-semibold text-amber-700 mb-1">⚠️ 请注意以下内容</p>
            {storyline.flags?.information_gaps?.map((g, i) => (
              <p key={i} className="text-xs text-amber-600">• {g}</p>
            ))}
            {storyline.flags?.user_review_required?.map((r, i) => (
              <p key={i} className="text-xs text-amber-600">• {r}</p>
            ))}
          </div>
        )}

        {/* 叙事节点列表（可编辑） */}
        <div className="space-y-3 mb-5">
          <p className="text-sm font-semibold text-gray-700">
            叙事大纲
            <span className="ml-2 text-xs font-normal text-gray-400">点击文字可直接修改</span>
          </p>
          {storyline.narrative_arc.map((node, i) => (
            <NarrativeCard
              key={i}
              node={node}
              index={i}
              onChange={(updated) => updateNode(i, updated)}
            />
          ))}
        </div>

        {error && <p className="text-sm text-red-500 text-center mb-4">{error}</p>}

        <div className="flex gap-3">
          <button
            onClick={() => router.push("/")}
            className="px-5 py-3 rounded-xl border border-gray-200 text-sm text-gray-600 hover:bg-gray-50 transition-all"
          >
            ← 重新输入
          </button>
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="flex-1 py-3.5 rounded-xl bg-[#6C47FF] text-white font-semibold text-sm
              hover:bg-violet-700 active:scale-[0.98] transition-all disabled:opacity-60
              flex items-center justify-center gap-2 shadow-lg shadow-violet-200"
          >
            {loading ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin-slow" />
                AI 正在生成 PPT…
              </>
            ) : "逻辑确认，生成 PPT →"}
          </button>
        </div>

        {loading && (
          <div className="mt-4 bg-violet-50 rounded-xl p-4 text-center animate-fade-up">
            <p className="text-sm text-violet-700 font-medium">正在生成中，预计 15-30 秒</p>
            <p className="text-xs text-violet-500 mt-1">Designer Agent 正在做布局决策 · 渲染引擎工作中</p>
          </div>
        )}
      </div>
    </main>
  );
}
