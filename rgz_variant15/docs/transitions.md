# Таблица переходов состояний заявления абитуриента

## Обозначения

- `applicant` — абитуриент.
- `secretary` — сотрудник приёмной комиссии.
- `committee` — приёмная комиссия.
- `system` — системное действие.
- Минимальный проходной балл для одобрения заявления — 140.
- Срок доработки документов — 10 дней.
- Срок представления оригинала — 7 дней.

## Переходы

| № | Исходное состояние | Действие | Роль | Условие | Новое состояние |
|---:|---|---|---|---|---|
| 1 | `submitted` | `start_check` | secretary | Заявление принято к проверке | `on_check` |
| 2 | `submitted` | `withdraw` | applicant | Заявление ещё не завершено | `withdrawn` |
| 3 | `on_check` | `check_documents` | secretary | Документы одобрены, проверка баллов ещё не завершена | `on_check` |
| 4 | `on_check` | `check_documents` | secretary | Документы отклонены, обе проверки завершены | `needs_revision` |
| 5 | `on_check` | `check_score` | committee | Баллы одобрены, проверка документов ещё не завершена | `on_check` |
| 6 | `on_check` | `check_score` | committee | Обе проверки одобрены | `ready_for_decision` |
| 7 | `on_check` | `check_score` | committee | Баллы отклонены, документы одобрены | `rejected` |
| 8 | `on_check` | `check_documents` или `check_score` | secretary или committee | Обе проверки завершены, документы отклонены | `needs_revision` |
| 9 | `on_check` | `withdraw` | applicant | Заявление ещё не завершено | `withdrawn` |
| 10 | `needs_revision` | `resubmit` | applicant | Документы повторно поданы | `on_check` |
| 11 | `needs_revision` | `expire_revision` | system | Истёк срок доработки | `expired` |
| 12 | `needs_revision` | `withdraw` | applicant | Заявление ещё не завершено | `withdrawn` |
| 13 | `ready_for_decision` | `approve` | committee | Количество баллов не менее 140 | `awaiting_original` |
| 14 | `ready_for_decision` | `reject` | committee | Указана причина отказа | `rejected` |
| 15 | `ready_for_decision` | `withdraw` | applicant | Заявление ещё не завершено | `withdrawn` |
| 16 | `awaiting_original` | `confirm_original` | secretary | Оригинал документа представлен | `awaiting_original` |
| 17 | `awaiting_original` | `enroll` | committee | `original_submitted = true` | `enrolled` |
| 18 | `awaiting_original` | `expire_original` | system | `original_submitted = false`, срок истёк | `expired` |
| 19 | `awaiting_original` | `withdraw` | applicant | Заявление ещё не завершено | `withdrawn` |

## Параллельные проверки

В состоянии `on_check` выполняются две независимые проверки:

1. Проверка документов (`check_documents`) сотрудником приёмной комиссии.
2. Проверка конкурсных баллов (`check_score`) приёмной комиссией.

Порядок завершения проверок не фиксирован. Заявление остаётся в состоянии `on_check`, пока хотя бы одна проверка имеет значение `pending`.

После завершения обеих проверок определяется результат:

- если `docs_check = rejected`, заявление переходит в `needs_revision`;
- если `docs_check = approved` и `score_check = rejected`, заявление переходит в `rejected`;
- если обе проверки имеют значение `approved`, заявление переходит в `ready_for_decision`.

При повторной подаче документов (`resubmit`) обе проверки сбрасываются в `pending`.

## Конечные состояния

- `enrolled` — зачислен;
- `rejected` — отказано;
- `withdrawn` — отозвано;
- `expired` — закрыто по сроку.

Из конечных состояний новые действия не выполняются.
