--find the drivers age in the races--
SELECT d.driverId, r.raceID
       TIMESTAMPDIFF(YEAR, d.dob, a.date) AS age
FROM drivers AS d, results AS r, races AS a
WHERE d.driverId = r.driverId
AND r.raceId = a.raceId

--look at the number of points a driver has won so far and the number of wins-- 
SELECT
    d.driverId,
    a.raceId,
    a.year,
    a.round,
    COALESCE((
        SELECT ds.points
        FROM driver_standings AS ds
        JOIN races AS prev
            ON ds.raceId = prev.raceId
        WHERE ds.driverId = d.driverId
        AND prev.year = a.year
        AND prev.round < a.round
        ORDER BY prev.round DESC
        LIMIT 1
    ), 0) AS season_points
FROM drivers AS d
JOIN results AS r ON d.driverId = r.driverId
JOIN races AS a ON r.raceId = a.raceId;

--Find the Driver's position in the starting grid and final position-- 
SELECT r.driverId, r.raceId, r.grid as starting, r.positionOrder as final
FROM results as r

--Identify if this is the driver's home country--
SELECT
    d.driverId,
    a.raceId,
    CASE
        WHEN LOWER(d.nationality) = LOWER(c.country) THEN 1
        ELSE 0
    END AS home_race
FROM drivers AS d, results AS r, races AS a, circuits AS c
WHERE d.driverId = r.driverId
AND r.raceId = a.raceId
AND a.circuitId = c.circuitId;

--How many races has the driver ever participated in?--
SELECT
    d.driverId,
    a.raceId,
    (SELECT COUNT(*)
     FROM results AS prev_r, races AS prev_a
     WHERE prev_r.raceId = prev_a.raceId
     AND prev_r.driverId = d.driverId
     AND (
         prev_a.year < a.year
         OR (
             prev_a.year = a.year
             AND prev_a.round < a.round
         )
     )
    ) AS numRaces

FROM drivers AS d
JOIN results AS r ON d.driverId = r.driverId
JOIN races AS a ON r.raceId = a.raceId
