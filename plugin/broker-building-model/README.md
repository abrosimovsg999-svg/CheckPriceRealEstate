# Building Model — плагин для брокера / plugin for brokers

**RU.** Плагин учит Claude и Codex строить интерактивную 3D-модель здания, на котором специализируется брокер: каждая квартира — кликабельная ячейка с данными реестра, этажи с назначением, район вокруг из OpenStreetMap, объявления и собственный сток брокера. Главное правило плагина: ничего не выдумывать — у каждого значения есть источник либо пометка «расчёт» или «реконструкция».

**EN.** A skill that makes Claude or Codex build an interactive 3D stacking model of one building for a real-estate broker, from official registries and the broker's own files, with sources and quality control. Nothing is invented: every value is sourced or labelled as computed / reconstructed.

## Что внутри / Contents

```
broker-building-model/
├── .claude-plugin/marketplace.json        ← каталог для установки в Claude Code
├── plugins/building-model/                ← сам плагин Claude Code
│   ├── .claude-plugin/plugin.json
│   ├── commands/build.md                  ← команда /building-model:build
│   └── skills/building-model/             ← навык (общий для Claude и Codex)
│       ├── SKILL.md                       ← инструкция для ИИ: 9 шагов
│       ├── scripts/                       ← fetch_osm, build_context, build_model, view_fit, qa
│       ├── assets/viewer.html             ← готовый 3D-просмотрщик
│       ├── references/                    ← форматы файлов, источники реестров, как искать раскладку
│       └── examples/burj-khalifa/         ← рабочий пример: 1 075 юнитов из открытого реестра DLD
├── building-model-skill.zip               ← тот же навык отдельным архивом для загрузки в приложение Claude
├── install.sh                             ← установка навыка в Claude Code и Codex одной командой
└── README.md
```

## Установка / Install

Сначала распакуйте архив. First unzip the archive.

### Claude Code (плагин, рекомендуется)

```bash
claude plugin marketplace add ./broker-building-model
```

```bash
claude plugin install building-model@broker-tools
```

Затем в Claude Code: `/building-model:build Название здания, город`.
На одну сессию без установки: `claude --plugin-dir ./broker-building-model/plugins/building-model`.

### Приложение Claude (claude.ai, desktop)

Settings → Capabilities → Skills → Upload skill → выберите `building-model-skill.zip`. Затем напишите в чате: «Построй 3D-модель здания … для брокера».

### Codex (OpenAI)

```bash
bash ./broker-building-model/install.sh
```

Скрипт копирует навык в `~/.agents/skills/building-model` (Codex) и в `~/.claude/skills/building-model` (Claude Code без плагина). В Codex вызовите `/skills` или наберите `$building-model` и название здания.

Вручную: скопируйте папку `plugins/building-model/skills/building-model` в `~/.agents/skills/` (Codex) или в `.agents/skills/` внутри репозитория.

## Что нужно от брокера / What the broker provides

1. Название здания, город, точка на карте.
2. Свои файлы: списки юнитов, выгрузки сделок, брошюры, планировки, сток, ссылки на объявления.
3. Решение, можно ли показывать контакты собственников (по умолчанию — нет, они не попадают в модель).

## Проверить на примере / Try the example

Нужны Python 3 и интернет (для OpenStreetMap). Из папки навыка:

```bash
cd broker-building-model/plugins/building-model/skills/building-model
```

```bash
python3 scripts/fetch_osm.py --lat 25.19720 --lon 55.27437 --radius 900 --out work/map.json
```

```bash
python3 scripts/build_context.py work/map.json --lat 25.19720 --lon 55.27437 --building-name "Burj Khalifa" --out site/context.json --footprint work/footprint.json
```

```bash
python3 scripts/build_model.py --units examples/burj-khalifa/units.csv --levels examples/burj-khalifa/levels.csv --footprint work/footprint.json --config examples/burj-khalifa/config.json --out site/model.json
```

```bash
cp assets/viewer.html site/index.html && python3 scripts/qa.py site/model.json --units examples/burj-khalifa/units.csv --allow-on-service 16001
```

```bash
cd site && python3 -m http.server 8000
```

Откройте http://localhost:8000 в браузере.

## Честные ограничения / Limits

- Реестр говорит, КАКИЕ квартиры есть, но не ГДЕ они на этаже. Положение на этаже — документ (key plan), реконструкция по фото из окон или схема; модель всегда показывает, какой из трёх уровней применён.
- В общем просмотрщике этаж рисуется по контуру здания из OpenStreetMap; ячейки — доля периметра по площади, а не точные стены.
- Высоты соседних зданий в OpenStreetMap частично оценочные.
- Порталы объявлений часто блокируют автоматический доступ и не показывают номера квартир; плагин не обходит блокировки.
- Пример Burj Khalifa — демонстрация конвейера на открытых данных, а не готовая модель.

Данные карты: © участники OpenStreetMap, ODbL.
