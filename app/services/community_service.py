"""Community service: circles, posting, and feed pagination."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models.community import Circle, Post
from app.models.user import User
from app.utils.ids import parse_uuid


VALID_POST_TYPES = {"unboxing", "showcase", "itabag", "cos"}
ACTIVE_POST_STATUS = "active"
BANNED_POST_STATUS = "banned"


async def create_circle(
    db: AsyncSession,
    name: str,
    icon_url: str | None = None,
) -> Circle:
    """Create an active community circle."""
    clean_name = name.strip()
    if not clean_name:
        raise BadRequestException("圈子名称不能为空")

    existing = await db.execute(select(Circle).where(Circle.name == clean_name))
    if existing.scalar_one_or_none():
        raise ConflictException(f"圈子已存在: {clean_name}")

    circle = Circle(name=clean_name, icon_url=icon_url)
    db.add(circle)
    await db.flush()
    return circle


async def list_active_circles(db: AsyncSession) -> list[Circle]:
    """List active circles by creation time."""
    result = await db.execute(
        select(Circle)
        .where(Circle.is_active.is_(True))
        .order_by(Circle.created_at.desc())
    )
    return list(result.scalars().all())


async def get_active_circle(db: AsyncSession, circle_id: str) -> Circle:
    """Get an active circle by ID."""
    uid = parse_uuid(circle_id, "圈子ID")
    result = await db.execute(
        select(Circle).where(
            Circle.id == uid,
            Circle.is_active.is_(True),
        )
    )
    circle = result.scalar_one_or_none()
    if not circle:
        raise NotFoundException("圈子不存在或已停用")
    return circle


async def create_post(
    db: AsyncSession,
    user: User,
    circle_id: str,
    post_type: str,
    title: str,
    content: str | None = None,
    media_urls: list[str] | None = None,
) -> Post:
    """Create an active post in a circle."""
    if post_type not in VALID_POST_TYPES:
        valid = ", ".join(sorted(VALID_POST_TYPES))
        raise BadRequestException(f"无效的帖子分类: {post_type}，有效值: {valid}")

    clean_title = title.strip()
    if not clean_title:
        raise BadRequestException("帖子标题不能为空")

    circle = await get_active_circle(db, circle_id)
    post = Post(
        user_id=user.id,
        circle_id=circle.id,
        post_type=post_type,
        title=clean_title,
        content=content,
        media_urls=media_urls or [],
        status=ACTIVE_POST_STATUS,
        ext_data={},
    )
    db.add(post)
    await db.flush()
    return post


async def list_posts_by_circle(
    db: AsyncSession,
    circle_id: str,
    post_type: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Post], int]:
    """Return active posts in one circle with total count."""
    if page < 1:
        raise BadRequestException("页码不能小于 1")
    if page_size < 1 or page_size > 100:
        raise BadRequestException("每页数量必须在 1 到 100 之间")
    if post_type is not None and post_type not in VALID_POST_TYPES:
        valid = ", ".join(sorted(VALID_POST_TYPES))
        raise BadRequestException(f"无效的帖子分类: {post_type}，有效值: {valid}")

    circle = await get_active_circle(db, circle_id)
    conditions = [
        Post.circle_id == circle.id,
        Post.status == ACTIVE_POST_STATUS,
    ]
    if post_type:
        conditions.append(Post.post_type == post_type)

    total_result = await db.execute(select(func.count()).select_from(Post).where(*conditions))
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Post)
        .where(*conditions)
        .order_by(Post.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    return list(result.scalars().all()), total


async def list_posts_for_admin(
    db: AsyncSession,
    status: str | None = None,
    circle_id: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[Post], int]:
    """Return posts for moderation, including banned posts."""
    if page < 1:
        raise BadRequestException("页码不能小于 1")
    if page_size < 1 or page_size > 100:
        raise BadRequestException("每页数量必须在 1 到 100 之间")
    if status is not None and status not in {ACTIVE_POST_STATUS, BANNED_POST_STATUS}:
        raise BadRequestException("帖子状态必须是 active 或 banned")

    conditions = []
    if status:
        conditions.append(Post.status == status)
    if circle_id:
        circle = await get_active_circle(db, circle_id)
        conditions.append(Post.circle_id == circle.id)

    total_stmt = select(func.count()).select_from(Post)
    list_stmt = select(Post).order_by(Post.created_at.desc())
    if conditions:
        total_stmt = total_stmt.where(*conditions)
        list_stmt = list_stmt.where(*conditions)

    total_result = await db.execute(total_stmt)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(list_stmt.offset(offset).limit(page_size))
    return list(result.scalars().all()), total


async def ban_post(db: AsyncSession, post_id: str) -> Post:
    """Mark one post as banned."""
    uid = parse_uuid(post_id, "帖子ID")
    result = await db.execute(select(Post).where(Post.id == uid))
    post = result.scalar_one_or_none()
    if not post:
        raise NotFoundException("帖子不存在")
    post.status = BANNED_POST_STATUS
    await db.flush()
    return post
