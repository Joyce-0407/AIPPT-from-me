"""
AIPPT-from-me Backend
FastAPI 主应用：三步流水线 API
  1. POST /api/classify   → 场景识别
  2. POST /api/storyline  → 叙事大纲生成
  3. POST /api/generate   → DSL → PPTX 生成 + 下载
"""
import os
import uuid
import json
import asyncio
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from models.dsl import (
    GenerateRequest, ClassifyResponse, StorylineCard, PPTDSL, SceneProfile
)
from agents import SceneClassifier, StorylineAgent, DesignerAgent
from renderer import PPTXRenderer
from services.image_service import enrich_slides_with_images
from services.llm_client import LLMClient

load_dotenv()

OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "./output"))
OUTPUT_DIR.mkdir(exist_ok=True)

ENV_FILE = Path(__file__).parent / ".env"


# ─── 请求/响应模型 ──────────────────────────────────────────────

class StageSettings(BaseModel):
    api_key: str
    model: str
    base_url: str = ""  # 空 = Anthropic 原生 SDK，非空 = OpenAI 兼容接口


class MultiStageSettings(BaseModel):
    classifier: StageSettings
    storyline: StageSettings
    designer: StageSettings


class ClassifyRequest(BaseModel):
    content: str
    user_intent: Optional[str] = None


class StorylineRequest(BaseModel):
    scene_profile: SceneProfile  # 用户确认/修改后的场景
    content: str
    user_intent: Optional[str] = None
    audience: Optional[str] = None
    key_emphasis: Optional[str] = None


class ConfirmStorylineRequest(BaseModel):
    task_id: str
    confirmed_storyline: dict  # 用户可能微调过的 storyline JSON


class PatchRequest(BaseModel):
    task_id: str
    slide_id: int
    field: str
    value: str


# ─── 工具函数 ──────────────────────────────────────────────

def _load_env_settings() -> Optional[dict]:
    """
    从 .env 读取已保存的分阶段配置，返回 MultiStageSettings-compatible dict 或 None。
    支持新格式 (CLASSIFIER_API_KEY/MODEL/BASE_URL 等) 和旧格式 (LLM_* / ANTHROPIC_API_KEY) 兼容。
    """
    def _load_stage(prefix: str) -> Optional[dict]:
        api_key = os.getenv(f"{prefix}_API_KEY")
        model = os.getenv(f"{prefix}_MODEL")
        if api_key and model:
            return {
                "api_key": api_key,
                "model": model,
                "base_url": os.getenv(f"{prefix}_BASE_URL", ""),
            }
        return None

    classifier = _load_stage("CLASSIFIER")
    storyline = _load_stage("STORYLINE")
    designer = _load_stage("DESIGNER")

    # 新格式：三个阶段都存在
    if classifier and storyline and designer:
        return {"classifier": classifier, "storyline": storyline, "designer": designer}

    # 旧格式兼容：ANTHROPIC_API_KEY
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if anthropic_key:
        stage = {"api_key": anthropic_key, "model": "claude-sonnet-4-6", "base_url": ""}
        return {"classifier": stage, "storyline": stage, "designer": stage}

    return None


def _persist_settings(settings: MultiStageSettings):
    """把分阶段配置写入 .env（CLASSIFIER_*/STORYLINE_*/DESIGNER_*）"""
    keys_to_set = {
        "CLASSIFIER_API_KEY": settings.classifier.api_key,
        "CLASSIFIER_MODEL": settings.classifier.model,
        "CLASSIFIER_BASE_URL": settings.classifier.base_url,
        "STORYLINE_API_KEY": settings.storyline.api_key,
        "STORYLINE_MODEL": settings.storyline.model,
        "STORYLINE_BASE_URL": settings.storyline.base_url,
        "DESIGNER_API_KEY": settings.designer.api_key,
        "DESIGNER_MODEL": settings.designer.model,
        "DESIGNER_BASE_URL": settings.designer.base_url,
    }

    lines: list = []
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            key = line.split("=", 1)[0].strip()
            if key not in keys_to_set:
                lines.append(line)

    for k, v in keys_to_set.items():
        lines.append(f"{k}={v}")

    ENV_FILE.write_text("\n".join(lines) + "\n")


def _build_stage_clients(saved: dict):
    """根据分阶段配置创建三个独立的 LLMClient 和对应 Agent"""
    classifier_client = LLMClient(**saved["classifier"])
    storyline_client = LLMClient(**saved["storyline"])
    designer_client = LLMClient(**saved["designer"])
    return (
        classifier_client,
        storyline_client,
        designer_client,
        SceneClassifier(classifier_client),
        StorylineAgent(storyline_client),
        DesignerAgent(designer_client),
    )


def _require_agents(app_state):
    """检查 Agent 是否已初始化，否则抛出 503"""
    if app_state.classifier is None:
        raise HTTPException(
            status_code=503,
            detail="模型未配置，请先调用 POST /api/settings 设置 API Key 和模型"
        )


# ─── 应用生命周期 ──────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.classifier_client = None
    app.state.storyline_client = None
    app.state.designer_client = None
    app.state.classifier = None
    app.state.storyline_agent = None
    app.state.designer_agent = None
    app.state.renderer = PPTXRenderer()
    app.state.tasks = {}

    # 若 .env 中已有配置则自动初始化
    saved = _load_env_settings()
    if saved:
        try:
            (
                app.state.classifier_client,
                app.state.storyline_client,
                app.state.designer_client,
                app.state.classifier,
                app.state.storyline_agent,
                app.state.designer_agent,
            ) = _build_stage_clients(saved)
        except Exception:
            pass  # 配置无效，等用户在 UI 里重新设置

    yield

    # 关闭所有 client
    for client_attr in ("classifier_client", "storyline_client", "designer_client"):
        client = getattr(app.state, client_attr, None)
        if client:
            await client.close()


