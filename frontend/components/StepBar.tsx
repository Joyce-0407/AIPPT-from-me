"use client";

const STEPS = [
  { n: 1, label: "输入内容" },
  { n: 2, label: "确认逻辑" },
  { n: 3, label: "生成下载" },
];

export default function StepBar({ current }: { current: 1 | 2 | 3 }) {
  return (
    <div className="flex items-center gap-0 mb-10">
      {STEPS.map((s, i) => (
        <div key={s.n} className="flex items-center">
          {/* 圆圈 */}
          <div className="flex flex-col items-center">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold transition-all
                ${current === s.n
                  ? "bg-[#6C47FF] text-white shadow-lg shadow-violet-200"
                  : current > s.n
                  ? "bg-violet-100 text-[#6C47FF]"
                  : "bg-gray-100 text-gray-400"
                }`}
            >
              {current > s.n ? "✓" : s.n}
            </div>
            <span
              className={`mt-1.5 text-xs font-medium whitespace-nowrap
                ${current === s.n ? "text-[#6C47FF]" : current > s.n ? "text-violet-400" : "text-gray-400"}`}
            >
              {s.label}
            </span>
          </div>
          {/* 连接线 */}
          {i < STEPS.length - 1 && (
            <div
              className={`h-px w-20 mx-2 mb-5 transition-all
                ${current > s.n ? "bg-violet-300" : "bg-gray-200"}`}
            />
          )}
        </div>
      ))}
    </div>
  );
}
