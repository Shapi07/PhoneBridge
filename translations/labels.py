from PySide6.QtWidgets import QAbstractButton, QLabel, QLineEdit, QPlainTextEdit

strings = """Approval required|Нужно подтверждение|Растау қажет
Protected for 30 days|Корзина защищена от очистки 30 дней|Себет 30 күн бойы тазалаудан қорғалған
Clear older than 30 days|Очистить старше 30 дней|30 күннен асқандарды жою
Permanently delete items older than 30 days?|Удалить навсегда файлы старше 30 дней из корзины?|Себеттегі 30 күннен асқан файлдарды біржола жою керек пе?
Open automatic backups|Открыть резервные копии|Сақтық көшірмелерді ашу
4G/5G · Connect both devices to Tailscale, then select Tailscale above.|4G/5G · Подключите оба устройства к Tailscale и выберите Tailscale в списке выше.|4G/5G · Екі құрылғыны да Tailscale желісіне қосып, жоғарыдағы тізімнен Tailscale таңдаңыз.
HTTP is unencrypted and disables automatic login on Wi-Fi. Continue?|HTTP не шифрует данные. Автовход по Wi-Fi отключится. Продолжить?|HTTP деректерді шифрламайды. Wi-Fi арқылы автоматты кіру өшеді. Жалғастыру керек пе?
Phone offline access · Open My Storage on your phone and save files over HTTPS. For HTTP, use Downloads.|Офлайн на телефоне · По HTTPS выберите файлы в разделе «Хранилище». По HTTP скачайте их в «Файлы».|Телефонда офлайн · HTTPS арқылы «Қойма» бөлімінде файлдарды сақтаңыз. HTTP үшін файлдарды жүктеп алыңыз.
Transfer only|Только обмен|Тек алмасу
Saved devices · Automatic connection|Сохранённые устройства · Автоподключение|Сақталған құрылғылар · Автоматты қосылу
Forget device|Забыть устройство|Құрылғыны ұмыту
Forget this device and disconnect its sessions?|Забыть устройство и отключить все его сеансы?|Құрылғыны ұмытып, барлық сеанстарын ажырату керек пе?
Start Connection|Подключить|Қосу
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
Allow grants access to shared files, text and uploads. Allow storage also opens the whole library.|«Разрешить» открывает обмен файлами и текстом. «Открыть хранилище» даёт доступ ко всей библиотеке.|«Рұқсат беру» файлдар мен мәтін алмасуды қосады. Қоймаға рұқсат бүкіл кітапхананы ашады.
Local only. No password recovery. Locks after five minutes or when you leave.|Только на ПК. Пароль восстановить нельзя. Блокировка через пять минут или при выходе из раздела.|Тек компьютерде. Құпиясөз қалпына келмейді. Бес минуттан кейін немесе бөлімнен шыққанда құлыпталады.
Password|Пароль|Құпиясөз
Repeat password|Повторите пароль|Құпиясөзді қайталаңыз
Create vault|Создать сейф|Сейф ашу
Unlock|Разблокировать|Құлыпты ашу
Lock|Заблокировать|Құлыптау
Wrong password or damaged vault|Неверный пароль или повреждённый сейф|Құпиясөз қате немесе сейф зақымданған
Use matching passwords of 12+ characters|Пароли должны совпадать и содержать от 12 символов|Құпиясөздер бірдей және кемінде 12 таңбалы болуы керек
Save an unencrypted copy outside the vault?|Сохранить незашифрованную копию вне сейфа?|Шифрланбаған көшірмені сейфтен тыс сақтау керек пе?
Import creates an encrypted copy. The original stays in its current location.|Импорт создаёт зашифрованную копию. Оригинал остаётся на месте.|Импорт шифрланған көшірме жасайды. Түпнұсқа орнында қалады.
Permanently delete the encrypted copy?|Удалить зашифрованную копию безвозвратно?|Шифрланған көшірме біржола жойылсын ба?
Choose a folder outside My Storage|Выберите папку за пределами хранилища|Қоймадан тыс қалтаны таңдаңыз
Export certificate|Экспорт сертификата|Сертификатты экспорттау
Choose parent directory|Выберите родительскую папку|Негізгі қалтаны таңдаңыз
Storage · switching folders leaves existing files in place|Смена папки не переносит существующие файлы|Қалта өзгергенде файлдар орнында қалады
Optional PIN · stored locally|Необязательный PIN хранится локально|Қосымша PIN жергілікті сақталады
Random PIN · 5 minutes|Случайный PIN на 5 минут|5 минуттық кездейсоқ PIN
Use six digits|Введите шесть цифр|Алты сан енгізіңіз
Reset settings?|Сбросить настройки?|Баптаулар қалпына келтірілсін бе?
HTTP is unencrypted. Allow PhoneBridge only on a trusted private network. If unreachable check Wi-Fi isolation and Windows Firewall.|HTTP не шифрует данные. Используйте доверенную частную сеть. При сбоях проверьте изоляцию Wi-Fi и брандмауэр Windows.|HTTP деректерді шифрламайды. Сенімді жеке желіні пайдаланыңыз. Wi-Fi оқшаулауын және Windows брандмауэрін тексеріңіз.
Allow browsing, downloading and adding files throughout My Storage?|Разрешить просмотр, скачивание и добавление файлов во всём хранилище?|Бүкіл қоймадағы файлдарды көруге, жүктеп алуға және қосуға рұқсат бересіз бе?
Delete history records only?|Удалить только записи истории?|Тек тарих жазбаларын жою керек пе?
Permanently delete everything in Recycle Bin?|Безвозвратно удалить всё содержимое корзины?|Себеттегі барлығын біржола жою керек пе?
Restore missing files only?|Восстановить только отсутствующие файлы?|Тек жетіспейтін файлдар қалпына келтірілсін бе?
Update PhoneBridge Backup here? Changed backup files will be replaced.|Обновить PhoneBridge Backup здесь? Изменённые копии будут заменены.|PhoneBridge Backup осы жерде жаңартылсын ба? Өзгерген көшірмелер ауыстырылады.
Delete album links?|Удалить альбом, сохранив файлы?|Файлдарды сақтап, альбомды жою керек пе?
Connection request · Devices|Запрос подключения · Устройства|Қосылу сұрауы · Құрылғылар
Network or port unavailable · Check Settings and Windows Firewall|Сеть или порт недоступны. Проверьте настройки и брандмауэр Windows|Желі немесе порт қолжетімсіз. Баптауларды және Windows брандмауэрін тексеріңіз
Network unavailable · Settings|Сеть недоступна · Настройки|Желі қолжетімсіз · Баптаулар
Storage unavailable. Select a folder in Settings.|Хранилище недоступно. Выберите папку в настройках.|Қойма қолжетімсіз. Баптаулардан қалтаны таңдаңыз.
Device name|Имя устройства|Құрылғы атауы
Name|Имя|Атауы
Folder name|Имя папки|Қалта атауы
Album name|Название альбома|Альбом атауы
Choose album|Выберите альбом|Альбомды таңдаңыз
Dark|Тёмная|Қараңғы
Light|Светлая|Жарық
All|Все|Барлығы
Newest|Сначала новые|Алдымен жаңалары
Oldest|Сначала старые|Алдымен ескілері
Size|Размер|Өлшем
Capture date|Дата съёмки|Түсірілген күні
No transfers yet|Передач пока нет|Тасымалдар әлі жоқ
Offline|Не в сети|Желіде емес
● Online|● В сети|● Желіде
Starting|Запуск|Іске қосылуда
Pending|Ожидание|Күтуде
Connected|Подключено|Қосылған
Storage|Хранилище|Қойма
devices|устройств|құрылғы
files|файлов|файл
items|элементов|элемент
Date|Дата|Күні
Bytes|Байты|Байт
Device|Устройство|Құрылғы
Direction|Направление|Бағыт
Type|Тип|Түрі
Time (s)|Время (с)|Уақыт (с)
Status|Состояние|Күйі
Path|Путь|Жол
Original location|Исходное расположение|Бастапқы орны
Interrupted|Прервано|Үзілді
Scanning…|Сканирование…|Сканерлеу…
Categories · MB|Категории · МБ|Санаттар · МБ
Daily usage · MB|Объём по дням · МБ|Күнделікті көлем · МБ
Duplicates|Дубликаты|Көшірмелер
Backup history|История копирования|Сақтық көшірме тарихы
Recycle selected|В корзину|Себетке
Recycle selected copy?|Переместить копию в корзину?|Көшірмені себетке жіберу керек пе?
Date · destination · files|Дата · папка · файлы|Күні · қалта · файлдар
Copying…|Копирование…|Көшірілуде…
Potential savings|Можно освободить|Босатуға болады
Verified|Проверено|Тексерілді
Select a file first|Выберите файл|Файлды таңдаңыз
Select files to copy|Выберите файлы для копирования|Көшірілетін файлдарды таңдаңыз
Disk|Диск|Диск
Free|Свободно|Бос орын
Library|Медиатека|Кітапхана
Photos|Фото|Фотолар
Videos|Видео|Бейнелер
Documents|Документы|Құжаттар
Archives|Архивы|Мұрағаттар
Music|Музыка|Музыка
Volume|Громкость|Дыбыс деңгейі
Move to Recycle Bin?|Переместить в корзину?|Себетке жіберу керек пе?
Your Files. Your Devices. Your Storage.|Ваши файлы. Ваши устройства. Ваше хранилище.|Файлдарыңыз. Құрылғыларыңыз. Қоймаңыз."""


def apply(page, language):
    if language == "English":
        return
    lookup = {
        en: ru if language == "Русский" else kk
        for en, ru, kk in (s.split("|") for s in strings.splitlines())
    }
    from PySide6.QtWidgets import QTableWidget

    for table in page.findChildren(QTableWidget):
        for col in range(table.columnCount()):
            head = table.horizontalHeaderItem(col)
            if head:
                head.setText(lookup.get(head.text(), head.text()))
    for cls in (QAbstractButton, QLabel):
        for widget in page.findChildren(cls):
            if widget.text() in lookup:
                widget.setText(lookup[widget.text()])
    for cls in (QLineEdit, QPlainTextEdit):
        for widget in page.findChildren(cls):
            if widget.placeholderText() in lookup:
                widget.setPlaceholderText(lookup[widget.placeholderText()])


catalog = {
    en: (en, ru, kk)
    for en, ru, kk in (line.split("|") for line in strings.splitlines())
}


def tr(w, text):
    lang = w.cfg.get("lang", "English")
    return (
        catalog[text][["English", "Русский", "Қазақша"].index(lang)]
        if text in catalog
        else text
    )
