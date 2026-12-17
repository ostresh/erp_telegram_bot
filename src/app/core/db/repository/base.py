from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import case, inspect, literal, select, update, delete
from typing import Any, Dict, Sequence, TypeVar, Generic, Type, Optional, List

from app.core.db.models import Base

import logging

from app.core.dto.update import PreparedUpdateManyDTO

logger = logging.getLogger(__name__)

ModelType = TypeVar("ModelType", bound=Base)

class BaseRepository(Generic[ModelType]):
    """Базовый репозиторий для CRUD операций"""
    
    def __init__(self, session: AsyncSession, model: Type[ModelType]) -> None:
        self.session: AsyncSession = session
        self.model: Type[ModelType] = model
    
    async def _get_by_field_values(
        self,
        field: str,
        values: Sequence[Any]
    ) -> List[ModelType]:
        """Возвращает записи с указанными значениями поля"""
        column = getattr(self.model, field)
        stmt = (
            select(self.model)
            .where(column.in_(values))
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
    
    """
    CREATE
    """
    async def create(self, item: ModelType) -> ModelType:
        """
        Создать запись.

        Args:
            item (ModelType): объект модели.

        Returns:
            ModelType: созданный объект модели.

        Raises:
            Exception: При ошибке создания.
        """

        logger.debug(f'Creating {self.model.__name__}')

        try:
            self.session.add(item)
            await self.session.flush()
            logger.debug(f'{self.model.__name__} created successfully')
            return item
        except Exception as e:
            logger.exception(f'Error creating {self.model.__name__}: {e}')
            raise
            

    async def create_many(self, items: List[ModelType]) -> List[ModelType]:
        """
        Создать несколько записей.

        Args:
            items (List[ModelType]): список объектов модели.

        Returns:
            List[ModelType]: список созданных объектов модели.

        Raises:
            Exception: При ошибке создания.
        """
        
        logger.debug(f'Creating many {self.model.__name__}')
        
        try:
            self.session.add_all(items)
            await self.session.flush()
            logger.debug(f'{len(items)} {self.model.__name__} records created successfully')
            return items
        except Exception as e:
            logger.exception(f'Error creating many {self.model.__name__}: {e}')
            raise
    
    """
    READ
    """
    async def get_all(self, reverse: bool = False) -> List[ModelType]:
        """
        Чтение всех строк модели.

        Args:
            reverse (bool): сортировка в обратном порядке (DESC).

        Returns:
            List[ModelType]: список объектов модели.

        Raises:
            Exception: При ошибке чтения.
        """

        logger.debug(f"Getting all {self.model.__name__}")

        try:
            stmt = (
                select(self.model)
            )
            if reverse:
                stmt = stmt.order_by(self.model.id.desc())
            else:
                stmt = stmt.order_by(self.model.id.asc())
                
            result = await self.session.execute(stmt)
            items = result.scalars().all()
            
            logger.debug(f"Retrieved {len(items)} {self.model.__name__}")
            return items
        except Exception as e:
            logger.exception(f'Error getting all {self.model.__name__}: {e}')
            raise
    
    async def get_by_id(self, item_id: int) -> Optional[ModelType]:
        """
        Чтение строки по id.

        Args:
            item_id (int): id строки.

        Returns:
            Optional[ModelType]: объект модели или None, если не найдено.

        Raises:
            Exception: При ошибке чтения.
        """

        logger.debug(f"Getting {self.model.__name__} by id={item_id}")

        try:
            stmt = (
                select(self.model)
                .where(self.model.id == item_id)
            )
            result = await self.session.execute(stmt)
            item =  result.scalar_one_or_none()
            
            if item:
                logger.debug(f"{self.model.__name__} with id={item_id} found")
            else:
                logger.debug(f"{self.model.__name__} with id={item_id} not found")
            
            return item
        except Exception as e:
            logger.exception(f'Error getting {self.model.__name__} by id {item_id}: {e}')
            raise
    
    """
    UPDATE
    """
    async def update(self, item_id: int, **data: Any) -> Optional[ModelType]:
        """
        Обновление данных в модели.

        Args:
            item_id (int): id обновляемой строки.
            **data (Any): словарь с полями для обновления.

        Returns:
            Optional[ModelType]: обновлённый объект модели или None, если не найдено.

        Raises:
            Exception: При ошибке обновления.
        """
        
        logger.debug(f"Updating {self.model.__name__} with id={item_id}")
        
        try:
            stmt = (
                update(self.model)
                .where(self.model.id == item_id)
                .values(**data)
                .returning(self.model)
            )
            result = await self.session.execute(stmt)
            item = result.scalar_one_or_none()
            
            if item:
                logger.debug(f"{self.model.__name__} with id={item_id} updated")
            else:
                logger.debug(f"{self.model.__name__} with id={item_id} not found")
            
            return item
        except Exception as e:
            logger.exception(f"Error updating {self.model.__name__}: {e}")
            raise
    
    async def update_many(
        self,
        updates: PreparedUpdateManyDTO
    ) -> Dict[int, ModelType]:
        """
        Выполняет массовое обновление одним оператором UPDATE.

        Args:
            updates: Проверенные ID записей и значения по колонкам.

        Returns:
            Модели, полученные из RETURNING, по ID.
        """
        
        columns = inspect(self.model).columns
        assignments = {}
        
        for field in updates.fields:
            column = columns[field.name]
            assignments[column] = case(
                {
                    item_id: literal(value, type_=column.type)
                    for item_id, value in field.values_by_id.items()
                },
                value=self.model.id,
                else_=column
            )
            
        stmt = (
            update(self.model)
            .where(self.model.id.in_(updates.item_ids))
            .values(assignments)
            .returning(self.model)
            .execution_options(synchronize_session=False, populate_existing=True)
        )
        
        result = await self.session.execute(stmt)
        return {item.id: item for item in result.scalars()}
    
    """
    DELETE
    """
    async def delete(self, item_id: int) -> bool:
        """
        Удаление строки в модели.

        Args:
            item_id (int): id удаляемой строки.

        Returns:
            bool: True, если строка удалена, иначе False.

        Raises:
            Exception: При ошибке удаления.
        """
        logger.debug(f"Deleting {self.model.__name__} with id={item_id}")
        
        try:
            stmt = (
                delete(self.model)
                .where(self.model.id == item_id)
            )
            result = await self.session.execute(stmt)
            
            deleted = result.rowcount > 0
            
            if deleted:
                logger.debug(f"{self.model.__name__} with id={item_id} deleted")
            else:
                logger.debug(f"{self.model.__name__} with id={item_id} not found")
            
            return deleted
        except Exception as e:
            logger.exception(f"Error deleting {self.model.__name__} with id={item_id}: {e}")
            raise
    