import argparse
from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="Vérifier la restauration par l’API.")
    parser.add_argument("--url", required=True)
    parser.add_argument("--sample", type=Path, default=Path("samples/sample.png"))
    parser.add_argument("--output", type=Path, default=Path("restored.png"))
    args = parser.parse_args()

    with Image.open(args.sample) as image:
        size = image.size
        mime = Image.MIME[image.format]
    with httpx.Client(base_url=args.url.rstrip("/") + "/", timeout=90) as client:
        health = client.get("health")
        health.raise_for_status()
        if health.json().get("status") != "UP":
            raise RuntimeError("Le modèle ne se déclare pas disponible.")
        with args.sample.open("rb") as source:
            response = client.post(
                "api/restore", files={"file": (args.sample.name, source, mime)}
            )
    response.raise_for_status()
    if response.headers.get("x-method") != "model":
        raise RuntimeError("La réponse ne confirme pas une inférence du modèle.")
    if response.headers.get("content-type", "").split(";")[0] != "image/png":
        raise RuntimeError("La réponse HTTP attendue est de type image/png.")
    with Image.open(BytesIO(response.content)) as result:
        if result.format != "PNG" or result.size != size:
            raise RuntimeError("Le format ou les dimensions de sortie sont incorrects.")
        result.load()
    args.output.write_bytes(response.content)
    print(f"Smoke test OK — PNG {size[0]} × {size[1]} enregistré dans {args.output}")


if __name__ == "__main__":
    main()
