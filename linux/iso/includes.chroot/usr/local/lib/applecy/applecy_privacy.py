"""Offline privacy notice for the first-run wizard and Computer Settings."""
from applecy_ui import Gtk, label


SECTIONS = (
    (("Область действия", "Документ описывает мастер настройки и рабочий стол ApplecY в этой версии образа.",
      "Мастер создаёт локальную учётную запись. Для неё не нужны почта, телефон или соединение с интернетом."),
     ("Scope", "This notice covers setup and the ApplecY desktop in this image.",
      "Setup creates a local account. No email, phone number or internet connection is required.")),
    (("Имя и профиль", "Имя отображается при входе. Логин используется для прав доступа и имени домашней папки.",
      "Имена пользователей могут видеть другие пользователи компьютера. Можно указать псевдоним."),
     ("Names and profiles", "Your display name appears at sign-in. Your username identifies permissions and your home directory.",
      "Other users of the computer may see account names. You can use a nickname.")),
    (("Пароль и полномочия", "Мастер передаёт пароль локальной службе создания аккаунта. Система хранит проверочное значение пароля.",
      "Первый личный аккаунт получает права администратора. Пароль входа сам по себе не шифрует носитель."),
     ("Passwords and permissions", "Setup passes the password to a local account service. The system stores a password verifier.",
      "The first personal account has administrator privileges. A sign-in password alone does not encrypt the drive.")),
    (("Хранение на флешке", "Временный сеанс теряет изменения после перезагрузки. При включённом сохранении профиль и настройки остаются на носителе.",
      "Файлы, записанные на другие диски или сетевые ресурсы, могут сохраниться в обоих режимах."),
     ("Live storage", "Temporary session changes disappear on restart. With persistence enabled, profiles and settings remain on the drive.",
      "Files written to other disks or network shares may remain in either mode.")),
    (("Сеть и имя устройства", "Для подключения система может сохранять название Wi-Fi и ключ в профиле сети. Имя компьютера может быть видно в локальной сети.",
      "При доступе к сети служебные запросы могут передавать IP-адрес, сведения о подключении и DNS-запросы сетевым службам."),
     ("Networking", "The system may store a Wi-Fi name and key in a connection profile. The computer name may be visible on the local network.",
      "Network services may receive your IP address, connection information and DNS requests when online.")),
    (("Время и обновления", "Регион и часовой пояс задают формат и отображение времени. Часы могут синхронизироваться с серверами времени.",
      "При обновлении и установке программ зеркала пакетов получают IP-адрес и запросы файлов. Автообновления безопасности можно выбрать на шаге защиты."),
     ("Time and updates", "Region and time zone control the display of time. The clock may contact time servers.",
      "Package mirrors receive IP addresses and file requests during updates and installs. Setup offers optional automatic security updates.")),
    (("Браузер Velora", "Сайты получают адрес страницы, сетевые данные и отправленные формы. Поисковые запросы из адресной строки направляются в DuckDuckGo.",
      "Профиль браузера может сохранять cookie, кэш, данные сайтов, закладки и адреса вкладок. Очистка истории сеанса удаляет только список недавних страниц."),
     ("Velora browser", "Sites receive requested URLs, connection data and submitted forms. Searches from the address bar go to DuckDuckGo.",
      "The browser profile can store cookies, cache, site data, bookmarks and tab URLs. Clearing session history only clears the recent pages list.")),
    (("Камера, микрофон и местоположение", "Velora запрашивает разрешение, когда защищённый сайт просит доступ к камере, микрофону или местоположению.",
      "Можно отказаться. Другие приложения управляют этими возможностями по своим правилам."),
     ("Camera, microphone and location", "Velora asks for permission when a secure website requests camera, microphone or location access.",
      "You can decline. Other applications have their own access controls.")),
    (("Файлы и обмен", "Загрузки и распакованные файлы остаются в выбранной папке. Проверьте, кому доступен диск.",
      "При подключении к сетевой папке её сервер получает запросы и передаваемые файлы. Удаление локальной копии не удаляет серверную."),
     ("Files and sharing", "Downloads and extracted files remain in the chosen folder. Check who can access that drive.",
      "Network shares receive requests and transferred files. Removing a local copy does not delete the server copy.")),
    (("Пузырёк", "Текст, генерация ответов и озвучка обрабатываются локально. Пузырёк принимает ввод с клавиатуры.",
      "Во время работы доступны до восьми пар реплик и сообщённое имя. Для модели и голоса создаются временные файлы. Выключение помощника завершает диалог."),
     ("Bubble", "Text input, answer generation and speech synthesis run locally. Bubble uses typed input.",
      "While running, Bubble keeps up to eight exchanges and a supplied name. The model and voice use temporary files. Turning Bubble off ends the chat.")),
    (("Приложения сторонних разработчиков", "При запуске Discord, ChatGPT и других сетевых приложений данные могут передаваться их поставщикам.",
      "Правила аккаунтов, журналов и сроков хранения определяют соответствующие сервисы. Не отправляйте им пароль ApplecY."),
     ("Third-party applications", "Launching Discord, ChatGPT or other connected apps may send data to their providers.",
      "Each provider controls its accounts, logs and retention periods. Do not send them your ApplecY password.")),
    (("Уведомления и буфер обмена", "Текст уведомлений может отображаться на экране и в истории уведомлений. Учитывайте это при демонстрации экрана.",
      "Приложения могут получать скопированные данные при вставке. После копирования секрета замените его другим текстом."),
     ("Notifications and clipboard", "Messages may appear on screen and in notification history. Consider this when sharing your screen.",
      "Apps receive copied data when you paste it. Replace sensitive clipboard contents after use.")),
    (("Диагностика", "Системные службы могут записывать время событий, имена устройств, пути и сведения об ошибках в локальные журналы.",
      "Мастер не отправляет разработчику отчёт о регистрации. Перед публикацией снимков и журналов удаляйте личные данные."),
     ("Diagnostics", "Local service logs may contain event times, device names, file paths and error details.",
      "Setup does not send a registration report to the developer. Remove personal data before sharing screenshots or logs.")),
    (("Исправление и удаление", "Параметры профиля можно менять на устройстве. Для удаления файлов очистите также Корзину и проверьте резервные копии.",
      "Сброс ApplecY переключает область хранения. Старые данные могут остаться на носителе. Сброс не обеспечивает безопасного стирания."),
     ("Changes and deletion", "Change profile settings on the device. When removing files, also empty Trash and check backups.",
      "ApplecY reset switches the storage area. Old data can remain on the drive. Reset does not securely erase it.")),
    (("Вопросы и изменения", "Эту версию можно перечитать в параметрах системы. После обновления образа проверьте документ ещё раз.",
      "Технические вопросы можно направить через github.com/fffermse/ApplecY/issues при наличии доступа. Не публикуйте личные сведения. По данным сторонних сервисов обращайтесь к их поставщикам."),
     ("Questions and revisions", "Review this notice again in Computer Settings. Check for changes after updating the image.",
      "For technical questions use github.com/fffermse/ApplecY/issues if available. Do not post personal data. Contact third-party providers about their data.")),
)


