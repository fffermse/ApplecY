"""Create empty documents without overwriting an existing file."""
import json
from applecy_office import blank

from applecy_ui import Gtk, ask_text, tr
from gi.repository import Gio, GLib


def templates():
    return (
        (tr("Документ Folio", "Folio document"), tr("Документ", "Document"), ".folio",
         json.dumps({"format": "ApplecY Folio 1", "text": "", "spans": []}).encode("utf-8")),
        (tr("Документ Writer", "Writer document"), tr("Документ", "Document"), ".odt", blank("text")),
        (tr("Таблица Calc", "Calc spreadsheet"), tr("Таблица", "Spreadsheet"), ".ods", blank("spreadsheet")),
        (tr("Презентация Impress", "Impress presentation"), tr("Презентация", "Presentation"), ".odp", blank("presentation")),
        (tr("Текстовый документ", "Text document"), tr("Заметка", "Note"), ".txt", b""),
        ("Markdown", tr("Заметка", "Note"), ".md", b""),
    )


def create(parent, folder, template):
    title, default, extension, contents = template
    name = ask_text(parent, title, tr("Имя файла", "File name"), default)
    if name is None:
        return None
    name = name.strip()
    if not name or name in {".", ".."} or "/" in name:
        raise ValueError(tr("Укажите допустимое имя файла.", "Enter a valid file name."))
    if not name.lower().endswith(extension):
        name += extension
    document = folder.get_child(name)
    stream = document.create(Gio.FileCreateFlags.NONE, None)
    try:
        try:
            stream.write_all(contents, None)
        finally:
            stream.close(None)
    except GLib.Error:
        try:
            document.delete(None)
        except GLib.Error:
            pass
        raise
    return document


def show_create_error(parent, text):
    alert = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=Gtk.MessageType.ERROR,
                              buttons=Gtk.ButtonsType.CLOSE, text=text)
    alert.run()
    alert.destroy()
