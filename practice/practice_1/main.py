"""Настольный MP3-плеер на Tkinter."""
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from pathlib import Path

import pygame
from pygame import mixer

from playlist import Composition, PlayList


class Tooltip:
    """Подсказка для мыши и клавиатурного фокуса."""
    def __init__(self, widget: tk.Widget, text: str) -> None:
        """Привязать подсказку к виджету.

        Args:
            widget: Виджет, который показывает подсказку при наведении или фокусе.
            text: Текст подсказки.
        """
        self.widget, self.text, self.window = widget, text, None
        for event in ("<Enter>", "<FocusIn>"):
            widget.bind(event, self.show)
        for event in ("<Leave>", "<FocusOut>"):
            widget.bind(event, self.hide)

    def show(self, _event: tk.Event) -> None:
        """Показать подсказку.

        Args:
            _event: Событие наведения или получения фокуса.
        """
        if self.window is not None:
            return
        self.window = tk.Toplevel(self.widget)
        self.window.wm_overrideredirect(True)
        label = tk.Label(self.window, text=self.text, relief="solid", borderwidth=1,
                         background="#ffffe0", foreground="#171717", padx=5, pady=2)
        label.pack()

        parent = self.widget.winfo_toplevel()
        gap = 4
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + gap
        left = parent.winfo_rootx()
        right = left + parent.winfo_width()
        bottom = parent.winfo_rooty() + parent.winfo_height()
        x = max(left, min(x, right - label.winfo_reqwidth()))
        if y + label.winfo_reqheight() > bottom:
            y = self.widget.winfo_rooty() - label.winfo_reqheight() - gap
        self.window.wm_geometry(f"+{x}+{y}")

    def hide(self, _event: tk.Event) -> None:
        """Скрыть подсказку.

        Args:
            _event: Событие ухода курсора или потери фокуса.
        """
        if self.window is not None:
            self.window.destroy()
            self.window = None


