import math
import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.constants import ROOM_BROKEN, ROOM_COMMUNITY, ROOM_HOPE
from app.core.exceptions import AppException
from app.models.artwork import Artwork
from app.models.message_capsule import MessageCapsule
from app.models.user import User
from app.models.user_capsule_draw import UserCapsuleDraw
from app.models.user_saved_artwork import UserSavedArtwork
from app.services.artwork_query_service import ArtworkQueryService
from app.services.room2_service import is_lantern_unlocked
from app.schemas.notebook import (
    NotebookCounts,
    NotebookItem,
    NotebookListData,
    NotebookPagination,
    serialize_utc_datetime,
)

MAILBOX_AUTHOR = "Ban quản trị bảo tàng"

CATEGORY_LABELS = {
    "HEALING": "Chữa lành",
    "COURAGE": "Can đảm",
    "PERSPECTIVE": "Góc nhìn",
}


class NotebookService:
    @staticmethod
    async def get_notebook(
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
        source: str = "all",
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> NotebookListData:
        """Fetch unified notebook items combining saved mailbox capsules and saved artworks (Room 1, 2, 3)."""
        valid_sources = ("all", "mailbox", "lantern", "room1", "room3")
        if source not in valid_sources:
            raise AppException(
                status_code=400,
                error_code="VALIDATION_ERROR",
                message=f"Nguồn source không hợp lệ (hỗ trợ {', '.join(valid_sources)})"
            )
        if limit < 1 or limit > 50:
            raise AppException(
                status_code=400,
                error_code="VALIDATION_ERROR",
                message="limit phải từ 1 đến 50"
            )
        if page < 1:
            page = 1

        items_all: List[Dict[str, Any]] = []

        # 1. Fetch Mailbox saved capsules
        draws_stmt = (
            select(UserCapsuleDraw)
            .options(joinedload(UserCapsuleDraw.capsule))
            .where(
                UserCapsuleDraw.user_id == user_id,
                UserCapsuleDraw.is_saved.is_(True),
            )
        )
        draws = (await db.execute(draws_stmt)).scalars().unique().all()
        for d in draws:
            capsule = d.capsule
            cat_raw = capsule.category if capsule else "HEALING"
            cat_display = CATEGORY_LABELS.get(cat_raw, cat_raw)
            msg = (capsule.message or capsule.message_vi or capsule.message_en) if capsule else ""
            items_all.append({
                "id": f"nb_mb_{d.id}",
                "source": "mailbox",
                "source_label": f"Hòm thư · {cat_display}",
                "source_id": str(d.id),
                "category": cat_display,
                "badge_class": "b-ok",
                "icon": "sparkle",
                "title": None,
                "content": msg,
                # Bản hai thứ tiếng để giao diện hiển thị đúng ngôn ngữ người đọc chọn
                "content_vi": capsule.message_vi if capsule else None,
                "content_en": capsule.message_en if capsule else None,
                "category_key": cat_raw,
                # Lời nhắn Hòm thư do ban quản trị soạn (README, MessageCapsule.author_role mặc định ADMIN)
                "author": MAILBOX_AUTHOR,
                "symbol": None,
                "media_url": None,
                "saved_at": serialize_utc_datetime(d.drawn_at),
                "saved_at_dt": d.drawn_at,
            })

        # 2. Fetch Saved Artworks across Room 1, Room 2, and Room 3
        saved_stmt = (
            select(UserSavedArtwork)
            .options(joinedload(UserSavedArtwork.artwork).joinedload(Artwork.author))
            .where(
                UserSavedArtwork.user_id == user_id,
            )
        )
        saved_arts = (await db.execute(saved_stmt)).scalars().unique().all()
        for sa in saved_arts:
            art = sa.artwork
            # Bài đã bị gỡ hoặc chuyển riêng tư sau khi lưu thì không còn hiện trong Sổ tay của người khác
            if not art or not ArtworkQueryService.is_readable_by(art, user_id):
                continue

            author_name = art.author_display_name or (
                art.author.nickname if art.author and not art.is_anonymous else "Ẩn danh"
            )

            if art.room_id == ROOM_BROKEN:
                item_src = "room1"
                src_label = "Tác phẩm · Phòng 1"
                cat_display = art.tag_category or "Đổ vỡ"
                badge_cls = "b-ok"
                ic = "r1"
                prefix_id = "nb_r1_"
            elif art.room_id == ROOM_COMMUNITY:
                item_src = "room3"
                src_label = "Chiếc lá nguyện ước · Phòng 3"
                cat_display = art.tag_category or "Cây nguyện ước"
                badge_cls = "b-wait"
                ic = "r3"
                prefix_id = "nb_r3_"
            else:  # ROOM_HOPE
                item_src = "lantern"
                src_label = "Lồng đèn hạ xuống · Phòng 2"
                cat_display = "Hy vọng"  # tag_category của Phòng 2 là hình lồng đèn, không phải thể loại
                badge_cls = "b-wait"
                ic = "r2"
                prefix_id = "nb_lt_"

            content = art.content or art.short_content
            # Lồng đèn chưa tới ngày hạ cánh (kể cả của chính mình): chỉ giữ tóm tắt, không lộ nội dung thư
            if art.room_id == ROOM_HOPE and not is_lantern_unlocked(art.target_date):
                content = art.short_content

            items_all.append({
                "id": f"{prefix_id}{sa.id}",
                "source": item_src,
                "source_label": src_label,
                "source_id": str(art.id),
                "category": cat_display,
                "badge_class": badge_cls,
                "icon": ic,
                "title": art.title,
                "content": content,
                "short_content": art.short_content,
                "author": author_name,
                "symbol": art.color_code or art.tag_category or "heart",
                "media_url": art.media_url,
                "saved_at": serialize_utc_datetime(sa.saved_at),
                "saved_at_dt": sa.saved_at,
            })

        # 3. Filter by search keyword if provided
        if search and search.strip():
            kw = search.strip().lower()
            filtered = []
            for it in items_all:
                title_match = bool(it["title"] and kw in it["title"].lower())
                content_match = any(
                    it.get(f) and kw in it[f].lower()
                    for f in ("content", "short_content", "content_vi", "content_en")
                )
                author_match = bool(it["author"] and kw in it["author"].lower())
                cat_match = bool(it["category"] and kw in it["category"].lower())
                if title_match or content_match or author_match or cat_match:
                    filtered.append(it)
            items_all = filtered

        # 4. Compute counts
        total_mailbox = sum(1 for it in items_all if it["source"] == "mailbox")
        total_lantern = sum(1 for it in items_all if it["source"] == "lantern")
        total_room1 = sum(1 for it in items_all if it["source"] == "room1")
        total_room3 = sum(1 for it in items_all if it["source"] == "room3")
        total_all = len(items_all)
        counts = NotebookCounts(
            all=total_all,
            mailbox=total_mailbox,
            lantern=total_lantern,
            room1=total_room1,
            room3=total_room3,
        )

        # 5. Filter by source
        if source in ("mailbox", "lantern", "room1", "room3"):
            selected = [it for it in items_all if it["source"] == source]
        else:
            selected = items_all

        # 6. Sort by saved_at descending
        selected.sort(key=lambda x: x["saved_at_dt"], reverse=True)

        # 7. Pagination
        total_items = len(selected)
        total_pages = math.ceil(total_items / limit) if total_items > 0 else 1
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        paged_items = selected[start_idx:end_idx]

        out_items = [
            NotebookItem(
                id=it["id"],
                source=it["source"],
                source_label=it["source_label"],
                source_id=it["source_id"],
                category=it["category"],
                badge_class=it["badge_class"],
                icon=it["icon"],
                title=it["title"],
                content=it["content"],
                content_vi=it.get("content_vi"),
                content_en=it.get("content_en"),
                category_key=it.get("category_key"),
                author=it["author"],
                symbol=it["symbol"],
                media_url=it.get("media_url"),
                saved_at=it["saved_at"],
            )
            for it in paged_items
        ]

        return NotebookListData(
            items=out_items,
            pagination=NotebookPagination(
                page=page,
                limit=limit,
                total_items=total_items,
                total_pages=total_pages,
                counts=counts,
            )
        )
