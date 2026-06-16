"""应用配置管理 - 从 .env 文件加载所有环境配置"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # 应用基础
    APP_TITLE: str = os.getenv("APP_TITLE", "GroupAgent API")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
    CORS_ORIGINS: list[str] = os.getenv("CORS_ORIGINS", "*").split(",")

    # MySQL 数据库
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "mysql+asyncmy://root:password@127.0.0.1:3306/groupagent"
    )
    DATABASE_URL_SYNC: str = os.getenv(
        "DATABASE_URL_SYNC",
        "mysql+mysqldb://root:password@127.0.0.1:3306/groupagent"
    )

    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")

    # JWT 鉴权
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

    # MinIO 对象存储
    MINIO_ENDPOINT: str = os.getenv("MINIO_ENDPOINT", "127.0.0.1:9000")
    MINIO_ACCESS_KEY: str = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
    MINIO_SECRET_KEY: str = os.getenv("MINIO_SECRET_KEY", "minioadmin")
    MINIO_BUCKET: str = os.getenv("MINIO_BUCKET", "groupagent")
    MINIO_SECURE: bool = os.getenv("MINIO_SECURE", "false").lower() == "true"

    # LLM 厂商默认 API 地址
    LLM_DEEPSEEK_BASE_URL: str = os.getenv("LLM_DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    LLM_CLAUDE_BASE_URL: str = os.getenv("LLM_CLAUDE_BASE_URL", "https://api.anthropic.com/v1")
    LLM_QWEN_BASE_URL: str = os.getenv("LLM_QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    LLM_GLM_BASE_URL: str = os.getenv("LLM_GLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
    LLM_DOUBAO_BASE_URL: str = os.getenv("LLM_DOUBAO_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")

    # 搜索工具 API Key
    SERPAPI_KEY: str = os.getenv("SERPAPI_KEY", "")
    BING_API_KEY: str = os.getenv("BING_API_KEY", "")

    # 研讨配置
    DISCUSS_MAX_ROUNDS: int = int(os.getenv("DISCUSS_MAX_ROUNDS", "2"))
    SPEAK_LOCK_TIMEOUT: int = int(os.getenv("SPEAK_LOCK_TIMEOUT", "300"))


settings = Settings()