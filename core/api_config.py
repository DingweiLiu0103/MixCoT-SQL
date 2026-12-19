"""OpenAI-compatible model connection for MixCoT-SQL."""

import os

from openai import OpenAI


MODEL_NAME = os.getenv("MIXCOT_MODEL", "qwen2.5-coder-32b-instruct")
_base_url = os.getenv("MIXCOT_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
_api_key = os.getenv("MIXCOT_API_KEY", "").strip()
if not _api_key:
    raise RuntimeError("Set MIXCOT_API_KEY for the selected model provider before running MixCoT-SQL.")

client = OpenAI(api_key=_api_key, base_url=_base_url)
