<!--@@BEGIN(MD)-->
# Сводная информация

- Район: {REGION}
- Заявленная категория: {CATEGORY_WORD}
- Организация: {CLUB}
- Руководитель: {LEADER}
- Участников по маршрутке: {PEOPLE_COUNT}
- Плановые сроки: {DATE_START_PLAN} — {DATE_END_PLAN}
- Заявленная протяжённость: {DISTANCE_PLAN} км
- Маршрутная книжка: {MARSH_CIPHER}
- Версия: {VERSION}, обновление {LAST_UPDATE}

TODO: детализировать раздел «Сводная информация», добавить проверенные фактические параметры.
<!--@@END(MD)-->
<!--@@BEGIN(TEX)-->
\begin{center}
Горный Турклуб МГУ, Москва

\Huge ОТЧЁТ

\large
о горном маршруте {CATEGORY_WORD} категории сложности

{REGION}, {YEAR} год

Руководитель: {LEADER}
\end{center}

TODO: детализировать титульный лист; уточнить фактические сроки и заключение МКК.
\newpage
<!--@@END(TEX)-->

$include source/chapters/01_reference.md

$include source/chapters/02_route.md

$include source/chapters/03_technical.md

$include source/chapters/04_equipment.md

$include source/chapters/05_finance.md

$include source/chapters/06_conclusions.md

$include source/chapters/07_sources.md

$include source/chapters/08_tools.md

