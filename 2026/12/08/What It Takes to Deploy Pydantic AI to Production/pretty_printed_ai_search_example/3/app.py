import os
import ssl

from datetime import UTC, datetime
from typing import Optional
from uuid import uuid4

from celery import Celery, Task, shared_task
from flask import Flask, request
from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy import DateTime, select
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

def celery_init_app(app: Flask) -> Celery:
    class FlaskTask(Task):
        def __call__(self, *args: object, **kwargs: object) -> object:
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app = Celery(app.name, task_cls=FlaskTask)
    celery_app.config_from_object(app.config["CELERY"])
    celery_app.set_default()
    app.extensions["celery"] = celery_app
    return celery_app

@shared_task
def run_video_search(query, search_id):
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

    stmt = select(Search).where(Search.search_id == search_id)
    search = db.session.scalars(stmt).first()
    search.total_results = len(videos)
    search.results = results
    db.session.commit()

    return results

def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_ENGINES"] = {"default": os.environ["DATABASE_URL"]}
    app.config["CELERY"] = {"broker_url": os.environ["REDIS_URL"]}

    if os.environ["REDIS_URL"].startswith("rediss://"):
        app.config["CELERY"].update(
            broker_use_ssl={"ssl_cert_reqs": ssl.CERT_REQUIRED},
            redis_backend_use_ssl={"ssl_cert_reqs": ssl.CERT_REQUIRED},
        )

    db.init_app(app)
    celery_init_app(app)

    @app.route("/search")
    def search():
        search_id = str(uuid4())
        
        query = request.args.get("q")

        search = Search(
            search_id=search_id,
            query=query, 
            total_results=None,
            results=None,
            created_at=datetime.now(UTC)
        )
        db.session.add(search)
        db.session.commit()

        run_video_search.delay(query, search_id)

        return {"search_id": search_id}

    @app.route("/results/<search_id>")
    def get_results(search_id):
        stmt = select(Search).where(Search.search_id == search_id)
        search = db.session.scalars(stmt).first()

        if search is None:
            return {"error": "Search not found"}, 404

        if search.results is None:
            return {
                "data": None,
                "meta": {"search_id": search_id, "status": "pending"},
            }, 202

        return search.results

    with app.app_context():
        Base.metadata.create_all(db.engine)

    return app

app = create_app()
celery_app = app.extensions["celery"]