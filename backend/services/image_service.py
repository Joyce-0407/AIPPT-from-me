"""
Image Service
从 Unsplash 获取高质量配图，带 fallback 降级策略
"""
import httpx
import os
from typing import Optional, List

UNSPLASH_BASE = "https://api.unsplash.com"

# 本地 fallback：按场景预置的安全图片关键词
FALLBACK_KEYWORDS: dict[str, str] = {
    "keynote": "stage light abstract dark",
    "professional_report": "business office professional",
    "research_report": "data analytics chart blue",
    "academic_defense": "library books study",
    "training_course": "classroom learning colorful",
}


async def fetch_image_url(
    keyword: str,
    scene: str,
    orientation: str = "landscape",
) -> Optional[str]:
    access_key = os.getenv("UNSPLASH_ACCESS_KEY", "")
    if not access_key:
        return None

    async with httpx.AsyncClient(timeout=8.0) as client:
        for query in [keyword, FALLBACK_KEYWORDS.get(scene, "abstract")]:
            try:
                resp = await client.get(
                    f"{UNSPLASH_BASE}/photos/random",
                    params={
                        "query": query,
                        "orientation": orientation,
                        "content_filter": "high",
                    },
                    headers={"Authorization": f"Client-ID {access_key}"},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    url = data.get("urls", {}).get("regular")
                    if url:
                        return url
            except Exception:
                continue

    return None


async def enrich_slides_with_images(slides: List[dict], scene: str) -> List[dict]:
    """为所有需要配图的 slide 批量获取图片 URL"""
    for slide in slides:
        visuals = slide.get("visuals")
        if visuals and visuals.get("image_keyword") and not visuals.get("image_url"):
            url = await fetch_image_url(visuals["image_keyword"], scene)
            if url:
                slide["visuals"]["image_url"] = url
    return slides
