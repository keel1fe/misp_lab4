from datetime import date
from typing import Optional

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

import database
from database import get_db
from models import Lesson, User

APP_VERSION = "0.0.4"

app = FastAPI(
    title="Mispisit — аналитика видеоуроков",
    version=APP_VERSION,
)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
async def on_startup():
    await database.init_db()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, db: AsyncSession = Depends(get_db)):
    count_result = await db.execute(select(func.count()).select_from(Lesson))
    lessons_count = count_result.scalar_one()

    recent_result = await db.execute(
        select(Lesson)
        .options(selectinload(Lesson.author))
        .order_by(Lesson.date.desc(), Lesson.video_id.desc())
        .limit(4)
    )
    recent_lessons = recent_result.scalars().all()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "title": "Рабочее пространство",
            "active": "home",
            "version": APP_VERSION,
            "lessons_count": lessons_count,
            "recent_lessons": recent_lessons,
        },
    )


@app.get("/stats", response_class=HTMLResponse)
async def stats(request: Request, db: AsyncSession = Depends(get_db)):
    count_result = await db.execute(select(func.count()).select_from(Lesson))
    lessons_count = count_result.scalar_one()

    courses_result = await db.execute(
        select(Lesson.course, func.count(Lesson.video_id))
        .group_by(Lesson.course)
        .order_by(func.count(Lesson.video_id).desc(), Lesson.course)
    )
    course_stats = [
        {"name": course or "Без курса", "count": count}
        for course, count in courses_result.all()
    ]
    max_course_count = max((item["count"] for item in course_stats), default=1)

    return templates.TemplateResponse(
        "stats.html",
        {
            "request": request,
            "title": "Обзор библиотеки",
            "active": "stats",
            "version": APP_VERSION,
            "lessons_count": lessons_count,
            "course_stats": course_stats,
            "max_course_count": max_course_count,
        },
    )


@app.get("/lessons", response_class=HTMLResponse)
async def lessons_list(
    request: Request,
    course: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Lesson).options(selectinload(Lesson.author))
    if course:
        query = query.where(Lesson.course == course)

    result = await db.execute(
        query.order_by(Lesson.date.desc(), Lesson.video_id.desc())
    )
    lessons = result.scalars().all()

    courses_result = await db.execute(
        select(Lesson.course).distinct().order_by(Lesson.course)
    )
    courses = [item for item in courses_result.scalars().all() if item]

    return templates.TemplateResponse(
        "lessons.html",
        {
            "request": request,
            "title": "Библиотека уроков",
            "active": "lessons",
            "version": APP_VERSION,
            "lessons": lessons,
            "courses": courses,
            "selected_course": course or "",
        },
    )


@app.get("/lessons/new", response_class=HTMLResponse)
async def new_lesson_form(request: Request):
    return templates.TemplateResponse(
        "new_lesson.html",
        {
            "request": request,
            "title": "Новый видеоурок",
            "active": "new",
            "version": APP_VERSION,
        },
    )


@app.post("/lessons/new")
async def new_lesson_create(
    title: str = Form(...),
    description: str = Form(""),
    course: str = Form(...),
    video_url: str = Form(""),
    views: int = Form(0),
    db: AsyncSession = Depends(get_db),
):
    # Существующий отрицательный сценарий ЛР2: название не должно быть пустым.
    if not title.strip():
        return RedirectResponse(
            url="/access-denied?reason=empty_title",
            status_code=303,
        )

    user_result = await db.execute(
        select(User).where(User.fio == "Иванова Анна Д.")
    )
    user = user_result.scalars().first()

    if user is None:
        user = User(fio="Иванова Анна Д.", role="Преподаватель")
        db.add(user)
        await db.commit()
        await db.refresh(user)

    new_lesson = Lesson(
        title=title.strip(),
        description=description.strip(),
        course=course.strip(),
        video_url=video_url.strip(),
        views=max(views, 0),
        status="Ожидает",
        date=date.today(),
        user_id=user.user_id,
    )

    db.add(new_lesson)
    await db.commit()
    await db.refresh(new_lesson)

    return RedirectResponse(
        url=f"/lessons/{new_lesson.video_id}",
        status_code=303,
    )


@app.get("/lessons/{lesson_id}", response_class=HTMLResponse)
async def lesson_details(
    request: Request,
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Lesson)
        .options(selectinload(Lesson.author))
        .where(Lesson.video_id == lesson_id)
    )
    lesson = result.scalars().first()

    if lesson is None:
        return RedirectResponse(
            url="/access-denied?reason=not_found",
            status_code=303,
        )

    return templates.TemplateResponse(
        "lesson_details.html",
        {
            "request": request,
            "title": lesson.title,
            "active": "lessons",
            "version": APP_VERSION,
            "lesson": lesson,
            "author": lesson.author,
        },
    )


@app.get("/access-denied", response_class=HTMLResponse)
async def access_denied(
    request: Request,
    reason: Optional[str] = None,
):
    reasons = {
        "empty_title": {
            "heading": "Название не заполнено",
            "message": "Нельзя добавить видеоурок без названия. Вернитесь к форме и укажите название.",
            "code": "EMPTY_TITLE",
        },
        "not_found": {
            "heading": "Урок не найден",
            "message": "Запрошенная запись отсутствует в библиотеке или была удалена.",
            "code": "LESSON_NOT_FOUND",
        },
    }
    error = reasons.get(
        reason,
        {
            "heading": "Действие отклонено",
            "message": "Система не смогла выполнить запрошенное действие.",
            "code": "REQUEST_REJECTED",
        },
    )

    return templates.TemplateResponse(
        "access_denied.html",
        {
            "request": request,
            "title": "Отказ системы",
            "active": "denied",
            "version": APP_VERSION,
            "error": error,
        },
    )
