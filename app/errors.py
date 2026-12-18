from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
import psycopg


class ApiError(Exception):
    def __init__(self, status, code, message, field=None):
        super().__init__(code)
        self.status = status
        self.error = dict(code=code, message=message, field=field)


def install_errors(app):
    @app.exception_handler(ApiError)
    async def business(request: Request, exc):
        return JSONResponse({"error":exc.error}, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        loc = exc.errors()[0]["loc"]
        field = str(loc[-1]) if len(loc)>1 else None
        return await business(request, ApiError(422,"INVALID_INPUT","请求参数不合法",field))

    @app.exception_handler(HTTPException)
    async def http(request, exc):
        error = ApiError(404,"NOT_FOUND","资源不存在") if exc.status_code==404 else ApiError(
            exc.status_code,"INVALID_INPUT","请求不合法")
        return await business(request,error)

    @app.exception_handler(psycopg.Error)
    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        if isinstance(exc,(psycopg.errors.SerializationFailure,psycopg.errors.DeadlockDetected)):
            return await business(request, ApiError(503,"RETRY_LATER","事务已回滚，请稍后再试"))
        return await business(request, ApiError(500,"INTERNAL_ERROR","内部错误"))
