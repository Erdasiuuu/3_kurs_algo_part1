"""Композиции и воспроизведение кольцевого плейлиста."""
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from linked_list import LinkedList, LinkedListItem


@dataclass(frozen=True)
class Composition:
    """Аудиофайл и его отображаемое имя."""
    path: Path

    def __post_init__(self) -> None:
        """Привести путь к аудиофайлу к типу Path."""
        object.__setattr__(self, "path", Path(self.path))

    @property
    def title(self) -> str:
        """Имя файла без расширения."""
        return self.path.stem


class PlayList(LinkedList):
    """Именованный список с указателем воспроизведения."""
    def __init__(self, name: str, play: Callable[[Composition], None] | None = None) -> None:
        """Создать пустой именованный плейлист.

        Args:
            name: Название плейлиста.
            play: Необязательная функция запуска выбранной композиции.
        """
        super().__init__()
        self.name = name
        self.current_node = None
        self._play = play

    @property
    def current(self) -> Composition | None:
        """Текущая композиция."""
        if self.current_node is not None:
            return self.current_node.data
        return None

    def play_all(self, item: LinkedListItem) -> Composition:
        """Начать воспроизведение с выбранного узла.

        Args:
            item: Узел с композицией из этого плейлиста.

        Returns:
            Выбранная композиция.

        Raises:
            ValueError: Переданный узел отсутствует в плейлисте.
        """
        if not any(node is item for node in self):
            raise ValueError("Трек отсутствует в плейлисте")
        self.current_node = item
        if self._play is not None:
            self._play(item.data)
        return item.data

    def next_track(self) -> Composition | None:
        """Перейти к следующей композиции.

        Returns:
            Следующая композиция или None, если текущая позиция не задана.
        """
        if self.current_node is not None:
            return self.play_all(self.current_node.next_item)
        return None

    def previous_track(self) -> Composition | None:
        """Перейти к предыдущей композиции.

        Returns:
            Предыдущая композиция или None, если текущая позиция не задана.
        """
        if self.current_node is not None:
            return self.play_all(self.current_node.previous_item)
        return None

    def remove_node(self, node: LinkedListItem) -> None:
        """Удалить узел.

        Args:
            node: Узел этого плейлиста. Если он текущий, позиция перейдёт к следующему узлу,
                а в опустевшем списке сбросится.
        """
        if node is self.current_node:
            self.current_node = node.next_item if len(self) > 1 else None
        super().remove_node(node)