app = FastAPI(
    title="AIPPT-from-me API",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/files", StaticFiles(directory=str(OUTPUT_DIR)), name="files")


# ─── API 端点 ──────────────────────────────────────────────

@app.get("/api/health")
async def health():
    def _stage_status(client) -> dict:
        if client is None:
            return {"configured": False}
        return {
            "configured": True,
            "model": getattr(client, "model", None),
            "base_url": getattr(client, "base_url", None) or "(Anthropic native)",
        }

    return {
        "status": "ok",
        "version": "0.2.0",
        "configured": app.state.classifier is not None,
        "stages": {
            "classifier": _stage_status(app.state.classifier_client),
            "storyline": _stage_status(app.state.storyline_client),
            "designer": _stage_status(app.state.designer_client),
        },
    }


@app.post("/api/settings")
async def save_settings(settings: MultiStageSettings):
    """
    保存分阶段模型配置，热更新三个独立 Agent 实例，同时写入 .env 文件（重启自动恢复）
    """
    try:
        (
            classifier_client,
            storyline_client,
            designer_client,
            classifier,
            storyline_agent,
            designer_agent,
        ) = _build_stage_clients(settings.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 关闭旧 clients
    for client_attr in ("classifier_client", "storyline_client", "designer_client"):
        old_client = getattr(app.state, client_attr, None)
        if old_client:
            await old_client.close()

    app.state.classifier_client = classifier_client
    app.state.storyline_client = storyline_client
    app.state.designer_client = designer_client
    app.state.classifier = classifier
    app.state.storyline_agent = storyline_agent
    app.state.designer_agent = designer_agent

    # 持久化到 .env
    _persist_settings(settings)

    return {
        "status": "ok",
        "stages": {
            "classifier": {"model": settings.classifier.model, "base_url": settings.classifier.base_url},
            "storyline": {"model": settings.storyline.model, "base_url": settings.storyline.base_url},
            "designer": {"model": settings.designer.model, "base_url": settings.designer.base_url},
        },
    }


@app.post("/api/classify", response_model=ClassifyResponse)
async def classify(req: ClassifyRequest):
    """
    Step 1：场景识别
    输入用户内容，返回推测的 Scene Profile
    """
    _require_agents(app.state)
    try:
        result = await app.state.classifier.classify(
            content=req.content,
            user_intent=req.user_intent,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/storyline")
async def create_storyline(req: StorylineRequest):
    """
    Step 2：生成叙事大纲
    用户确认/修改场景后，生成 Storyline Card
    """
    _require_agents(app.state)
    task_id = str(uuid.uuid4())
    try:
        storyline = await app.state.storyline_agent.generate(
            scene=req.scene_profile,
            content=req.content,
            user_intent=req.user_intent,
            audience=req.audience,
            key_emphasis=req.key_emphasis,
        )
        # 保存任务状态
        app.state.tasks[task_id] = {
            "status": "storyline_ready",
            "scene_profile": req.scene_profile,
            "content": req.content,
            "storyline": storyline.model_dump(),
        }
        return {
            "task_id": task_id,
            "status": "storyline_ready",
            "storyline": storyline.model_dump(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate")
async def generate_pptx(req: ConfirmStorylineRequest):
    """
    Step 3：生成 PPTX
    用户确认叙事大纲后，触发 Designer Agent → Renderer → PPTX
    """
    _require_agents(app.state)
    task = app.state.tasks.get(req.task_id)
    if not task:
        # 后端重启后内存任务丢失，用请求中的 storyline 数据重建任务条目
        task = {
            "status": "storyline_ready",
            "scene_profile": req.confirmed_storyline.get("scene_profile"),
            "storyline": req.confirmed_storyline,
        }
        app.state.tasks[req.task_id] = task

    task["status"] = "generating"

    try:
        # 使用用户可能修改过的 storyline
        storyline = StorylineCard(**req.confirmed_storyline)

        # Designer Agent 生成 DSL
        dsl: PPTDSL = await app.state.designer_agent.generate(storyline)

        # 配图（Unsplash）
        slides_raw = [s.model_dump() for s in dsl.slides]
        slides_enriched = await enrich_slides_with_images(slides_raw, dsl.meta.scene_profile)
        # 重建带图片的 DSL
        for i, s in enumerate(dsl.slides):
            if slides_enriched[i].get("visuals") and slides_enriched[i]["visuals"].get("image_url"):
                dsl.slides[i].visuals.image_url = slides_enriched[i]["visuals"]["image_url"]

        # 渲染 PPTX
        pptx_bytes = app.state.renderer.render(dsl)

        # 保存文件
        filename = f"{req.task_id}.pptx"
        filepath = OUTPUT_DIR / filename
        filepath.write_bytes(pptx_bytes)

        task["status"] = "done"
        task["dsl"] = dsl.model_dump()
        task["pptx_file"] = filename

        return {
            "task_id": req.task_id,
            "status": "done",
            "pptx_url": f"/files/{filename}",
            "slide_count": len(dsl.slides),
            "dsl": dsl.model_dump(),
        }

    except Exception as e:
        task["status"] = "error"
        task["error"] = str(e)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/task/{task_id}")
async def get_task(task_id: str):
    """查询任务状态"""
    task = app.state.tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.get("/api/download/{task_id}")
async def download_pptx(task_id: str):
    """下载 PPTX 文件"""
    task = app.state.tasks.get(task_id)
    if not task or task.get("status") != "done":
        raise HTTPException(status_code=404, detail="File not ready")

    filepath = OUTPUT_DIR / task["pptx_file"]
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=str(filepath),
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename=f"aippt_{task_id[:8]}.pptx",
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
