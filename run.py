"""One-click launcher for ArchPilot (AI-Assisted Software Architecture Analysis & Decision Platform)."""

from __future__ import annotations

import sys
from pathlib import Path

import uvicorn

BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402


def main() -> None:
    print("=" * 64)
    print("  ArchPilot - AI 辅助软件架构分析与决策平台 (FastAPI)")
    print(f"  前端访问地址: http://{settings.host}:{settings.port}")
    print(f"  Swagger 文档: http://{settings.host}:{settings.port}/docs")
    mode_label = "在线大模型模式" if settings.has_api_key else "离线演练模式（可在右上角随时填入 API Key 切换在线推理）"
    print(f"  当前默认模式: {mode_label}")
    print("=" * 64)
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
