import uuid
import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter

from app.core.config import settings

api_router = APIRouter()


def _ok(data: object) -> dict:
    return {
        "code": 200,
        "message": "success",
        "data": data,
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@api_router.get("/health")
def health() -> dict:
    return _ok({"status": "up"})


@api_router.get("/map/layers")
def map_layers() -> dict:
    """读取已发布的图层元数据，供 CesiumJS 按需加载。"""
    lst_root = Path(settings.BACKEND_DATA_DIR) / "published" / "lst"
    layers = []
    if lst_root.exists():
        for meta_path in sorted(lst_root.glob("*/meta.json")):
            layers.append(json.loads(meta_path.read_text(encoding="utf-8")))
    return _ok({"layers": layers, "total": len(layers)})
