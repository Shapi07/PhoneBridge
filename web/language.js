const labels={
'Save folder offline':['Сохранить папку офлайн','Қалтаны офлайн сақтау'],
'Stop saving':['Остановить сохранение','Сақтауды тоқтату'],
'Include all subfolders, ignoring filters? Uses data and phone storage.':['Сохранить все подпапки без учёта фильтров? Будут расходоваться трафик и память телефона.','Сүзгілерді елемей, барлық ішкі қалталарды сақтау керек пе? Интернет трафигі мен телефон жады жұмсалады.'],
'Scanning folder…':['Читаю содержимое папки…','Қалта тексерілуде…'],
'Stopped':['Остановлено','Тоқтатылды'],
'Folder is empty':['Папка пуста','Қалта бос'],
'Remove all offline copies':['Удалить все офлайн-копии','Барлық офлайн көшірмені жою'],
'Delete all offline copies in this browser?':['Удалить все офлайн-копии в этом браузере?','Осы браузердегі барлық офлайн көшірмені жою керек пе?'],
'Offline copies cleared':['Офлайн-копии удалены','Офлайн көшірмелер жойылды'],
'On this phone':['На этом телефоне','Осы телефонда'],
'PC offline':['Компьютер не в сети','Компьютер желіде емес'],
'Available offline':['Доступно офлайн','Офлайн сақтау'],
'Saved on phone':['Сохранено на телефоне','Телефонда сақталды'],
'Remove copy':['Удалить копию','Көшірмені жою'],
'Remove from this phone only?':['Удалить копию только с этого телефона?','Көшірмені тек осы телефоннан жою керек пе?'],
'Only selected copies are available without the PC. Anyone using this browser can open them.':['Без ПК доступны только выбранные копии. Их может открыть любой пользователь этого браузера.','Компьютерсіз тек таңдалған көшірмелер қолжетімді. Оларды осы браузердің кез келген пайдаланушысы аша алады.'],
'Save to Files':['Сохранить в «Файлы»','Файлдарға сақтау'],
'Use HTTPS for offline mode or save to Files.':['Для офлайн-режима включите HTTPS или скачайте файл в «Файлы».','Офлайн режимі үшін HTTPS қосыңыз немесе файлды жүктеп алыңыз.'],
'Not enough space':['Недостаточно памяти','Жад жеткіліксіз'],
'Could not save. Check connection and space.':['Не удалось сохранить. Проверьте сеть и свободное место.','Сақтау мүмкін болмады. Желіні және бос орынды тексеріңіз.'],
'Update failed. Kept local copy.':['Обновить не удалось. Предыдущая копия сохранена.','Жаңарту мүмкін болмады. Бұрынғы көшірме сақталды.'],
'Updated':['Обновлено','Жаңартылды'],
'Connect to PC':['Подключиться к ПК','Компьютерге қосылу'],
'Connect':['Подключить','Қосу'],
'Unencrypted HTTP · Trusted Wi-Fi only':['HTTP без шифрования · Только доверенная сеть Wi-Fi','HTTP шифрланбаған · Тек сенімді Wi-Fi'],
'Send Files':['Отправить файлы','Файлдарды жіберу'],
'Receive Files':['Получить файлы','Файлдарды алу'],
'Cancel queue':['Отменить очередь','Кезекті тоқтату'],
'Pause':['Пауза','Кідірту'],
'Resume':['Продолжить','Жалғастыру'],
'My Storage':['Хранилище','Қойма'],
'Search files':['Поиск файлов','Файлдарды іздеу'],
'↑ Parent':['↑ Вверх','↑ Жоғары'],
'New folder':['Новая папка','Жаңа қалта'],
'Send Text':['Отправить текст','Мәтін жіберу'],
'Text or link':['Текст или ссылка','Мәтін немесе сілтеме'],
'Send':['Отправить','Жіберу'],
'Session history':['История сеанса','Сеанс тарихы'],
'Disconnect':['Отключиться','Ажырату'],
'Close':['Закрыть','Жабу'],
'Check PIN or retry later':['Проверьте PIN или повторите позже','PIN кодын тексеріңіз немесе кейінірек қайталаңыз'],
'Waiting for PC approval…':['Ожидание подтверждения на ПК…','Компьютердің растауын күтуде…'],
'Disconnected':['Соединение прервано','Байланыс үзілді'],
'All':['Все','Барлығы'],
'★ Favorites':['★ Избранное','★ Таңдаулылар'],
'Cancelled':['Отменено','Тоқтатылды'],
'Connection lost':['Связь потеряна. Выберите файл повторно для продолжения.','Байланыс үзілді. Жалғастыру үшін файлды қайта таңдаңыз.'],
'View':['Открыть','Ашу'],
'Unsupported format. Download original.':['Формат не поддерживается. Скачайте оригинал.','Пішім қолдау таппады. Түпнұсқаны жүктеп алыңыз.'],
'Folder name':['Имя папки','Қалта атауы'],
'requested':['запрошено','сұралды'],
' · requested':[' · запрошено',' · сұралды'],
' s':[' с',' с'],
'Transfer error':['Ошибка передачи','Тасымалдау қатесі'],
'Your Files. Your Devices. Your Storage.':['Ваши файлы. Ваши устройства. Ваше хранилище.','Файлдарыңыз. Құрылғыларыңыз. Қоймаңыз.']
}
const languages=['en','ru','kk']
let lang=navigator.language.slice(0,2)
try{lang=localStorage.getItem('pb-language')||lang}catch{}
if(!languages.includes(lang))lang='en'
const t=text=>labels[text]?.[languages.indexOf(lang)-1]||text
document.documentElement.lang=lang
const bindings=[]
const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT)
while(walk.nextNode()){
 const n=walk.currentNode,original=n.nodeValue.trim()
 if(Object.hasOwnProperty.call(labels,original))bindings.push(()=>n.nodeValue=t(original))
}
document.querySelectorAll('[placeholder]').forEach(el=>{
 const original=el.placeholder
 bindings.push(()=>el.placeholder=t(original))
})
const language=document.querySelector('#language')
function translate(){
 language.value=lang
 document.documentElement.lang=lang
 bindings.forEach(fn=>fn())
 if(location.protocol==='https:')document.querySelector('small').textContent='HTTPS · TLS'
}
language.onchange=()=>{
 lang=language.value
 try{localStorage.setItem('pb-language',lang)}catch{}
 translate()
 if(document.querySelector('#tags').options.length){
 document.querySelector('#tags').options[0].text=t('All')
 document.querySelector('#tags').options[1].text=t('★ Favorites')
 }
}
translate()
