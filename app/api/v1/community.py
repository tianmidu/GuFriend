"""社区接口 — 圈子与同好图文帖子。"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, require_admin_permission
from app.models.user import User
from app.schemas.community import CircleCreate, CircleResponse, PostCreate, PostResponse
from app.services import community_service

router = APIRouter(tags=["社区"])


@router.get("/circles", response_model=list[CircleResponse], summary="圈子列表")
async def list_circles(db: AsyncSession = Depends(get_db)):
    """获取所有启用的社区圈子。"""
    circles = await community_service.list_active_circles(db)
    return [CircleResponse.model_validate(circle) for circle in circles]


@router.post(
    "/circles",
    response_model=CircleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="管理员创建圈子",
)
async def create_circle(
    req: CircleCreate,
    _admin=Depends(require_admin_permission("community")),
    db: AsyncSession = Depends(get_db),
):
    """管理员创建一个新的 IP / 圈层。"""
    circle = await community_service.create_circle(
        db,
        name=req.name,
        icon_url=req.icon_url,
    )
    return CircleResponse.model_validate(circle)


@router.get("/posts", summary="管理员帖子列表")
async def list_posts_for_admin(
    status_filter: str | None = Query(default=None, alias="status"),
    circle_id: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    _admin=Depends(require_admin_permission("community")),
    db: AsyncSession = Depends(get_db),
):
    """管理员分页查看帖子，可包含 active 和 banned 状态。"""
    items, total = await community_service.list_posts_for_admin(
        db=db,
        status=status_filter,
        circle_id=circle_id,
        page=page,
        page_size=page_size,
    )
    return {
        "items": [PostResponse.model_validate(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.patch("/posts/{post_id}/ban", response_model=PostResponse, summary="管理员封禁帖子")
async def ban_post(
    post_id: str,
    _admin=Depends(require_admin_permission("community")),
    db: AsyncSession = Depends(get_db),
):
    """管理员将帖子状态改为 banned，公开 Feed 将不再展示该帖子。"""
    post = await community_service.ban_post(db, post_id)
    return PostResponse.model_validate(post)


@router.post(
    "/posts",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="发布图文帖子",
)
async def create_post(
    req: PostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """登录用户在指定圈子内发布图文帖子。"""
    post = await community_service.create_post(
        db=db,
        user=current_user,
        circle_id=str(req.circle_id),
        post_type=req.post_type,
        title=req.title,
        content=req.content,
        media_urls=req.media_urls,
    )
    return PostResponse.model_validate(post)


@router.get("/circles/{circle_id}/posts", summary="圈子帖子流")
async def list_circle_posts(
    circle_id: str,
    post_type: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """分页获取指定圈子下的 active 帖子流，可按 post_type 过滤。"""
    items, total = await community_service.list_posts_by_circle(
        db=db,
        circle_id=circle_id,
        post_type=post_type,
        page=page,
        page_size=page_size,
    )
    return {
        "items": [PostResponse.model_validate(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
