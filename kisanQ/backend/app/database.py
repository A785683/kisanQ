import logging
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from backend.app.config import settings

logger = logging.getLogger("kisanq.database")

# Database engine
connect_args = {}
if "sqlite" in settings.DATABASE_URL:
    connect_args["check_same_thread"] = False

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    connect_args=connect_args,
    future=True
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

# Redis & Fallback Cache
import redis.asyncio as aioredis

redis_client = None

async def init_redis():
    global redis_client
    try:
        r = aioredis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
        await r.ping()
        redis_client = r
        logger.info("Connected to external Redis at %s", settings.REDIS_URL)
    except Exception as e:
        logger.warning("Could not connect to Redis at %s: %s. Using in-memory FakeRedis cache.", settings.REDIS_URL, e)
        try:
            import fakeredis.aioredis as fake_aioredis
            redis_client = fake_aioredis.FakeRedis(decode_responses=True)
        except Exception as fe:
            logger.error("FakeRedis init failed: %s. Cache will be local dict.", fe)
            redis_client = None

async def get_redis():
    global redis_client
    if redis_client is None:
        await init_redis()
    return redis_client
