import os

from datetime import UTC, datetime
from typing import Optional
from uuid import uuid4

from flask import Flask, request
from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from search_agent import agent


class Base(DeclarativeBase):
    pass


class Search(Base):
    __tablename__ = "searches"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    search_id: Mapped[str] = mapped_column(unique=True)
    query: Mapped[str]
    total_results: Mapped[Optional[int]]
    results: Mapped[Optional[dict]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


db = SQLAlchemy(engine_options={"pool_pre_ping": True})

def run_video_search(query):
    result = agent.run_sync(query)
    videos = []
    for video in result.output.videos:
        videos.append({
            "title": video.title,
            "url": video.url,
            "thumbnail_url": video.thumbnail_url,
            "reason_included": video.reason_included,
            "summary": video.summary,
        })

    results = {
        "data": {
            "videos": videos,
        },
        "meta": {
            "query": query,
            "total_results": len(videos),
        },
    }

    return results

def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_ENGINES"] = {"default": os.environ["DATABASE_URL"]}

    db.init_app(app)

    @app.route("/search")
    def search():
        search_id = str(uuid4())
        
        query = request.args.get("q")
        results = run_video_search(query)

        search = Search(
            search_id=search_id,
            query=query, 
            total_results=len(results["data"]["videos"]),
            results=results,
            created_at=datetime.now(UTC)
        )
        db.session.add(search)
        db.session.commit()

        return results

    with app.app_context():
        Base.metadata.create_all(db.engine)

    return app

app = create_app()