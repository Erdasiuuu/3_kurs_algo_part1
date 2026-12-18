"""Кольцевой двусвязный список."""
from __future__ import annotations
from typing import Any, Iterator


class LinkedListItem:
    """Узел с взаимными ссылками."""
    def __init__(self, data: Any = None) -> None:
        """Создать узел со свободными ссылками.

        Args:
            data: Значение, которое хранит узел.
        """
        self.data = data
        self._next_item = None
        self._previous_item = None

    @property
    def next_item(self) -> LinkedListItem | None:
        """Следующий узел."""
        return self._next_item

    @next_item.setter
    def next_item(self, value: LinkedListItem | None) -> None:
        """Установить ссылку на следующий узел.

        Args:
            value: Следующий узел, которому устанавливается обратная ссылка, или None.
        """
        self._next_item = value
        if value is not None:
            value.set_previous_link(self)

    @property
    def previous_item(self) -> LinkedListItem | None:
        """Предыдущий узел."""
        return self._previous_item

    @previous_item.setter
    def previous_item(self, value: LinkedListItem | None) -> None:
        """Установить ссылку на предыдущий узел.

        Args:
            value: Предыдущий узел, которому устанавливается обратная ссылка, или None.
        """
        self._previous_item = value
        if value is not None:
            value.set_next_link(self)

    def set_next_link(self, value: LinkedListItem | None) -> None:
        """Установить ссылку вперёд без изменения соседнего узла."""
        self._next_item = value

    def set_previous_link(self, value: LinkedListItem | None) -> None:
        """Установить ссылку назад без изменения соседнего узла."""
        self._previous_item = value

    def __repr__(self) -> str:
        """Вернуть представление узла со значением внутри."""
        return f"LinkedListItem({self.data!r})"

    def __eq__(self, other: Any) -> bool:
        """Сравнить узел с другим узлом или со значением.

        Args:
            other: Узел или значение для сравнения.

        Returns:
            True для того же объекта узла или равного хранимого значения.
        """
        if isinstance(other, LinkedListItem):
            return self is other
        return self.data == other

    __hash__ = None


