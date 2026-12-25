<!--@@BEGIN(MD)-->
# Сводная информация

- Район: {REGION}
- Заявленная категория: {CATEGORY_WORD}
- Организация: {CLUB}
- Руководитель: {LEADER}
- Участников по маршрутке: {PEOPLE_COUNT}
- Фактические сроки: {DATE_START}\т {DATE_END}
- Активная часть: {DATE_ACTIVE_START}\т {DATE_ACTIVE_END} ({DURATION_ACTIVE}~дней)
- Плановые сроки: {DATE_START_PLAN}\т {DATE_END_PLAN}
- Заявленная протяжённость: {DISTANCE_PLAN}~км
- Пройдено {DISTANCE_ALL}~км (в~зачёт {DISTANCE_RATED}~км)
- Маршрутная книжка: {MARSH_CIPHER}
- Версия: {VERSION}, обновление {LAST_UPDATE}

TODO: детализировать раздел «Сводная информация», добавить проверенные фактические параметры.
<!--@@END(MD)-->
<!--@@BEGIN(TEX)-->
\newcommand{\reporttitle}{Высокий Алай, {YEAR}, {CATEGORY_WORD}\nobreakspace{}к.с., {LEADER_SHORT}}

\begin{center}
Федерация спортивного туризма России

Федерация спортивного туризма\nobreakspace{}-- объединение туристов Москвы

Горный Турклуб МГУ им. М. В. Ломоносова
\end{center}

\vfill

\begin{center}
\Huge ОТЧЁТ
\end{center}

\vskip6pt

\begin{center}
\large
о прохождении горного спортивного туристского маршрута \\
{CATEGORY_WORD}\nobreakspace{}категории сложности \\
по Высокому Алаю (Памиро-Алай) \\
в период с {DATE_START} по {DATE_END}\nobreakspace{}года
\end{center}

\vskip24pt

\begin{center}
Маршрутная книжка №\nobreakspace{}\textbf{{MARSH_CIPHER}} \\
Руководитель группы \textbf{Вельтищев\,М.\,Н.} \\
E-mail: \texttt{dichlofos-mv@yandex.ru}
\end{center}

\vskip24pt

\hbox to \textwidth{\hfil\begin{minipage}{0.47\linewidth}
Маршрутно-квалификационная комиссия Горного турклуба МГУ им.\,М.\,В.\,Ломоносова
рассмотрела отчёт и считает, что маршрут может быть зачтён
руководителю и всем участникам {CATEGORY_WORD}\nobreakspace{}категорией сложности,
кроме Хачатурова Владимира.\par

\vskip12pt

Отчет использовать в библиотеке Горного турклуба МГУ им.\,М.\,В.\,Ломоносова.\par

\vskip12pt

\hbox to \textwidth{\hfil Председатель МКК \verb"_________________"}
\hbox to \textwidth{\hfil \phantom{Председатель МКК} (Зеленцов\,Д.\,Ю.)}

\end{minipage}}

\vskip24pt


\vskip24pt


\vfill
\vfill

\begin{center}
Москва, {YEAR}\nobreakspace{}г.
\end{center}
\thispagestyle{empty}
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

