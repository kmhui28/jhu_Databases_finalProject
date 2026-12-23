
import pandas as pd
import joblib

from sqlalchemy import create_engine, URL, text
from getpass import getpass
from pathlib import Path
import argparse


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def connect():

    # Ask user to input SQL database connection
    print("Please enter your SQL database connection information.")

    username = input("Username: ")
    password = getpass("Password: ")
    host = input("Database host: ")
    database = input("Database name: ")

    # Set port
    port = 3306

    # Create database connection
    connection_url = URL.create(
        drivername="mysql+pymysql",
        username=username,
        password=password,
        host=host,
        port=port,
        database=database
    )

    engine = create_engine(connection_url)

    return engine


# --------------------------------------------------
# LOAD SAVED MODEL
# --------------------------------------------------

def load_model():

    model_path = Path("model_results/best_model.joblib")

    if not model_path.exists():

        raise FileNotFoundError(
            "Saved model not found. "
            "Please run train_model.py first."
        )

    model = joblib.load(model_path)

    print("\nSuccessfully loaded trained model!")

    return model


# --------------------------------------------------
# DETERMINE TEST PERIOD
# --------------------------------------------------

def get_test_dates(engine):

    query = """
        SELECT DISTINCT race_date
        FROM results_with_features
        WHERE finalPosition IS NOT NULL
        ORDER BY race_date;
    """

    dates_df = pd.read_sql(query, engine)

    # Convert to datetime
    dates = pd.to_datetime(
        dates_df["race_date"],
        errors="coerce"
    ).dropna().sort_values().unique()

    n_dates = len(dates)

    # Recreate original chronological split
    train_end = int(n_dates * 0.70)
    validation_end = int(n_dates * 0.85)

    test_dates = dates[validation_end:]

    return set(test_dates)


# --------------------------------------------------
# CHECK RACE ELIGIBILITY
# --------------------------------------------------

def check_race_eligibility(engine, race_id, test_dates):

    query = text("""
        SELECT DISTINCT raceId, race_date
        FROM results_with_features
        WHERE raceId = :race_id;
    """)

    race_info = pd.read_sql(
        query,
        engine,
        params={"race_id": race_id}
    )

    # Check race exists
    if race_info.empty:

        raise ValueError(
            f"Race ID {race_id} was not found."
        )

    race_date = pd.to_datetime(
        race_info.iloc[0]["race_date"]
    )

    # Check whether race belongs to final 15%
    if race_date not in test_dates:

        raise ValueError(
            "\nPREDICTION NOT ALLOWED\n"
            "This race belongs to the training or validation period.\n"
            "Only races in the final 15% test period "
            "can be predicted."
        )

    print("\nRace is eligible for prediction.")

    return race_date


# --------------------------------------------------
# RETRIEVE RACE DATA
# --------------------------------------------------

def get_race_data(engine, race_id):

    query = text("""
        SELECT
            raceId,
            driverId,
            finalPosition,
            driver_age,
            driver_standing,
            season_points,
            starting_position,
            avg_positions_gained,
            relative_finishing_time,
            racing_in_home_country,
            total_races_participated,
            races_by_driver_at_circuit,
            avg_positions_gained_similar_turns,
            avg_positions_gained_similar_length

        FROM results_with_features

        WHERE raceId = :race_id

        ORDER BY driverId;
    """)

    race_df = pd.read_sql(
        query,
        engine,
        params={"race_id": race_id}
    )

    if race_df.empty:

        raise ValueError(
            "No driver records found for this race."
        )

    return race_df


# --------------------------------------------------
# GENERATE PREDICTIONS
# --------------------------------------------------

def predict_race(race_df, model):

    # Set the same features used during training
    features = [
        "driver_age",
        "driver_standing",
        "season_points",
        "starting_position",
        "avg_positions_gained",
        "relative_finishing_time",
        "racing_in_home_country",
        "total_races_participated",
        "races_by_driver_at_circuit",
        "avg_positions_gained_similar_turns",
        "avg_positions_gained_similar_length"
    ]

    # Convert features to numeric values
    for feature in features:

        race_df[feature] = pd.to_numeric(
            race_df[feature],
            errors="coerce"
        )

    # Extract model input
    X_race = race_df[features]

    # Generate predictions
    predictions = model.predict(X_race)

    # Create results dataframe
    results = pd.DataFrame({

        "driverId": race_df["driverId"].values,

        "predicted_position": predictions,

        "actual_position": race_df["finalPosition"].values

    })

    # Sort by predicted finishing position
    results = results.sort_values(
        "predicted_position"
    ).reset_index(drop=True)

    # Assign predicted finishing order
    results["predicted_order"] = range(
        1, len(results) + 1
    )

    return results


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("\nFORMULA 1 RACE PREDICTION")

    # Get race ID
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "race_id",
        type=int,
        help="Race ID to predict"
    )

    args = parser.parse_args()

    race_id = args.race_id

    # Load saved model
    model = load_model()

    # Connect to database
    engine = connect()

    try:

        # Determine final 15% of race dates
        test_dates = get_test_dates(engine)

        # Check race eligibility
        check_race_eligibility(
            engine,
            race_id,
            test_dates
        )

        # Retrieve race data
        print("\nRetrieving race data...")

        race_df = get_race_data(
            engine,
            race_id
        )

        print(
            "\nSuccessfully imported dataset!"
        )

        print(
            "Number of drivers:",
            len(race_df)
        )

        # Generate predictions
        print("\nGENERATING PREDICTIONS...")

        results = predict_race(
            race_df,
            model
        )

        # Display results
        print("\nPREDICTED FINISHING POSITIONS")

        print(
            results[
                [
                    "predicted_order",
                    "driverId",
                    "predicted_position",
                    "actual_position"
                ]
            ].to_string(index=False)
        )

        # Create output directory
        output_dir = Path("model_results")
        output_dir.mkdir(exist_ok=True)

        # Export predictions
        output_path = (
            output_dir /
            f"race_{race_id}_predictions.csv"
        )

        results.to_csv(
            output_path,
            index=False
        )

        print(
            "\nPredictions saved to:",
            output_path
        )

    finally:

        engine.dispose()


if __name__ == "__main__":

    main()
