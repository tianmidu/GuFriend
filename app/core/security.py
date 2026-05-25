"""
安全模块 — 密码哈希 + JWT 令牌
-------------------------------
密码：使用 bcrypt 算法哈希，不存明文
JWT：使用 HS256 算法签发和验证
"""

from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# 密码哈希上下文 — bcrypt 算法
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """对明文密码做 bcrypt 哈希"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证明文密码是否匹配哈希值"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: str, username: str) -> str:
    """
    生成 JWT 访问令牌

    参数：
        user_id: 用户 UUID 字符串
        username: 用户名

    返回：
        JWT 字符串
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {
        "sub": user_id,  # subject — 用户ID
        "username": username,
        "exp": expire,  # 过期时间
        "iat": datetime.now(timezone.utc),  # 签发时间
        "type": "access",  # 令牌类型
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """
    验证并解码 JWT 令牌

    参数：
        token: JWT 字符串

    返回：
        解码后的 payload 字典 {"sub": user_id, "username": username, ...}

    异常：
        JWTError: 令牌无效或过期
    """
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
    return payload
