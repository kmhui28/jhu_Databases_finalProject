/* This file was used to create a view to be fed to predictions.py. Run this file after running both insert.sql files. 
*/
-- VIEW 1: Used to reduce repeated joining on tables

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
  (
    SELECT prev_ds.position
    FROM driver_standings AS prev_ds
    JOIN races AS prev_ra
        ON prev_ds.raceId = prev_ra.raceId
    WHERE prev_ds.driverId = r.driverId
      AND prev_ra.year = ra.year
      AND prev_ra.round < ra.round
    ORDER BY prev_ra.round DESC
    LIMIT 1
) AS driver_standing,

(
    SELECT prev_ds.points
    FROM driver_standings AS prev_ds
    JOIN races AS prev_ra
        ON prev_ds.raceId = prev_ra.raceId
    WHERE prev_ds.driverId = r.driverId
      AND prev_ra.year = ra.year
      AND prev_ra.round < ra.round
    ORDER BY prev_ra.round DESC
    LIMIT 1
) AS season_points,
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

  -- Positions gained/lost: Calculate changes in positions gained and lost from status
  CASE
    WHEN s.status = 'Finished'
      OR s.status LIKE '+%'
      THEN r.grid - r.positionOrder
      ELSE NULL
    END AS positions_gained

FROM results AS r
JOIN drivers AS d ON r.driverId = d.driverId
JOIN races AS ra ON r.raceId = ra.raceId
JOIN circuits AS c ON ra.circuitId = c.circuitId
JOIN constructors AS co ON r.constructorId = co.constructorId
JOIN status AS s ON r.statusId = s.statusId;


-- VIEW 2: Create view for race_average_times to calculate the total average finishing times for all drivers in a race

CREATE OR REPLACE VIEW race_average_times AS

SELECT raceId, AVG(milliseconds) AS avg_race_finishing_time
FROM results
WHERE milliseconds IS NOT NULL
GROUP BY raceId;


-- VIEW 3: Create a view to calculate the characteristic stats to find the standard deviations

CREATE OR REPLACE VIEW circuit_characteristic_stats AS

SELECT
  STDDEV_POP(turns) AS turns_stddev,
  STDDEV_POP(km) AS length_stddev
FROM circuit_details;


-- MAIN VIEW to give to python

CREATE OR REPLACE VIEW results_with_features AS

SELECT
  f.raceId,
  driverId,
  f.race_date,

  -- Feature 1: Driver age
  TIMESTAMPDIFF(YEAR, dob, race_date) AS driver_age,

  -- Feature 2a: Driver championship standing
  f.driver_standing,

  -- Feature 2b: Season Points
  f.season_points, 

  -- Feature 3: Starting grid position
  f.starting_position,

  -- Feature 4: Average positions gained/lost
  -- by this driver in previous races
  AVG(positions_gained) OVER (
    PARTITION BY driverId
    ORDER BY race_date, raceId
    ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
  ) AS avg_positions_gained,

  -- Feature 5: Finishing time relative to race average
  (
    SELECT AVG(
        (prev_r.milliseconds / prev_avg.avg_race_finishing_time) * 100
    )
    FROM results AS prev_r
    JOIN races AS prev_ra
        ON prev_r.raceId = prev_ra.raceId
    JOIN race_average_times AS prev_avg
        ON prev_r.raceId = prev_avg.raceId
    WHERE prev_r.driverId = f.driverId
      AND (
          prev_ra.year < f.year
          OR (
              prev_ra.year = f.year
              AND prev_ra.round < f.round
          )
      )
      AND prev_r.milliseconds IS NOT NULL
) AS relative_finishing_time,

  -- Feature 6: Circuit country == driver nationality?
  CASE
    WHEN EXISTS (
        SELECT 1
        FROM nationality_country_map AS ncm
        WHERE ncm.nationality = f.nationality
          AND ncm.circuit_country = f.circuit_country
    )
    THEN 1
    ELSE 0
  END AS racing_in_home_country,
  -- Feature 7: Number of races driver has participated in
  COUNT(*) OVER (
    PARTITION BY f.driverId
    ORDER BY race_date, raceId
    ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
  ) AS total_races_participated,

  -- Feature 8: Number of races at this circuit this
  -- driver has participated in
  COUNT(*) OVER (
    PARTITION BY f.driverId, f.circuitId
    ORDER BY race_date, raceId
    ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
  ) AS races_by_driver_at_circuit,

  -- Feature 9: Average positions gained by this driver
  -- at circuits with similar #turns (#turns +- stddev)
  (
    SELECT AVG(h.positions_gained)
    FROM results_with_useful_info AS h
    JOIN circuit_details AS hc ON h.circuitId = hc.circuitId
    WHERE h.driverId = f.driverId
      AND ABS(hc.turns - cd.turns) <= ccs.turns_stddev
      AND (h.race_date, h.raceId) < (f.race_date, f.raceId)
  ) AS avg_positions_gained_similar_turns,
  
  -- Feature 10: Average positions gained by this driver at circuits
  -- with similar length (length of circuit +- stddev)
  (
    SELECT AVG(h.positions_gained)
    FROM results_with_useful_info AS h
    JOIN circuit_details AS hc ON h.circuitId = hc.circuitId
    WHERE h.driverId = f.driverId
      AND ABS(hc.km - cd.km) <= ccs.length_stddev
      AND (h.race_date, h.raceId) < (f.race_date, f.raceId)
  ) AS avg_positions_gained_similar_length,

  -- Target Value
  f.positionOrder AS finalPosition

FROM results_with_useful_info AS f
JOIN circuit_details AS cd
    ON f.circuitId = cd.circuitId
CROSS JOIN circuit_characteristic_stats AS ccs;
