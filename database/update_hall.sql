UPDATE academy_spaces
SET title = 'Главный зал',
    subtitle = 'Main Hall',
    description = 'Отсюда открываются уроки, грамматика и тренировка.'
WHERE code = 'hall';

UPDATE academy_spaces
SET description = 'Имя, образ и языки ученика.'
WHERE code = 'residence';
