from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(tags=["delivery"])

# Points at the read only mount from docker-compose.yml, the script's
# actual source of truth lives in widget-client/, not inside the api's own code.
WIDGET_SCRIPT_PATH = "/widget-client/widget.v1.js"


@router.get("/widget.v1.js")
def get_widget_script():
    return FileResponse(
        WIDGET_SCRIPT_PATH,
        media_type="application/javascript",
        # The url itself is versioned, a real change ships as widget.v2.js,
        # so this exact url's content can be treated as never changing.
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )