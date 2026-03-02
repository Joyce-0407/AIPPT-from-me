"use client";
import { NarrativeNode } from "@/lib/api";

const CONFIDENCE_STYLE = {
  high:   { dot: "bg-emerald-400", text: "text-emerald-600", label: "高置信" },
  medium: { dot: "bg-amber-400",   text: "text-amber-600",   label: "请确认" },
  low:    { dot: "bg-red-400",     text: "text-red-600",     label: "需补充" },
};

interface Props {
  node: NarrativeNode;
  index: number;
  onChange?: (updated: NarrativeNode) => void;
}

export default function NarrativeCard({ node, index, onChange }: Props) {
  const conf = CONFIDENCE_STYLE[node.confidence];

  return (
    <div className={`relative bg-white rounded-xl border p-4 transition-all animate-fade-up
      ${node.confidence !== "high" ? "border-amber-200" : "border-gray-200"}`}
      style={{ animationDelay: `${index * 0.06}s` }}
    >
      {/* 左侧序号条 */}
      <div className="absolute left-0 top-4 bottom-4 w-1 rounded-r-full bg-[#6C47FF] opacity-60" />

      <div className="pl-4">
        {/* 顶部：角色 + 置信度 + 页数 */}
        <div className="flex items-center gap-2 mb-1.5">
          <span className="text-xs font-mono text-gray-400">{String(index + 1).padStart(2, "0")}</span>
          <span className="text-xs font-semibold text-[#6C47FF] bg-violet-50 px-2 py-0.5 rounded-full">
            {node.role}
          </span>
          <div className="flex items-center gap-1 ml-auto">
            <div className={`w-1.5 h-1.5 rounded-full ${conf.dot}`} />
            <span className={`text-xs ${conf.text}`}>{conf.label}</span>
          </div>
          <span className="text-xs text-gray-400">{node.slide_count}页</span>
        </div>

        {/* 章节标题 */}
        <div className="font-semibold text-gray-800 text-sm mb-1">{node.section_title}</div>

        {/* 核心要点（可编辑） */}
        {onChange ? (
          <textarea
            className="w-full text-sm text-gray-600 bg-gray-50 rounded-lg p-2 resize-none border border-transparent
              focus:border-violet-300 focus:bg-white focus:outline-none transition-all"
            rows={2}
            value={node.key_point}
            onChange={(e) => onChange({ ...node, key_point: e.target.value })}
          />
        ) : (
          <p className="text-sm text-gray-600 leading-relaxed">{node.key_point}</p>
        )}

        {/* 来源标注 */}
        {node.source_from_input && (
          <div className="mt-1.5 text-xs text-gray-400">
            📎 {node.source_from_input}
          </div>
        )}
      </div>
    </div>
  );
}
