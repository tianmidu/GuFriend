"""
自定义异常类
-----------
定义业务层异常，在 FastAPI 异常处理器中统一转换为 HTTP 响应。
"""


class AppException(Exception):
    """应用基础异常 — 所有业务异常继承此类"""

    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundException(AppException):
    """资源不存在"""

    def __init__(self, message: str = "资源不存在"):
        super().__init__(message, status_code=404)


class UnauthorizedException(AppException):
    """未认证"""

    def __init__(self, message: str = "请先登录"):
        super().__init__(message, status_code=401)


class ForbiddenException(AppException):
    """无权限"""

    def __init__(self, message: str = "无权限访问"):
        super().__init__(message, status_code=403)


class ConflictException(AppException):
    """资源冲突（如用户名已存在）"""

    def __init__(self, message: str = "资源已存在"):
        super().__init__(message, status_code=409)


class BadRequestException(AppException):
    """请求参数错误"""

    def __init__(self, message: str = "请求参数错误"):
        super().__init__(message, status_code=400)
