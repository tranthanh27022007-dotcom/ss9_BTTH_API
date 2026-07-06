from fastapi import FastAPI, HTTPException, status, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import re

app = FastAPI(
    title="Team Task Manager API",
    version="1.0.0"
)

tasks_db = []

class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    description: str
    assignee: str = Field(..., min_length=2)
    priority: int = Field(..., ge=1, le=5)


class TaskUpdateSchema(TaskCreateSchema):
    status: str

class TaskPublicResponse(BaseModel):
    id: int
    title: str
    description: str
    assignee: str
    priority: int
    status: str
    created_at: str

def success_response(
        status_code: int,
        message: str,
        data,
        path: str
):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": None,
        "timestamp": datetime.utcnow().isoformat(),
        "path": path
    }

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "statusCode": exc.status_code,
            "message": exc.detail,
            "data": None,
            "error": "HTTP_EXCEPTION",
            "timestamp": datetime.utcnow().isoformat(),
            "path": request.url.path
        }
    )

from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc):

    return JSONResponse(
        status_code=422,
        content={
            "statusCode": 422,
            "message": "Lỗi: Dữ liệu đầu vào sai định dạng hoặc thiếu trường bắt buộc!",
            "data": None,
            "error": "ERR-VAL-422",
            "timestamp": datetime.utcnow().isoformat(),
            "path": request.url.path
        }
    )

@app.get("/tasks/search")
async def search_tasks(
        keyword: Optional[str] = None,
        status_filter: Optional[str] = None
):

    result = tasks_db

    if keyword:
        pattern = re.compile(keyword, re.IGNORECASE)

        result = [
            task
            for task in result
            if pattern.search(task["title"])
            or pattern.search(task["assignee"])
        ]

    if status_filter:
        result = [
            task
            for task in result
            if task["status"] == status_filter
        ]

    return success_response(
        200,
        "Tìm kiếm thành công",
        {
            "total": len(result),
            "tasks": result
        },
        "/tasks/search"
    )

@app.post(
    "/tasks",
    response_model=TaskPublicResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_task(task: TaskCreateSchema):

    for item in tasks_db:
        if item["title"].lower() == task.title.lower():
            raise HTTPException(
                status_code=400,
                detail="Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!"
            )

    new_task = {
        "id": len(tasks_db) + 1,
        "title": task.title,
        "description": task.description,
        "assignee": task.assignee,
        "priority": task.priority,
        "status": "todo",
        "created_at": datetime.utcnow().isoformat(),
        "internal_notes": "Admin Only"
    }

    tasks_db.append(new_task)

    return new_task

@app.get(
    "/tasks/{task_id}",
    response_model=TaskPublicResponse
)
async def get_task(task_id: int):

    for task in tasks_db:
        if task["id"] == task_id:
            return task

    raise HTTPException(
        status_code=404,
        detail="Lỗi: Không tìm thấy ID công việc yêu cầu trong hệ thống!"
    )


@app.put(
    "/tasks/{task_id}",
    response_model=TaskPublicResponse
)
async def update_task(
        task_id: int,
        task_update: TaskUpdateSchema
):

    allowed = [
        "todo",
        "in_progress",
        "done"
    ]

    if task_update.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Lỗi: Trạng thái công việc cập nhật không đúng quy định!"
        )

    for task in tasks_db:

        if task["id"] == task_id:

            created = task["created_at"]

            task.update(task_update.dict())

            task["id"] = task_id
            task["created_at"] = created

            return task

    raise HTTPException(
        status_code=404,
        detail="Lỗi: Không tìm thấy ID công việc yêu cầu trong hệ thống!"
    )

@app.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
async def delete_task(task_id: int):

    for index, task in enumerate(tasks_db):

        if task["id"] == task_id:
            tasks_db.pop(index)
            return

    raise HTTPException(
        status_code=404,
        detail="Lỗi: Không tìm thấy ID công việc yêu cầu trong hệ thống!"
    )