class Player:  # pylint: disable=too-many-instance-attributes
    """Окно и контроллер воспроизведения."""
    def __init__(self, root: tk.Tk) -> None:
        """Создать интерфейс и начальное состояние плеера.

        Args:
            root: Главное окно Tkinter.
        """
        self.root = root
        self.playlists: list[PlayList] = []
        self.selected: PlayList | None = None
        self.active: PlayList | None = None
        self.timer = None
        self.music = None
        root.title("Музыкальный плеер")
        root.geometry("760x480")
        body = tk.Frame(root)
        body.pack(fill="both", expand=True, padx=12, pady=12)
        left = tk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 12))
        right = tk.Frame(body)
        right.pack(side="left", fill="both", expand=True)
        tk.Label(left, text="Плейлисты").pack(anchor="w")
        toolbar = tk.Frame(left)
        toolbar.pack(anchor="w")
        self.button(toolbar, "+", "Создать плейлист", self.create_playlist).pack(side="left")
        self.button(toolbar, "−", "Удалить плейлист", self.delete_playlist).pack(side="left")
        self.lists = tk.Listbox(left, exportselection=False)
        self.lists.pack(fill="both", expand=True)
        self.lists.bind("<<ListboxSelect>>", self.select_playlist)
        self.heading = tk.Label(right, text="Выберите плейлист")
        self.heading.pack(anchor="w")
        toolbar = tk.Frame(right)
        toolbar.pack(anchor="w")
        self.button(toolbar, "+", "Добавить MP3", self.add_tracks).pack(side="left")
        tk.Label(toolbar, text="Добавить MP3").pack(side="left")
        self.tracks = tk.Listbox(right, exportselection=False)
        self.tracks.pack(fill="both", expand=True)
        self.tracks.bind("<<ListboxSelect>>", self.update_buttons)
        self.tracks.bind("<Double-Button-1>", self.play_selected)
        toolbar = tk.Frame(right)
        toolbar.pack(anchor="w")
        self.up = self.button(toolbar, "↑", "Переместить трек выше", lambda: self.move(-1))
        self.down = self.button(toolbar, "↓", "Переместить трек ниже", lambda: self.move(1))
        self.remove = self.button(toolbar, "−", "Убрать трек", self.remove_track)
        for button in (self.up, self.down, self.remove):
            button.pack(side="left")
        self.status = tk.Label(root, text="Сейчас играет: —")
        self.status.pack()
        controls = tk.Frame(root)
        controls.pack(pady=(0, 12))
        for symbol, hint, action in (("⏮", "Предыдущий трек", self.previous),
                                     ("▶", "Играть", self.play_selected),
                                     ("⏭", "Следующий трек", self.next),
                                     ("■", "Остановить воспроизведение", self.stop)):
            self.button(controls, symbol, hint, action).pack(side="left")
        self.update_buttons()
        root.protocol("WM_DELETE_WINDOW", self.close)

    @staticmethod
    def button(parent: tk.Widget, symbol: str, hint: str, action: object) -> tk.Button:
        """Создать кнопку с подсказкой.

        Args:
            parent: Родительский виджет.
            symbol: Символ на кнопке.
            hint: Текст подсказки.
            action: Функция, вызываемая при нажатии кнопки.

        Returns:
            Кнопка с привязанной подсказкой.
        """
        button = tk.Button(parent, text=symbol, command=action, width=4)
        Tooltip(button, hint)
        return button

    def create_playlist(self) -> None:
        """Создать именованный плейлист."""
        name = simpledialog.askstring("Новый плейлист", "Название:", parent=self.root)
        if name and name.strip():
            self.add_playlist(name.strip())

    def add_playlist(self, name: str) -> None:
        """Добавить и выбрать плейлист.

        Args:
            name: Название нового плейлиста.
        """
        playlist = PlayList(name)
        self.playlists.append(playlist)
        self.lists.insert("end", name)
        self.lists.selection_clear(0, "end")
        self.lists.selection_set(len(self.playlists) - 1)
        self.selected = playlist
        self.refresh()

    def select_playlist(self, _event: tk.Event) -> None:
        """Открыть выбранный плейлист.

        Args:
            _event: Событие изменения выделения в списке плейлистов.
        """
        selection = self.lists.curselection()
        if selection:
            self.selected = self.playlists[selection[0]]
            self.refresh()

    def delete_playlist(self) -> None:
        """Удалить выбранный плейлист."""
        selection = self.lists.curselection()
        if not selection:
            return
        index = selection[0]
        playlist = self.playlists[index]
        if len(playlist) and not messagebox.askyesno(
            "Удаление",
            f"Удалить плейлист «{playlist.name}»?",
            parent=self.root,
        ):
            return
        if playlist is self.active:
            self.stop()
        self.playlists.pop(index)
        self.lists.delete(index)
        self.selected = None
        if self.playlists:
            index = min(index, len(self.playlists) - 1)
            self.lists.selection_set(index)
            self.selected = self.playlists[index]
        self.refresh()

    def add_tracks(self) -> None:
        """Выбрать и добавить MP3-файлы."""
        paths = filedialog.askopenfilenames(
            parent=self.root,
            filetypes=[("MP3", "*.mp3"), ("Все файлы", "*")],
        )
        if not paths:
            return
        if self.selected is None:
            self.add_playlist("Мой плейлист")
        for path in paths:
            self.selected.append(Composition(Path(path)))
        self.refresh()

    def refresh(self, selected_index: int | None = None) -> None:
        """Обновить список треков.

        Args:
            selected_index: Индекс трека, который нужно выделить после обновления.
        """
        self.tracks.delete(0, "end")
        heading = "Выберите плейлист"
        if self.selected is not None:
            heading = self.selected.name
        self.heading.config(text=heading)
        if self.selected is not None:
            for node in self.selected:
                self.tracks.insert("end", node.data.title)
            if selected_index is not None and 0 <= selected_index < len(self.selected):
                self.tracks.selection_set(selected_index)
                self.tracks.see(selected_index)
        self.update_buttons()

    def update_buttons(self, _event: tk.Event | None = None) -> None:
        """Обновить доступность действий над треком.

        Args:
            _event: Событие изменения выделения трека, если метод вызван из интерфейса.
        """
        selection = self.tracks.curselection()
        index = selection[0] if selection else None
        self.up.config(state="normal" if index is not None and index > 0 else "disabled")
        self.down.config(state="normal" if index is not None and self.selected is not None
                         and index < len(self.selected) - 1 else "disabled")
        self.remove.config(state="normal" if index is not None else "disabled")

    def move(self, direction: int) -> None:
        """Переместить выбранный трек.

        Args:
            direction: Направление перемещения. Значение -1 сдвигает трек вверх, 1 — вниз.
        """
        selection = self.tracks.curselection()
        if self.selected is not None and selection:
            index = selection[0]
            if self.selected.move(self.selected[index], direction):
                self.refresh(index + direction)

    def remove_track(self) -> None:
        """Убрать выбранную строку."""
        selection = self.tracks.curselection()
        if self.selected is None or not selection:
            return
        index = selection[0]
        node = self.selected[index]
        playing = self.selected is self.active and node is self.active.current_node
        self.selected.remove_node(node)
        if playing:
            if self.active.current_node is None:
                self.stop()
            else:
                self.start(self.active, self.active.current_node)
        self.refresh(min(index, len(self.selected) - 1))

    def play_selected(self, _event: tk.Event | None = None) -> None:
        """Запустить выбранный или первый трек.

        Args:
            _event: Событие двойного щелчка по треку, если метод вызван из списка.
        """
        if self.selected is None or not self.selected:
            return
        selection = self.tracks.curselection()
        self.start(self.selected, self.selected[selection[0] if selection else 0])

    def cancel_timer(self) -> None:
        """Отменить проверку предыдущего запуска."""
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None

    def start(self, playlist: PlayList, node: object) -> None:
        """Запустить файл и включить проверку окончания.

        Args:
            playlist: Плейлист, из которого воспроизводится трек.
            node: Узел с выбранной композицией.
        """
        self.cancel_timer()
        if self.music is not None:
            self.music.stop()
        self.active = None
        self.status.config(text="Сейчас играет: —")
        try:
            if self.music is None:
                if not mixer.get_init():
                    mixer.init()
                self.music = mixer.music
            self.music.load(str(node.data.path))
            self.music.play()
        except (getattr(pygame, "error"), OSError) as error:
            messagebox.showerror(
                "Ошибка воспроизведения",
                f"{node.data.path.name}: {error}",
                parent=self.root,
            )
            return
        playlist.play_all(node)
        self.active = playlist
        self.status.config(text=f"Сейчас играет: {node.data.title} — {playlist.name}")
        self.timer = self.root.after(500, self.poll)

    def poll(self) -> None:
        """Перейти к следующему треку по окончании воспроизведения."""
        self.timer = None
        if self.active is None:
            return
        if self.music.get_busy():
            self.timer = self.root.after(500, self.poll)
        else:
            self.next()

    def next(self) -> None:
        """Запустить следующий трек звучащего плейлиста."""
        if self.active is not None and self.active.current_node is not None:
            self.start(self.active, self.active.current_node.next_item)

    def previous(self) -> None:
        """Запустить предыдущий трек звучащего плейлиста."""
        if self.active is not None and self.active.current_node is not None:
            self.start(self.active, self.active.current_node.previous_item)

    def stop(self) -> None:
        """Остановить звук и сбросить позицию."""
        self.cancel_timer()
        if self.music is not None:
            self.music.stop()
        if self.active is not None:
            self.active.current_node = None
        self.active = None
        self.status.config(text="Сейчас играет: —")

    def close(self) -> None:
        """Остановить воспроизведение и закрыть окно."""
        self.stop()
        self.root.destroy()


def main() -> None:
    """Запустить приложение."""
    root = tk.Tk()
    Player(root)
    root.mainloop()


if __name__ == "__main__":
    main()
