"""Versión de la app y comprobación de actualizaciones."""

import json
import urllib.request

VERSION = "1.0.4"
GITHUB_REPO = "ArnoldACG/ACG-LiveHub"
RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases"
API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"


def check_for_update() -> dict:
    """Comprueba si hay una versión nueva en GitHub Releases.

    Devuelve un dict con:
    - {'status': 'update', 'version': '1.0.4', 'url': '...'} si hay nueva
    - {'status': 'up_to_date', 'version': VERSION} si ya estás en la última
    - {'status': 'error', 'message': '...'} si falla la comprobación
    """
    try:
        req = urllib.request.Request(
            API_URL,
            headers={"User-Agent": f"ACG-LiveHub/{VERSION}"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        latest_tag = data.get("tag_name", "").lstrip("v")
        if not latest_tag:
            return {"status": "error", "message": "No se pudo obtener la versión de GitHub"}

        def _parse(v):
            return tuple(int(x) for x in v.split(".") if x.isdigit())

        if _parse(latest_tag) > _parse(VERSION):
            return {
                "status": "update",
                "version": latest_tag,
                "url": data.get("html_url", RELEASES_URL),
            }
        return {"status": "up_to_date", "version": VERSION}
    except Exception as e:
        return {"status": "error", "message": str(e)}