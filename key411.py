import visual
icons=visual.icons.copy()
icons["Кнопки"]="🎛"
for line in '''🏠 Меню
↩️ Назад
◀️ Ранее
▶️ Далее
⚡ На смену
🧰 Сервис
🏁 Заезд
📦 Курьер|Инвентарь
🎨 Покраска
🅿️ Парковка
🛞 Тюнинг
🛍 Базар 08
🏙 Город|Улицы
🧾 Выписка
💳 Финансы
💸 Перевод|Снять деньги
💵 Внести в банк|Прибыль
🍔 Купить еду
💧 Купить воду
🏅 Награда|Недельная награда
🎟 Промокод
📈 Карьера
🛡 Путь закон
🌙 Путь тень
⚖️ Суд|Репутация
📌 Поручение
🎯 Дело
🔔 Письма да
🔕 Письма нет
🔤 Без эмодзи
🙂 С эмодзи
🚙 Марки|Все модели
🛒 Купить
✅ Подтвердить|Выбрать|Надеть
❌ Отмена
🔐 Админ
🔎 Поиск
⭐ Избранное
📣 Разместить
🎵 Автозвук
🏆 Рейтинг авто
💎 Стиль
🔑 Выкупить
📚 Учёба
🤝 Соседи|Друзья
🛠 Улучшить'''.splitlines():
 icon,words=line.split(' ',1);icons.update(dict.fromkeys(words.split('|'),icon))
from functools import lru_cache
icons.update({'Опции':'⚙️','Зима':'🎄','Газета 08':'📰','Игроки':'👥','Модерация':'⚖️','Имущество':'🏡','Система':'⚙️','Акции':'🎁','Зимний сезон':'❄️','Поддержка':'📨','Дела дня':'📋','Прогресс':'🏆','Подарки':'🎁','Улицы':'🌃'})
@lru_cache(maxsize=512)
def paint(label,on):
 _,color=visual.style(label)
 if label in ('Профиль','Работа','Транспорт','Деньги','Жизнь','Общение','Элиста','Ещё','Админ','Меню'):color='primary'
 if label in ('Бонус','Прибыль','Награда','На смену'):color='positive'
 if label in ('Назад','Ранее','Далее'):color='secondary'
 if label in ('Бан','Изъять','Отказаться'):color='negative'
 icon=icons.get(label,'')
 if not icon and color in ('positive','negative'):icon='✅' if color=='positive' else '❌'
 if on and icon and len((icon+' '+label).encode('utf-16-le'))<=80:label=icon+' '+label
 if label=='🚘 Транспорт':label='🚘 Авто'
 return label.replace("Трудовая книжка","Стаж").replace("Центр занятости","Вакансии"),color

patterns=[
'Инвентарь Гардероб|Гараж Карьера|Репутация Награды|Достижения VIP|Настройки Меню',
'Гараж Автосалон|Госномера Рынок|Тюнинг Сервис|Такси Курьер Заезд|Меню',

'Банк Финансы Выписка|Предприятия Мои_фирмы|Прибыль Доход|Базар_08 Бизнес-клуб|Меню']
grids=[[[x.replace('_',' ') for x in line.split()] for line in p.split('|')] for p in patterns]
def layout(rows):
 def name(x):return x[0] if isinstance(x,tuple) else x
 entries={name(x):x for row in rows for x in row}
 if len(entries)==10==sum(map(len,rows)):
  for grid in grids:
   if all(k in entries for line in grid for k in line):return [[entries[k] for k in line] for line in grid]
 if {'Профиль','Работа','Бонус','Транспорт'}<=entries.keys():return rows
 out=[];room=10-len(rows)
 for row in rows:
  size=[len(name(x)) if name(x) not in ('Центр занятости','Трудовая книжка') else 8 for x in row]
  if room and len(row)>1 and max(size)>(12 if len(row)==2 else 7):
   split=1 if len(row)==2 or size[0]>12 else 2
   out.extend([row[:split],row[split:]]);room-=1
  else:out.append(row)
 return out
icons.update({'Подробнее':'📋','Кратко':'👤'})

icons.update({'Аптека':'💊','Купить аптечку':'🧰','Пластырь':'🩹','Лечиться':'❤️','Обзор':'📊','Игрок':'👤','Аптечки':'🧰','Энергия':'⚡','Здоровье':'❤️','Очки навыков':'⭐'})

icons.update({'Пагода':'⛩️','Степь':'🌾','Ферма':'🚜','Администрация':'🏛','Квартиры':'🏢','Дома':'🏠','Овцы':'🐑','Коровы':'🐄','Карта':'🗺'})