def show(parent, translate):
    dialog = Gtk.Dialog(title="Privacy", transient_for=parent, modal=True, destroy_with_parent=True,
                        use_header_bar=True)
    dialog.set_default_size(670, 490)
    dialog.add_button(translate("Закрыть", "Close"), Gtk.ResponseType.CLOSE)
    box = dialog.get_content_area()
    box.set_spacing(10)
    box.set_border_width(15)
    title = label(translate("Политика конфиденциальности", "Privacy policy") + "  ·  ApplecY  1.0")
    title.get_style_context().add_class("aero-banner")
    box.add(title)
    search = Gtk.SearchEntry(placeholder_text=translate("Поиск по 15 разделам", "Search 15 sections"))
    box.add(search)
    scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
    box.pack_start(scroll, True, True, 0)
    sections = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin=10)
    scroll.add(sections)
    for index, pair in enumerate(SECTIONS, 1):
        heading, first, second = translate(*pair)
        group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        group.terms = " ".join((heading, first, second)).casefold().replace("ё", "е")
        header = label(f"{index}. {heading}")
        header.get_style_context().add_class("applecy-heading")
        group.add(header)
        for number, body in enumerate((first, second), 1):
            paragraph = label(f"{index}.{number}  {body}")
            paragraph.set_selectable(True)
            paragraph.set_max_width_chars(72)
            group.add(paragraph)
        sections.add(group)
    def filter_sections(entry):
        term = entry.get_text().strip().casefold().replace("ё", "е")
        for group in sections.get_children():
            group.set_visible(term in group.terms)
        scroll.get_vadjustment().set_value(0)
    search.connect("search-changed", filter_sections)
    dialog.connect("response", lambda widget, *_: widget.destroy())
    dialog.show_all()
    return dialog
