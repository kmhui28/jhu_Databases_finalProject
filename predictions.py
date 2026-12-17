
import pandas as pd
from sqlalchemy import create_engine, URL
from getpass import getpass
import numpy as np
import matplotlib.pyplot as plt

from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor,
    ExtraTreesRegressor
)
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def connect():
    # User Interaction: Get access to the connection information
    print("Please enter your SQL database connection information.")

    username = input("Username: ")
    password = getpass("Password: ")
    host = input("Database host: ")
    port = input("Database port (press Enter for 3306): ")

    # Use default port if none is provided
    if port == "":
        port = 3306
    else:
        port = int(port)

    database = input("Database name: ")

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

    try:
        query = """
            SELECT *
            FROM results_with_features;
        """

        df = pd.read_sql(query, engine)

        print("\nSuccessfully imported dataset!")
        print("\nFirst 5 rows:")
        print(df.head())

        print("\nDataset dimensions:", df.shape)

        return df

    except Exception as e:
        print("\nDatabase connection or import failed:")
        print(e)

    finally:
        engine.dispose()

def main():
    df = connect()

    #define all the features being used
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

    # Target variable
    target = "finalPosition"

    # Check that all expected columns exist
    required_columns = features + [target, "race_date"]

    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing columns in SQL view: {missing_columns}")
    
    # Convert date and numerical columns to appropriate types
    df["race_date"] = pd.to_datetime(df["race_date"], errors="coerce")

    for col in features + [target]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove observations without a target or race date
    df = df.dropna(subset=[target, "race_date"]).copy()

    # Sort races chronologically
    df = df.sort_values("race_date").reset_index(drop=True)

    print("\nDataset shape:", df.shape)
    print("\nMissing values by feature:")
    print(df[features].isnull().sum())

    #Split data chronologically! 80% training and 20% testing

    unique_dates = sorted(df["race_date"].unique())

    split_index = int(len(unique_dates) * 0.80)

    if split_index == 0 or split_index == len(unique_dates):
        raise ValueError("Not enough unique race dates for a train/test split.")

    split_date = unique_dates[split_index]

    train_df = df[df["race_date"] < split_date].copy()
    test_df = df[df["race_date"] >= split_date].copy()

    print("\nTraining observations:", len(train_df))
    print("Testing observations:", len(test_df))
    print("Testing begins:", split_date)

    # Account for missing-values by using median as a starting point
    usable_features = [
        col for col in features
        if train_df[col].notna().any()
    ]

    removed_features = [
        col for col in features
        if col not in usable_features
    ]
    #Remove features if all training values are missing to guard against empty datasets
    if removed_features:
        print("\nFeatures removed because all training values are missing:")
        print(removed_features)

    X_train = train_df[usable_features]
    X_test = test_df[usable_features]

    y_train = train_df[target]
    y_test = test_df[target]

    #Run multiple machine learning models to find optimal model
    models = {
        "Linear Regression": LinearRegression(),

        "Decision Tree": DecisionTreeRegressor(
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42
        ),

        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=None,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        ),

        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=200,
            learning_rate=0.05,
            max_depth=3,
            random_state=42
        ),

        "Extra Trees": ExtraTreesRegressor(
            n_estimators=300,
            max_depth=None,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
    }


    #Train all models and evaluate performance
    results = []
    trained_models = {}

    for name, regressor in models.items():

        # Create pipeline to handle missing values
        model = Pipeline(steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("regressor", regressor)
        ])

        # Train model
        model.fit(X_train, y_train)

        # Generate predictions
        predictions = model.predict(X_test)

        # Calculate evaluation metrics
        mae = mean_absolute_error(y_test, predictions)

        rmse = np.sqrt(
            mean_squared_error(y_test, predictions)
        )

        r2 = r2_score(y_test, predictions)

        # Store results
        results.append({
            "Model": name,
            "MAE": mae,
            "RMSE": rmse,
            "R2": r2
        })

        trained_models[name] = model


    #Compare model 
    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        by="MAE",
        ascending=True
    )

    print("\nMODEL COMPARISON")
    print(results_df.to_string(index=False))


    #Compare against if we just kept assumption that starting position is maintained

    baseline_mask = X_test["starting_position"].notna()

    baseline_predictions = X_test.loc[
        baseline_mask, "starting_position"
    ]

    actual_positions = y_test.loc[baseline_mask]

    baseline_mae = mean_absolute_error(
        actual_positions,
        baseline_predictions
    )

    print("\nCOMPARISON AGAINST STARTING GRID")
    print(f"Starting Grid Baseline MAE: {baseline_mae:.2f}")

    for name, model in trained_models.items():

        model_predictions = model.predict(X_test)

        model_predictions = pd.Series(
            model_predictions,
            index=X_test.index
        ).loc[baseline_mask]

        model_mae = mean_absolute_error(
            actual_positions,
            model_predictions
        )

        improvement = (
            (baseline_mae - model_mae) / baseline_mae
        ) * 100

        print(
            f"{name}: MAE = {model_mae:.2f} "
            f"({improvement:.2f}% improvement over baseline)"
        )


    #Plot Comparisons
    plt.figure(figsize=(10, 6))

    plt.bar(
        results_df["Model"],
        results_df["MAE"]
    )

    plt.axhline(
        y=baseline_mae,
        linestyle="--",
        label="Starting Grid Baseline"
    )

    plt.ylabel("Mean Absolute Error")
    plt.xlabel("Machine Learning Model")
    plt.title("Comparison of Model Performance")
    plt.xticks(rotation=25, ha="right")
    plt.legend()

    plt.tight_layout()
    plt.show()


    #Identify best model
    best_model_name = results_df.iloc[0]["Model"]

    best_model = trained_models[best_model_name]

    print(f"Best Model: {best_model_name}")
    print(f"MAE: {results_df.iloc[0]['MAE']:.2f}")
    print(f"RMSE: {results_df.iloc[0]['RMSE']:.2f}")
    print(f"R2: {results_df.iloc[0]['R2']:.3f}")


    #Feature importance for each of our models
    # Feature importance is available for tree-based models.
    # Linear Regression uses coefficients instead.

    tree_models = [
        "Decision Tree",
        "Random Forest",
        "Gradient Boosting",
        "Extra Trees"
    ]

    for name in tree_models:

        model = trained_models[name]

        importances = model.named_steps[
            "regressor"
        ].feature_importances_

        importance_df = pd.DataFrame({
            "Feature": usable_features,
            "Importance": importances
        }).sort_values(
            by="Importance",
            ascending=False
        )

        print(f"\n{name} FEATURE IMPORTANCE")
        print(importance_df.to_string(index=False))

        plt.figure(figsize=(10, 6))

        plt.barh(
            importance_df["Feature"],
            importance_df["Importance"]
        )

        plt.xlabel("Feature Importance")
        plt.ylabel("Feature")
        plt.title(f"{name}: Feature Importance")
        plt.gca().invert_yaxis()

        plt.tight_layout()
        plt.show()


    #Plot Actual vs. Predicted for selected model

    best_predictions = best_model.predict(X_test)

    plt.figure(figsize=(8, 6))

    plt.scatter(
        y_test,
        best_predictions,
        alpha=0.4
    )

    minimum = min(y_test.min(), best_predictions.min())
    maximum = max(y_test.max(), best_predictions.max())

    plt.plot(
        [minimum, maximum],
        [minimum, maximum],
        linestyle="--"
    )

    plt.xlabel("Actual Finishing Position")
    plt.ylabel("Predicted Finishing Position")
    plt.title(f"Actual vs Predicted: {best_model_name}")

    plt.tight_layout()
    plt.show()



if __name__ == "__main__":
    main()