"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import StepBar from "@/components/StepBar";
import { downloadUrl } from "@/lib/api";

export default function ResultPage() {
  const router = useRouter();
  const [taskId, setTaskId] = useState("");
  const [slideCount, setSlideCount] = useState(0);
  const [downloaded, setDownloaded] = useState(false);

  useEffect(() => {
    const id = sessionStorage.getItem("aippt_result_task_id");
    const count = sessionStorage.getItem("aippt_slide_count");
    if (!id) { router.replace("/"); return; }
    setTaskId(id);
    setSlideCount(Number(count) || 0);
  }, [router]);

  function handleDownload() {
    const url = downloadUrl(taskId);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aippt_${taskId.slice(0, 8)}.pptx`;
    a.click();
    setDownloaded(true);
  }

  function handleRestart() {
    sessionStorage.clear();
    router.push("/");
  }

  if (!taskId) {
    return (
      <main className="min-h-screen flex items-center justify-center">
        <div className="w-6 h-6 border-2 border-violet-300 border-t-[#6C47FF] rounded-full animate-spin-slow" />
      </main>
    );
  }

  return (
    <main className="min-h-screen flex flex-col items-center px-4 py-12">
      <div className="mb-8 text-center animate-fade-up">
        <div className="inline-flex items-center gap-2 mb-3">
          <div className="w-8 h-8 rounded-lg bg-[#6C47FF] flex items-center justify-center text-white text-sm font-bold">A</div>
          <span className="text-xl font-bold text-gray-900">AIPPT</span>
        </div>
      </div>

      <div className="w-full max-w-2xl">
        <StepBar current={3} />

        {/* 成功卡片 */}
        <div className="bg-white rounded-2xl border border-gray-200 p-8 shadow-sm text-center animate-fade-up mb-5">
          <div className="w-16 h-16 rounded-full bg-emerald-50 flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-emerald-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
            </svg>
          </div>
          <h2 className="text-xl font-bold text-gray-900 mb-1">PPT 生成完成</h2>
          <p className="text-gray-500 text-sm mb-6">
            共 <span className="font-semibold text-[#6C47FF]">{slideCount}</span> 页幻灯片，可直接在 PowerPoint / WPS 中编辑
          </p>

          <button
            onClick={handleDownload}
            className={`w-full py-4 rounded-xl font-semibold text-sm transition-all
              flex items-center justify-center gap-2 shadow-lg
              ${downloaded
                ? "bg-emerald-500 text-white shadow-emerald-200 hover:bg-emerald-600"
                : "bg-[#6C47FF] text-white shadow-violet-200 hover:bg-violet-700 active:scale-[0.98]"
              }`}
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            {downloaded ? "再次下载 .pptx" : "下载 .pptx 文件"}
          </button>
        </div>

        {/* 提示卡 */}
        <div className="grid grid-cols-3 gap-3 mb-6 animate-fade-up delay-100">
          {[
            { icon: "✏️", title: "可直接编辑", desc: "所有元素均为原生 PPT 组件，非图片" },
            { icon: "🎨", title: "字体已兼容", desc: "使用跨平台字体，Windows/Mac 均可打开" },
            { icon: "📝", title: "含演讲备注", desc: "每页备注栏已生成演讲提示" },
          ].map((item) => (
            <div key={item.title} className="bg-white rounded-xl border border-gray-200 p-4 text-center shadow-sm">
              <div className="text-2xl mb-2">{item.icon}</div>
              <div className="text-xs font-semibold text-gray-700 mb-1">{item.title}</div>
              <div className="text-xs text-gray-500 leading-relaxed">{item.desc}</div>
            </div>
          ))}
        </div>

        {/* 再次生成 */}
        <button
          onClick={handleRestart}
          className="w-full py-3 rounded-xl border border-gray-200 text-sm text-gray-600
            hover:bg-gray-50 transition-all animate-fade-up delay-200"
        >
          重新开始，生成新的 PPT
        </button>
      </div>
    </main>
  );
}
