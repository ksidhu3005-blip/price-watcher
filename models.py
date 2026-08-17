from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from datetime import datetime
from database import Base


class WatchedPage(Base):
    __tablename__ = "watched_pages"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, nullable=False)
    css_selector = Column(String, nullable=False)
    label = Column(String, nullable=False)


class PageSnapshot(Base):
    __tablename__ = "page_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    watched_page_id = Column(Integer, ForeignKey("watched_pages.id"), nullable=False)
    value = Column(String, nullable=False)
    checked_at = Column(DateTime, default=datetime.utcnow)