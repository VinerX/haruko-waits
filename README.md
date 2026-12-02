<div align="center">

# Харуко ждёт · Haruko Waits

**3D психологическая аниме-история от первого лица в браузере (Three.js + WebGL 2 + Rapier3D + Web Audio)**  
*3D first-person psychological anime adventure running natively in the browser with full RU/EN localization and dual voice acting*

<p>
  <a href="https://github.com/deqwreew-oss/haruko-waits/releases/tag/v1.0.0">
    <img src="https://img.shields.io/badge/Download-Haruko--Zhdet.html%20(181.75%20MB)-ff7ea8?style=for-the-badge&logo=github" alt="Download Release v1.0.0">
  </a>
  <img src="https://img.shields.io/badge/Three.js-WebGL%202-8b5cf6?style=for-the-badge" alt="Three.js WebGL 2">
  <img src="https://img.shields.io/badge/Lang-RU%20%7C%20EN%20(Text%20%2B%20Voice)-f472b6?style=for-the-badge" alt="RU & EN">
</p>

<img src="docs/screenshots/hero-menu.jpg" alt="Харуко ждёт — Главное меню (живой 3D-рендер)" width="100%">

</div>

---

## Скачать готовую игру / Download Standalone Game

Готовый автономный однофайловый билд **`Haruko-Zhdet.html`** (`~181.75 МБ`, работает полностью офлайн — достаточно открыть двойным кликом в браузере) прикреплён к релизу:

- **[GitHub Release v1.0.0 — Скачать Haruko-Zhdet.html](https://github.com/deqwreew-oss/haruko-waits/releases/tag/v1.0.0)**

*(В самом репозитории лежат распакованные исходники и все 481 ресурс по отдельности — каждый файл меньше 40 МБ.)*

---

## Рендеры из игры / In-Game Renders

*Все кадры сняты напрямую в реальном времени из финальной сборки игры на пресете графики **Макс. / Max**.*

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/living-day.jpg" alt="Уютная гостиная и Харуко днём" width="100%"><br>
      <sub><b>Глава 1 · Гостиная и Харуко</b> — солнечный пастельный день, исправленная футболка <code>home_fixed</code></sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/living-horror.jpg" alt="Контрастный хоррор-режим квартиры" width="100%"><br>
      <sub><b>Контраст · Изнанка и глитч-окна</b> — переход от уюта к психологическому триллеру</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/bedroom.jpg" alt="Спальня Харуко и вид из окна" width="100%"><br>
      <sub><b>Спальня Харуко</b> — туалетный столик, детальный интерьер и вид на город за окном</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/corridor.jpg" alt="Бесконечный коридор" width="100%"><br>
      <sub><b>Глава 5 · Бесконечный коридор</b> — лиминальная перспектива и мягкое запечённое освещение</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/dreamcore.jpg" alt="Сюрреалистичный мир Dreamcore" width="100%"><br>
  <sub><b>Дримкор · Последнее сохранение</b> — парящие фрагменты квартиры, арка из сакуры и остановленные часы 17:40</sub>
</p>

---

## Особенности / Features

- **Графика и оптимизация / Graphics & Performance:**
  - Чёткий пресет **Макс. / Max** по умолчанию (`pixelRatio: 2`, тени `4096/1024`, `4x MSAA`, `5` bloom mips, `SSAO`) + оригинальный **Высокое / High**, а также **Среднее / Низкое**.
  - Оптимизации FPS без потери качества (куллинг отражений зеркала, пропуск отключённых пост-проходов, быстрый расчёт глубины, троттлинг на паузе) + ползунок **Масштаба рендера** (`50%–100%`) и счётчик **FPS**.
- **Полная локализация RU / EN:**
  - Мгновенное переключение **RU | EN** прямо в главном меню, меню паузы и настройках (интерфейс, субтитры, записки, главы, инвентарь, 2D-режим и 3D-плакаты/надписи в комнатах).
- **Двойная озвучка (224 RU + 224 EN реплики):**
  - Оригинальная русская озвучка + полная английская озвучка через Fish Audio (`s2.1-pro-free`) с сохранением эмоций, ленивой распаковкой и синхронизацией губ под выбранный язык.
- **Исправления модели и физики Харуко:**
  - Выровненная посадка белой домашней футболки (`home_fixed`) с переносом 8 корректирующих морфов для движений рук.
  - Переписанная критически демпфированная физика волос (одинаковое плавное поведение на 30–240+ FPS, без «сдувания» при ходьбе и без дёрганья при повороте головы за игроком).

---

## Запуск распакованной версии локально / Run Unpacked Locally

Браузеры блокируют `fetch()` по протоколу `file://`, поэтому для распакованной версии нужен любой статический HTTP-сервер:

```bash
python -m http.server 8000
```

Затем откройте в браузере: `http://localhost:8000`

---

## Сборка однофайлового HTML / Pack Standalone Offline HTML

Чтобы собрать автономный `dist/Haruko-Zhdet.html` из распакованных исходников и ресурсов этого репозитория:

```bash
python tools/pack_singlefile.py
```

Готовый файл появится в `dist/Haruko-Zhdet.html`.

---

## Структура репозитория / Repository Layout

```text
haruko-waits/
├── index.html                   # Точка входа для запуска распакованной версии
├── src/
│   ├── style.css                # Стили UI и встроенные шрифты (SIL OFL)
│   ├── bootstrap.js             # Рантайм RU/EN локализации и распаковщик ресурсов
│   └── main.js                  # Движок, локации, сюжет, аудио, модель и физика
├── assets/
│   ├── bake/                    # 5 предрасчитанных GI-карт освещения (*.hkgi)
│   ├── haruko/                  # 3D-модель Харуко (haruko.glb) и текстуры (*.webp)
│   ├── voice/                   # 224 оригинальные русские реплики (*.mp3 + manifest.json)
│   └── voice_en/                # 224 английские реплики (*.mp3 + manifest.json)
├── docs/
│   └── screenshots/             # 6 реальных 3D-рендеров из финальной сборки игры
├── prompt/
│   └── MISIDEen_30k.md          # Исходный промпт создания игры (API-ключ скрыт)
└── tools/
    ├── pack_singlefile.py       # Сборщик автономного Haruko-Zhdet.html
    └── patches/                 # Исходники патчей (RU/EN, озвучка, футболка, волосы, FPS)
```

---

## Промпт создания / Creation Prompt

Оригинальный промпт, использованный для разработки игры, находится в [`prompt/MISIDEen_30k.md`](prompt/MISIDEen_30k.md) *(API-ключ Fish Audio заменён на плейсхолдер `<YOUR_FISH_AUDIO_API_KEY>`)*.
