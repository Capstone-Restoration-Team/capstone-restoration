from contextlib import asynccontextmanager
from io import BytesIO
from threading import Lock

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from PIL import Image, UnidentifiedImageError
from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator

from backend.inference import ROOT, load_model, restore

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 512 * 512
MODEL_LOCK = Lock()
RESTORATIONS = Counter("restorations_total", "Images restored successfully")
LATENCY = Histogram(
    "restoration_seconds",
    "Time spent restoring an image with RestoreNet",
    buckets=(0.5, 1, 2, 5, 10, 20, 60),
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    checkpoint = ROOT / "models" / "best.pt"
    app.state.model = load_model(checkpoint) if checkpoint.is_file() else None
    yield


app = FastAPI(title="Capstone Restoration", version="1.0", lifespan=lifespan)
Instrumentator().instrument(app).expose(app)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/health", summary="Vérifier la disponibilité du modèle")
def health():
    if app.state.model is None:
        raise HTTPException(503, "Le modèle est indisponible.")
    return {"status": "UP"}


@app.post(
    "/api/restore",
    summary="Restaurer une image JPEG ou PNG",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}, "description": "Image restaurée"}},
)
def restore_image(file: UploadFile):
    model = app.state.model
    if model is None:
        raise HTTPException(503, "Le modèle est indisponible.")
    raw = file.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Le fichier dépasse 5 Mio.")
    try:
        with Image.open(BytesIO(raw)) as source:
            if source.format not in ("JPEG", "PNG"):
                raise HTTPException(415, "Les formats acceptés sont JPEG et PNG.")
            if source.width * source.height > MAX_PIXELS:
                raise HTTPException(413, "L’image dépasse 262 144 pixels.")
            image = source.convert("RGB")
    except Image.DecompressionBombError:
        raise HTTPException(413, "L’image dépasse 262 144 pixels.") from None
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            400, "Le fichier ne contient pas une image lisible."
        ) from None

    with MODEL_LOCK, LATENCY.time():
        result = restore(model, image)
    output = BytesIO()
    result.save(output, format="PNG")
    RESTORATIONS.inc()
    return Response(
        output.getvalue(), media_type="image/png", headers={"X-Method": "model"}
    )
