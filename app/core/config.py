"""
应用配置管理
------------
从 .env 文件和环境变量读取所有配置项。
使用 pydantic-settings 实现类型安全的配置管理。
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置类 — 所有配置项集中管理"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ============ 基础配置 ============
    APP_ENV: str = "development"  # 运行模式：development / production
    APP_NAME: str = "谷友 GuFriend"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    SQL_ECHO: bool = False

    # ============ 数据库 ============
    DATABASE_URL: str = "sqlite+aiosqlite:///./gufriend.db"

    @property
    def is_sqlite(self) -> bool:
        """判断当前是否使用 SQLite 数据库"""
        return self.DATABASE_URL.startswith("sqlite")

    # ============ JWT 认证 ============
    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # Token 有效期：24小时

    # ============ AI 解析（DeepSeek 兼容 OpenAI 格式）============
    AI_API_KEY: str = ""  # DeepSeek / OpenAI API Key
    AI_BASE_URL: str = "https://api.deepseek.com/v1"  # DeepSeek 默认地址
    AI_MODEL: str = "deepseek-chat"  # DeepSeek V3

    # ============ Firebase Cloud Messaging（P3阶段使用）============
    FCM_CREDENTIALS_PATH: str = "./firebase-credentials.json"

    # ============ 服务配置 ============
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: str = "*"  # 逗号分隔；生产环境建议配置为明确域名

    # ============ 采集配置 ============
    CRAWL_INTERVAL_WEIBO: int = 15  # 微博采集间隔（分钟）
    CRAWL_INTERVAL_TAOBAO: int = 30  # 淘宝采集间隔（分钟）
    CRAWL_INTERVAL_BILIBILI: int = 60  # B站采集间隔（分钟）
    CRAWLER_PROXY: str = ""  # AmiAmi 爬虫代理，格式 http://127.0.0.1:7890
    AMIAMI_MAX_DETAIL_PER_KEYWORD: int = 20  # 每个关键词最多进入多少个详情页
    AMIAMI_VERIFY_WAIT_SECONDS: int = 90  # 遇到真人验证时最多等待人工处理多久
    AMIAMI_USER_DATA_DIR: str = "./.crawler/amiami-profile"  # 保存验证后的浏览器会话
    AMIAMI_PAGE_RETRY: int = 3  # AmiAmi 临时系统错误/加载异常时重试次数
    CRAWLER_SAVE_BATCH_SIZE: int = 5  # 爬虫每收集多少条详情就解析入库一次

    def model_post_init(self, __context) -> None:
        """生产环境启动前做最低限度的安全配置检查。"""
        if self.APP_ENV == "production":
            if self.JWT_SECRET_KEY == "dev-secret-key-change-in-production":
                raise RuntimeError("生产环境必须配置 JWT_SECRET_KEY")
            if self.CORS_ORIGINS == "*":
                raise RuntimeError("生产环境必须配置明确的 CORS_ORIGINS")

    @property
    def cors_origins_list(self) -> list[str]:
        """将逗号分隔的 CORS 配置转换为 FastAPI 需要的列表。"""
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]


# 全局配置单例 — 其他模块从此处导入
settings = Settings()
