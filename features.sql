
-- VIEW 1

CREATE OR REPLACE VIEW results_with_useful_info AS

SELECT
    r.raceId,
    r.driverId,
    r.constructorId,

    -- Race information
    ra.circuitId,
    ra.year,
    ra.round,
    ra.date AS race_date,
    ra.name AS race_name,

    -- Driver information
    d.forename,
    d.surname,
    d.dob,
    d.nationality,

    -- Driver championship standings
    ds.position AS driver_standing,
    -- Constructor information
    co.name AS constructor_name,
    -- Circuit information
    c.name AS circuit_name,
    c.country AS circuit_country,
    -- Race result information
    r.grid AS starting_position,
    r.position,
    r.positionOrder,
    r.time AS finishing_time,
    r.milliseconds,
    r.points,
    r.statusId,
    s.status,

    -- Positions gained/lost
    CASE
        WHEN s.status = 'Finished'
          OR s.status LIKE '+%'
        THEN r.grid - r.positionOrder
        ELSE NULL
    END AS positions_gained,

FROM results AS r

JOIN drivers AS d
    ON r.driverId = d.driverId

JOIN races AS ra
    ON r.raceId = ra.raceId

JOIN circuits AS c
    ON ra.circuitId = c.circuitId

JOIN constructors AS co
    ON r.constructorId = co.constructorId

LEFT JOIN driver_standings AS ds
    ON r.raceId = ds.raceId
    AND r.driverId = ds.driverId

JOIN status AS s
    ON r.statusId = s.statusId;


-- VIEW 2

CREATE OR REPLACE VIEW race_average_times AS

SELECT
    raceId,
    AVG(milliseconds) AS avg_race_finishing_time
FROM results
WHERE milliseconds IS NOT NULL
GROUP BY raceId;


-- MAIN VIEW to give to python

CREATE OR REPLACE VIEW results_with_features AS

SELECT

    raceId,
    driverId,

    -- Feature 1: Driver age
    TIMESTAMPDIFF(YEAR, dob, race_date) AS driver_age,

    -- Feature 2: Driver championship standing
    driver_standing,

    -- Feature 3: Starting grid position
    starting_position

    -- Feature 4: Average positions gained/lost
    -- by this driver in previous races
    AVG(positions_gained) OVER (
        PARTITION BY driverId
        ORDER BY race_date, raceId
    ) AS avg_positions_gained

    -- Feature 5: Finishing time relative to race average
    (f.milliseconds / rat.avg_race_finishing_time) * 100
      AS relative_finishing_time

FROM results_with_useful_info AS f
LEFT JOIN race_average_times AS rat
  ON f.raceId = rat.raceId;