class LinkedList:
    """Список с постоянным временем доступа к концам."""
    def __init__(self, first_item: LinkedListItem | None = None) -> None:
        """Создать пустой список или принять готовое кольцо.

        Args:
            first_item: Первый узел готового кольца или None для пустого списка.

        Raises:
            ValueError: Цепочка ссылок вперёд не замыкается на первый узел.
        """
        self.first_item = first_item
        self._length = 0
        self._cursor = None
        if first_item is not None:
            node = first_item
            seen = set()
            while id(node) not in seen:
                seen.add(id(node))
                self._length += 1
                node = node.next_item
                if node is None:
                    raise ValueError("Список должен быть замкнутым")
            if node is not first_item:
                raise ValueError("Список должен быть замкнутым на первый узел")

    @property
    def last(self) -> LinkedListItem | None:
        """Последний узел."""
        if self.first_item is not None:
            return self.first_item.previous_item
        return None

    def append_left(self, item: Any) -> LinkedListItem:
        """Добавить значение в начало.

        Args:
            item: Значение для нового узла.

        Returns:
            Добавленный узел.
        """
        node = self.append_right(item)
        self.first_item = node
        return node

    def append_right(self, item: Any) -> LinkedListItem:
        """Добавить значение в конец.

        Args:
            item: Значение для нового узла.

        Returns:
            Добавленный узел.
        """
        node = LinkedListItem(item)
        if self.first_item is None:
            node.next_item = node
            self.first_item = node
        else:
            self.last.next_item = node
            node.next_item = self.first_item
        self._length += 1
        return node

    def append(self, item: Any) -> LinkedListItem:
        """Добавить значение в конец.

        Args:
            item: Значение для нового узла.

        Returns:
            Добавленный узел.
        """
        return self.append_right(item)

    def remove_node(self, node: LinkedListItem) -> None:
        """Удалить известный узел.

        Args:
            node: Узел, принадлежащий этому списку.
        """
        if self._length == 1:
            self.first_item = None
        else:
            node.previous_item.next_item = node.next_item
            if node is self.first_item:
                self.first_item = node.next_item
        self._length -= 1
        node.next_item = None
        node.previous_item = None

    def remove(self, item: Any) -> None:
        """Удалить первое вхождение значения.

        Args:
            item: Значение, которое нужно удалить.

        Raises:
            ValueError: Значение отсутствует в списке.
        """
        for node in self:
            if node.data == item:
                self.remove_node(node)
                return
        raise ValueError(f"Значение отсутствует: {item!r}")

    def insert(self, previous: LinkedListItem, item: Any) -> LinkedListItem:
        """Вставить значение после указанного узла.

        Args:
            previous: Узел, после которого выполняется вставка.
            item: Значение для нового узла.

        Returns:
            Вставленный узел.

        Raises:
            ValueError: Узел previous отсутствует в списке.
        """
        if not any(node is previous for node in self):
            raise ValueError("Узел отсутствует в списке")
        node = LinkedListItem(item)
        following = previous.next_item
        previous.next_item = node
        node.next_item = following
        self._length += 1
        return node

    def move(self, node: LinkedListItem, direction: int) -> bool:
        """Переместить узел на соседнюю позицию.

        Args:
            node: Узел, который нужно переместить.
            direction: Направление перемещения. Значение -1 сдвигает узел к началу, 1 — к концу.

        Returns:
            True, если перестановка выполнена, иначе False.
        """
        if direction not in (-1, 1) or not any(item is node for item in self):
            return False
        if (direction == -1 and node is self.first_item) or (direction == 1 and node is self.last):
            return False
        left = node.previous_item if direction == -1 else node
        right = left.next_item
        before, after = left.previous_item, right.next_item
        if self._length == 2:
            self.first_item = right
        else:
            before.next_item = right
            right.next_item = left
            left.next_item = after
            if left is self.first_item:
                self.first_item = right
        return True

    def __len__(self) -> int:
        """Вернуть количество узлов в списке."""
        return self._length

    def __iter__(self) -> Iterator[LinkedListItem]:
        """Выполнить один обход кольца от первого узла.

        Yields:
            Узлы в прямом порядке.
        """
        node = self.first_item
        for _ in range(self._length):
            yield node
            node = node.next_item

    def __next__(self) -> LinkedListItem:
        """Продвинуть курсор прямого вызова next().

        Returns:
            Следующий узел текущего обхода.

        Raises:
            StopIteration: Текущий обход завершён. Следующий вызов начнёт новый обход.
        """
        if self._cursor is None:
            self._cursor = iter(self)
        try:
            return next(self._cursor)
        except StopIteration:
            self._cursor = None
            raise

    def __getitem__(self, index: int) -> LinkedListItem:
        """Найти узел по индексу.

        Args:
            index: Индекс узла. Отрицательный индекс отсчитывается от конца списка.

        Returns:
            Узел на указанной позиции.

        Raises:
            TypeError: Индекс не является целым числом.
            IndexError: Индекс выходит за границы списка.
        """
        if not isinstance(index, int):
            raise TypeError("Индекс должен быть целым числом")
        if index < 0:
            index += self._length
        if not 0 <= index < self._length:
            raise IndexError("Индекс вне списка")
        node = self.first_item
        for _ in range(index):
            node = node.next_item
        return node

    def __contains__(self, item: Any) -> bool:
        """Проверить наличие значения в списке.

        Args:
            item: Значение, которое нужно найти.

        Returns:
            True, если значение есть в списке, иначе False.
        """
        return any(node.data == item for node in self)

    def __reversed__(self) -> Iterator[LinkedListItem]:
        """Выполнить один обход кольца от последнего узла.

        Yields:
            Узлы в обратном порядке.
        """
        node = self.last
        for _ in range(self._length):
            yield node
            node = node.previous_item
