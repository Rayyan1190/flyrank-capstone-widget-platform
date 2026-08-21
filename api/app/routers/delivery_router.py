import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.repositories import widget_repository
from app.schemas.widget import WidgetConfigResponse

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


@router.get("/widgets/{widget_id}/config", response_model=WidgetConfigResponse)
async def get_widget_config(
    widget_id: uuid.UUID,
    response: Response,
    session: AsyncSession = Depends(get_db),
):
    widget = await widget_repository.get_by_id(session, widget_id)
    if widget is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Widget not found")

    # Short lived on purpose, unlike the script above, an owner's edit
    # should reach visitors within about a minute, not a year.
    response.headers["Cache-Control"] = "public, max-age=60"
    return widget