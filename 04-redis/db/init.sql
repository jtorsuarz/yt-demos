-- The tournament of the video: every match played, one row each.
CREATE TABLE partidas (
  id      BIGSERIAL PRIMARY KEY,
  jugador TEXT    NOT NULL,
  puntos  INTEGER NOT NULL
);

-- 2 million invented matches between 200 players, so that adding up every player's points takes
-- a noticeable time, as in the video. The times the demo prints are measured on your machine.
INSERT INTO partidas (jugador, puntos)
SELECT 'jugador_' || (1 + floor(random() * 200))::int, floor(random() * 4)::int
FROM generate_series(1, 2000000);

-- Jaime, the player of the semifinal in the video: seeded 2 points behind the leader, so that one
-- 3-point win (`partida` or `puntos` in demo.py) puts him first, as in the video.
INSERT INTO partidas (jugador, puntos)
SELECT 'Jaime', MAX(total) - 2
FROM (SELECT SUM(puntos) AS total FROM partidas GROUP BY jugador) AS totales;

ANALYZE partidas;
