from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response

from .code_analysis.models import Record
from .course_publishing import LessonEntry, Manifest, load_lesson, load_manifest, load_published_course
from .learner_feed import ReaderStore
from .lesson_scripts import LessonScript


class Feed(Record):
    course: Manifest
    position: str
    understood: list[str]


def create_app(root: Path) -> FastAPI:
    current = load_published_course(root)
    for entry in current.lessons:
        load_lesson(root, current, entry)
    readers = ReaderStore(root / "readers.sqlite3")
    app = FastAPI(title="Codebase Lessons")

    def reader_lesson(request: Request, lesson_id: str) -> tuple[str, Manifest, LessonEntry]:
        token = request.cookies.get(readers.cookie_name)
        if token and (build := readers.build_for(token)) is not None:
            course = load_manifest(root, build)
            for entry in course.lessons:
                if entry.id == lesson_id:
                    return token, course, entry
            raise HTTPException(404, "Unknown lesson.")
        raise HTTPException(401, "Open the feed to start a reader session.")

    @app.get("/feed")
    def feed(request: Request, response: Response) -> Feed:
        response.headers["Cache-Control"] = "private, no-store"
        progress = readers.progress(request.cookies.get(readers.cookie_name))
        if progress is None:
            course = load_manifest(root)
            token = readers.register(course)
            response.set_cookie(readers.cookie_name, token, httponly=True, samesite="lax", max_age=31536000)
            position, understood = course.lessons[0].id, []
        else:
            build, position, understood = progress
            course = load_manifest(root, build)
        return Feed(course=course, position=position, understood=understood)

    @app.get("/lessons/{lesson_id}")
    def lesson(lesson_id: str, request: Request, response: Response) -> LessonScript:
        _, course, entry = reader_lesson(request, lesson_id)
        response.headers["Cache-Control"] = "private, no-store"
        script = load_lesson(root, course, entry)
        for scene in script.scenes:
            scene.narration = scene.transcript
        return script

    @app.put("/position/{lesson_id}", status_code=204)
    def set_position(lesson_id: str, request: Request) -> Response:
        token, _, entry = reader_lesson(request, lesson_id)
        readers.set_position(token, entry.id)
        return Response(status_code=204)

    @app.put("/understood/{lesson_id}", status_code=204)
    def mark_understood(lesson_id: str, request: Request) -> Response:
        token, _, entry = reader_lesson(request, lesson_id)
        readers.mark_understood(token, entry.id)
        return Response(status_code=204)

    return app
