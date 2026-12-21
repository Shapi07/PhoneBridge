from PySide6.QtWidgets import QAbstractButton, QLabel, QLineEdit, QPlainTextEdit

strings = """Start Connection|Подключить|Қосу
Stop Connection|Остановить|Тоқтату
Devices|Устройства|Құрылғылар
Select files|Выбрать файлы|Файлдарды таңдау
Recent transfers|Последние передачи|Соңғы тасымалдар
＋    Drop files here to share with all approved devices|＋    Перетащите сюда файлы для всех одобренных устройств|＋    Барлық рұқсат етілген құрылғыларға файлдарды осында сүйреңіз
Shared with all approved devices|Доступно всем одобренным устройствам|Барлық рұқсат етілген құрылғыларға қолжетімді
+ Files|+ Файлы|+ Файлдар
Unshare|Убрать из раздачи|Бөлісуді тоқтату
Cancel selected transfer|Отменить передачу|Тасымалды тоқтату
Send text|Отправить текст|Мәтін жіберу
Clear text|Очистить текст|Мәтінді тазалау
Text or link|Текст или ссылка|Мәтін немесе сілтеме
Search files|Поиск файлов|Файлдарды іздеу
Search|Поиск|Іздеу
Allow|Разрешить|Рұқсат беру
Allow storage|Открыть хранилище|Қоймаға рұқсат беру
Reject|Отклонить|Қабылдамау
Disconnect|Отключить|Ажырату
Block|Заблокировать|Бұғаттау
Rename|Переименовать|Атын өзгерту
+ Album|+ Альбом|+ Альбом
Album|Альбом|Альбом
Cover|Обложка|Мұқаба
Delete|Удалить|Жою
Remove|Убрать|Алып тастау
↑ Parent|↑ Вверх|↑ Жоғары
+ Folder|+ Папка|+ Қалта
Import files|Импорт файлов|Файлдарды импорттау
Refresh|Обновить|Жаңарту
Share|Поделиться|Бөлісу
Move|Переместить|Жылжыту
Copy|Копировать|Көшіру
Export|Экспорт|Экспорт
Recycle|В корзину|Себетке
Open File Location|Открыть папку|Қалтаны ашу
Clear history|Очистить историю|Тарихты тазалау
Restore|Восстановить|Қалпына келтіру
Backup|Резервная копия|Сақтық көшірме
Empty bin|Очистить корзину|Себетті босату
Apply and restart server|Применить и перезапустить сервер|Қолдану және серверді қайта іске қосу
Reset settings|Сброс настроек|Баптауларды қалпына келтіру
Network|Сеть|Желі
Port|Порт|Порт
Windows startup|Автозапуск Windows|Windows іске қосылғанда ашу
Minimize to tray|Сворачивать в трей|Трейге жасыру
Notifications|Уведомления|Хабарландырулар
Sound|Звуки|Дыбыс
Choose disk / folder|Выбрать диск или папку|Диск немесе қалта таңдау
HTTP is unencrypted. Use trusted Wi-Fi only.|HTTP без шифрования. Используйте только доверенную сеть Wi-Fi.|HTTP шифрланбаған. Тек сенімді Wi-Fi желісін пайдаланыңыз.
Allow grants access to shared files, text and uploads. Allow storage also opens the whole library.|«Разрешить» открывает обмен файлами и текстом. «Открыть хранилище» даёт доступ ко всей библиотеке.|«Рұқсат беру» файлдар мен мәтін алмасуды қосады. Қоймаға рұқсат бүкіл кітапхананы ашады."""


def apply(page, language):
    if language == "English":
        return
    lookup = {
        en: ru if language == "Русский" else kk
        for en, ru, kk in (s.split("|") for s in strings.splitlines())
    }
    for cls in (QAbstractButton, QLabel):
        for widget in page.findChildren(cls):
            if widget.text() in lookup:
                widget.setText(lookup[widget.text()])
    for cls in (QLineEdit, QPlainTextEdit):
        for widget in page.findChildren(cls):
            if widget.placeholderText() in lookup:
                widget.setPlaceholderText(lookup[widget.placeholderText()])
