const labels={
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
