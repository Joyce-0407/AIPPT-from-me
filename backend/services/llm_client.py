"""
LLM Client 统一接口
base_url 为空 → Anthropic 原生 SDK（Claude 系列）
base_url 非空 → OpenAI 兼容接口（DeepSeek / Kimi / Qwen / GLM / 任意自定义）
"""
from __future__ import annotations
from typing import Optional


class LLMClient:
    """
    统一的 LLM 调用接口。
    外部调用方只需：await client.chat(system, user, max_tokens)
    """

    def __init__(self, api_key: str, model: str, base_url: str = ""):
        self.model = model
        self.base_url = base_url

        if not base_url:
            # 无 base_url → Anthropic 原生 SDK
            from anthropic import AsyncAnthropic
            self._anthropic = AsyncAnthropic(api_key=api_key)
            self._openai = None
        else:
            # 有 base_url → OpenAI 兼容接口
            from openai import AsyncOpenAI
            self._openai = AsyncOpenAI(api_key=api_key, base_url=base_url)
            self._anthropic = None

    async def chat(self, system: str, user: str, max_tokens: int = 2048) -> str:
        if self._anthropic:
            return await self._chat_anthropic(system, user, max_tokens)
        return await self._chat_openai(system, user, max_tokens)

    async def _chat_anthropic(self, system: str, user: str, max_tokens: int) -> str:
        resp = await self._anthropic.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return resp.content[0].text.strip()

    async def _chat_openai(self, system: str, user: str, max_tokens: int) -> str:
        resp = await self._openai.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return resp.choices[0].message.content.strip()

    async def close(self):
        if self._anthropic:
            await self._anthropic.close()
        if self._openai:
            await self._openai.close()
