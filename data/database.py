from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import text
from data.models.base import Base
from configs.env.settings import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG
)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db(request=None):
    async with AsyncSessionLocal() as session:
        try:
            if request is not None:
                try:
                    tenant_id = request.headers.get('x-tenant-id', '')
                    if tenant_id:
                        await session.execute(
                            text("SELECT set_config('app.tenant_id', :tid, true)"),
                            {'tid': tenant_id}
                        )
                except Exception:
                    pass
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
