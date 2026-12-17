from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True, kw_only=True)
class FieldChangeDTO:
    """
    Изменение одного поля записи.

    Attributes:
        name: Имя поля ORM-модели.
        value: Новое значение поля. Для допускающей NULL колонки
            значение None позволяет явно очистить поле.
    """

    name: str
    value: Any


@dataclass(frozen=True, kw_only=True)
class ItemUpdateDTO:
    """
    Изменения одной записи.

    Attributes:
        item_id: Значение первичного ключа id обновляемой записи.
        changes: Поля, которые нужно обновить у этой записи.
            Остальные поля сохраняют свои значения.
    """

    item_id: int
    changes: List[FieldChangeDTO]


@dataclass(frozen=True, kw_only=True)
class UpdateManyDTO:
    """
    Пакет изменений для записей одной ORM-модели.

    Attributes:
        items: Записи с изменениями. Каждый id может встречаться один раз.
    """

    items: List[ItemUpdateDTO]


@dataclass(frozen=True, kw_only=True)
class UpdateFieldDTO:
    """
    Подготовленные значения одной колонки для нескольких записей.

    Attributes:
        name: Имя колонки ORM-модели.
        values_by_id: Словарь, где ключ — id записи, а значение —
            новое значение этой колонки для записи.
    """

    name: str
    values_by_id: Dict[int, Any]


@dataclass(frozen=True, kw_only=True)
class PreparedUpdateManyDTO:
    """
    Проверенные данные для построения массового UPDATE.

    Attributes:
        item_ids: ID записей, у которых есть хотя бы одно изменение.
        fields: Изменения, сгруппированные по колонкам модели.
    """

    item_ids: List[int]
    fields: List[UpdateFieldDTO]