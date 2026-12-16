import asyncio

from app.database import Base, engine
from app import models  # noqa: F401


async def create_schema():
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    print("Таблицы базы данных успешно созданы.")


async def main():
    await create_schema()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
