"use client";
import { SCENE_LABELS, SceneProfile } from "@/lib/api";

interface Props {
  scene: SceneProfile;
  selected: boolean;
  onClick: () => void;
}

export default function SceneCard({ scene, selected, onClick }: Props) {
  const info = SCENE_LABELS[scene];
  return (
    <button
      onClick={onClick}
      className={`w-full text-left p-4 rounded-xl border-2 transition-all duration-150
        ${selected
          ? "border-[#6C47FF] bg-[#F3F0FF] shadow-md shadow-violet-100"
          : "border-gray-200 bg-white hover:border-violet-200 hover:bg-violet-50"
        }`}
    >
      <div className="flex items-start gap-3">
        <span className="text-2xl mt-0.5">{info.icon}</span>
        <div>
          <div className={`font-semibold text-sm ${selected ? "text-[#6C47FF]" : "text-gray-800"}`}>
            {info.label}
          </div>
          <div className="text-xs text-gray-500 mt-0.5 leading-relaxed">{info.desc}</div>
        </div>
        {selected && (
          <div className="ml-auto shrink-0 w-5 h-5 rounded-full bg-[#6C47FF] flex items-center justify-center">
            <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
            </svg>
          </div>
        )}
      </div>
    </button>
  );
}
