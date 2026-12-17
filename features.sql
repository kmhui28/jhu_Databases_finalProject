
-- VIEW: results_with_useful_info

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

    -- Driver standings
    ds.position AS driver_standings,

    -- Constructor information
    co.name AS constructor_name,

    -- Circuit information
    c.name AS circuit_name,
    c.country AS circuit_country,

    -- Original race results
    r.grid AS starting_position,
    r.position,
    r.positionOrder,
    r.time AS finishing_time,
    r.milliseconds,
    r.points,
    r.statusId,
    s.status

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


-- VIEW: results_with_features

CREATE OR REPLACE VIEW results_with_features AS

SELECT
    *,

    -- Feature 1: Driver age at the time of race
    TIMESTAMPDIFF(YEAR, dob, race_date) AS driver_age,

    -- Feature 2: Driver standings in championship
    driver_standing,

    -- Feature 3: Starting position in this race
    starting_position

FROM results_with_useful_info;
