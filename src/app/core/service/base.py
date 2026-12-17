from asyncpg.exceptions import UniqueViolationError
from sqlalchemy import Column, UniqueConstraint, inspect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from typing import Any, Dict, TypeVar, Generic, Optional, List
from app.core.db.models import Base
from app.core.db.repository.base import BaseRepository
from app.core.dto.update import PreparedUpdateManyDTO, UpdateFieldDTO, UpdateManyDTO
from app.core.exceptions.db import UniqueAlreadyExists, UniqueAlreadyExistsMany
import logging

logger = logging.getLogger(__name__)

ModelType = TypeVar("ModelType", bound=Base)
RepoType = TypeVar("RepoType", bound=BaseRepository[ModelType])

class BaseService(Generic[ModelType, RepoType]):
    """
    Базовый сервис с общими CRUD операциями.
    """
    
    def __init__(self, session: AsyncSession, repository: RepoType) -> None:
        """
        Инициализация сервиса.

        Args:
            session (AsyncSession): активная сессия БД из UnitOfWork.
            repository (RepoType): экземпляр репозитория для работы с моделью.
        """
        self.session: AsyncSession = session
        self.repo: RepoType = repository
        self.model_name: str = repository.model.__name__
    
    def _get_unique_field(self, violation: UniqueViolationError) -> Optional[str]:
        """Возвращает атрибут модели по имени уникального значения"""
        mapper = inspect(self.repo.model)
        table = mapper.local_table
        name = violation.constraint_name
        
        if not name or violation.table_name != table.name:
            return None
        
        for index in table.indexes:
            if index.unique and index.name == name and len(index.expressions) == 1:
                column = index.expressions[0]
                if isinstance(column, Column):
                    return mapper.get_property_by_column(column).key
                
        for constraint in table.constraints:
            if (
                isinstance(constraint, UniqueConstraint)
                and constraint.name == name
                and len(constraint.columns) == 1
            ):
                column = next(iter(constraint.columns))
                return mapper.get_property_by_column(column).key
            
        return None
    
    """
    CREATE
    """
    
    async def create(self, item: ModelType) -> ModelType:
        """
        Создать новую запись.

        Args:
            item (ModelType): экземпляр модели для создания.

        Returns:
            ModelType: созданный объект модели.

        Raises:
            Exception: При ошибке создания.
        """
        
        logger.info(f'Creating {self.model_name}')
        
        try:
            created_item = await self.repo.create(item)
            logger.info(f"{self.model_name} created successfully")
            return created_item
        except IntegrityError as exc:
            violation = exc.orig.__cause__
            
            if isinstance(violation, UniqueViolationError):
                field = self._get_unique_field(violation)
                if field is not None:
                    raise UniqueAlreadyExists(
                        self.model_name, field, getattr(item, field)
                    ) from exc
            
            raise
        except Exception as e:
            logger.exception(f"Error creating {self.model_name}: {e}")
            raise
    
    async def create_many(self, items: List[ModelType]) -> List[ModelType]:
        """
        Создать несколько записей.

        Args:
            items (List[ModelType]): список экземпляров модели для создания.

        Returns:
            List[ModelType]: список созданных объектов модели.

        Raises:
            Exception: При ошибке создания.
        """
        
        logger.info(f'Creating many {self.model_name}')
        
        try:
            async with self.session.begin_nested():
                created_items = await self.repo.create_many(items)
                
            logger.info(f"{len(items)} {self.model_name} created successfully")
            return created_items
        except IntegrityError as exc:
            violation = exc.orig.__cause__
            if isinstance(violation, UniqueViolationError):
                field = self._get_unique_field(violation)
                if field is not None:
                    values = [getattr(item, field) for item in items]
                    existing_items = await self.repo._get_by_field_values(field, values)
                    raise UniqueAlreadyExistsMany(
                        self.model_name,
                        field,
                        [getattr(item, field) for item in existing_items],
                    ) from exc
                    
            raise
        except Exception as e:
            logger.exception(f"Error creating multiple {self.model_name}: {e}")
            raise
    
    """
    READ
    """
    
    async def get_all(self, reverse: bool = False) -> List[ModelType]:
        """
        Получить все записи.

        Args:
            reverse (bool): True для сортировки по убыванию (DESC).

        Returns:
            List[ModelType]: список всех объектов модели.

        Raises:
            Exception: При ошибке получения.
        """
        
        logger.info(f"Getting all {self.model_name}")
        
        try:
            items = await self.repo.get_all(reverse=reverse)
            logger.info(f"Retrieved {len(items)} {self.model_name} records")
            return items
        except Exception as e:
            logger.exception(f"Error getting all {self.model_name}: {e}")
            raise
    
    async def get_by_id(self, item_id: int) -> Optional[ModelType]:
        """
        Получить запись по ID.

        Args:
            item_id (int): ID записи.

        Returns:
            Optional[ModelType]: объект модели или None, если не найден.

        Raises:
            Exception: При ошибке получения.
        """
        
        logger.info(f"Getting {self.model_name} by id={item_id}")
        
        try:
            item = await self.repo.get_by_id(item_id)
            if item:
                logger.info(f"{self.model_name} with id={item_id} found")
            else:
                logger.warning(f"{self.model_name} with id={item_id} not found")
            return item
        except Exception as e:
            logger.exception(f"Error getting {self.model_name} by id={item_id}: {e}")
            raise
    
    """
    UPDATE
    """
    
    async def update(self, item_id: int, **data: Any) -> Optional[ModelType]:
        """
        Обновить запись по ID.

        Args:
            item_id (int): ID обновляемой записи.
            **data (Any): поля для обновления.

        Returns:
            Optional[ModelType]: обновлённый объект модели или None, если не найден.

        Raises:
            Exception: При ошибке обновления.
            
        Пример вызова:
        updated = await record_service.update_many(
            UpdateManyDTO(items=[
                ItemUpdateDTO(item_id=10, changes=[
                    FieldChangeDTO(name="price_selling", value=2500),
                ]),
                ItemUpdateDTO(item_id=11, changes=[
                    FieldChangeDTO(name="comment", value=None),
                ]),
            ])
        )
        """
        
        logger.info(f"Updating {self.model_name} with id={item_id}")
        
        try:
            updated_item = await self.repo.update(item_id, **data)
            if updated_item:
                logger.info(f"{self.model_name} with id={item_id} updated")
            else:
                logger.warning(f"{self.model_name} with id={item_id} not found for update")
            return updated_item
        except Exception as e:
            logger.exception(f"Error updating {self.model_name} with id={item_id}: {e}")
            raise
    
    async def update_many(self, updates: UpdateManyDTO) -> Dict[int, ModelType]:
        """
        Проверяет и применяет изменения к нескольким записям.

        Args:
            updates (UpdateManyDTO): Записи и поля, которые нужно обновить.

        Returns:
            Обновлённые модели по ID. Пустые изменения и отсутствующие
            записи пропускаются.

        Raises:
            ValueError: ID или поле повторяется, поле неизвестно,
                является связью или входит в первичный ключ.
            UniqueAlreadyExistsMany: Нарушена уникальность поля модели.
        """
        
        columns = inspect(self.repo.model).columns
        seen_item_ids = set()
        item_ids: List[int] = []
        values_by_field: Dict[str, Dict[int, Any]] = {}
        
        for item in updates.items:
            if item.item_id in seen_item_ids:
                raise ValueError(f"ID {item.item_id} указан несколько раз")
            seen_item_ids.add(item.item_id)
            
            if not item.changes:
                continue
            
            item_ids.append(item.item_id)
            
            for change in item.changes:
                column = columns.get(change.name)
                if column is None or column.primary_key:
                    raise ValueError(
                        f"Поле {change.name!r} недоступно для обновления"
                    )
                    
                values_by_id = values_by_field.setdefault(change.name, {})
                if item.item_id in values_by_id:
                    raise ValueError(
                        f"Поле {change.name!r} для ID {item.item_id} "
                        "указано несколько раз"
                    )
                    
                values_by_id[item.item_id] = change.value
                
        if not item_ids:
            return {}
        
        prepared = PreparedUpdateManyDTO(
            item_ids=item_ids,
            fields=[
                UpdateFieldDTO(name=name, values_by_id=values_by_id)
                for name, values_by_id in values_by_field.items()
            ]
        )
        
        try:
            return await self.repo.update_many(prepared)
        except IntegrityError as exc:
            violation = exc.orig.__cause__
            if isinstance(violation, UniqueViolationError):
                field = self._get_unique_field(violation)
                if field is not None:
                    values = values_by_field.get(field, {})
                    conflict_values = list(values.values()) if len(values) == 1 else []
                    raise UniqueAlreadyExistsMany(
                        self.model_name, field, conflict_values
                    ) from exc
            raise
        except Exception:
            logger.exception(f"Error updating multiple {self.model_name} records")
            raise
            
    """
    DELETE
    """
    
    async def delete(self, item_id: int) -> bool:
        """
        Удалить запись по ID.

        Args:
            item_id (int): ID удаляемой записи.

        Returns:
            bool: True, если запись удалена, иначе False.

        Raises:
            Exception: При ошибке удаления.
        """
        
        logger.info(f"Deleting {self.model_name} with id={item_id}")
        
        try:
            deleted = await self.repo.delete(item_id)
            if deleted:
                logger.info(f"{self.model_name} with id={item_id} deleted")
            else:
                logger.warning(f"{self.model_name} with id={item_id} not found for deletion")
            return deleted
        except Exception as e:
            logger.exception(f"Error deleting {self.model_name} with id={item_id}: {e}")
            raise
