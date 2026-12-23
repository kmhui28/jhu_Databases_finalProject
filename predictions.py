"""
This file takes in the view created by SQL and trains 5 different machine learning models. It then selects the best model and tunes it's performance. 
"""
import pandas as pd
from sqlalchemy import create_engine, URL
from getpass import getpass
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from itertools import product
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor,
    ExtraTreesRegressor
)

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

import joblib

"""
Set up connection to the SQL database by asking for user inputs. Outputs a dataframe of the 11 features and the target
value of final position to be used in machine learning. 
"""
def connect():
    #Ask user to input sql database connection
    print("Please enter your SQL database connection information.")

    username = input("Username: ")
    password = getpass("Password: ")
    host = input("Database host: ")
    database = input("Database name: ")

    #Set port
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
    
    #grab mainview and export as dataframe
    try:
        query = """
            SELECT *
            FROM results_with_features;
        """

        df = pd.read_sql(query, engine)

        print("\nSuccessfully imported dataset!")

        print("\nDataset dimensions:", df.shape)

        return df

    except Exception as e:
        print("\nDatabase connection or import failed:")
        print(e)

    finally:
        engine.dispose()


"""
Take in dataframe and execute training of 5 machine learning models, selection of best model, 
best model tuning, and best model evaluation. 
"""
def main():

    #Import data from SQL as dataframe
    df = connect()

    #Clean data, drop all rows missing target attribute final Position or race date
    df = df.dropna(
        subset=["finalPosition", "race_date"]
    ).copy()

    #Convert to date Time object
    df["race_date"] = pd.to_datetime(df["race_date"])

    df = df.sort_values(["race_date", "raceId"])

    #Set Features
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

    #Set target
    target = "finalPosition"

    #Convert to numeric values
    for feature in features:
        df[feature] = pd.to_numeric(
            df[feature],
            errors="coerce"
        )

    df[target] = pd.to_numeric(
        df[target],
        errors="coerce"
    )

    #Split data chronologically
    unique_dates = sorted(df["race_date"].unique())

    n_dates = len(unique_dates)

    #Set 70% training, 15% validation, and 15% test data, split by date
    train_end = int(n_dates * 0.70)
    validation_end = int(n_dates * 0.85)

    train_dates = unique_dates[:train_end]
    validation_dates = unique_dates[train_end:validation_end]
    test_dates = unique_dates[validation_end:]

    train_df = df[df["race_date"].isin(train_dates)].copy()
    validation_df = df[df["race_date"].isin(validation_dates)].copy()
    test_df = df[df["race_date"].isin(test_dates)].copy()

    #Confirm all features hold values
    usable_features = [
        feature for feature in features
        if train_df[feature].notna().any()
    ]

    X_train = train_df[usable_features]
    y_train = train_df[target]

    X_validation = validation_df[usable_features]
    y_validation = validation_df[target]

    X_test = test_df[usable_features]
    y_test = test_df[target]

    #Create directory if not exists
    output_dir = Path("model_results")
    output_dir.mkdir(exist_ok=True)


    #Set up training for 5 models with estimated values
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

    
    #Train 5 models
    validation_results = {}
    trained_models = {}
    validation_predictions = {}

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

    print("\nTRAINING FIVE MODELS...")

    for name, regressor in models.items():

        pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", regressor)
        ])

        pipeline.fit(X_train, y_train)

        predictions = pipeline.predict(X_validation)

        validation_predictions[name] = pd.Series(
            predictions,
            index=X_validation.index
        )

        mae = mean_absolute_error(
            y_validation,
            predictions
        )

        rmse = np.sqrt(
            mean_squared_error(y_validation, predictions)
        )

        r2 = r2_score(
            y_validation,
            predictions
        )

        validation_results[name] = {
            "MAE": mae,
            "RMSE": rmse,
            "R2": r2
        }

        trained_models[name] = pipeline

        print(f"{name}: MAE = {mae:.3f}")


    #Use Validation data to check

    validation_df_results = pd.DataFrame(
        validation_results
    ).T

    validation_df_results.index.name = "Model"

    validation_df_results = validation_df_results.sort_values(
        "MAE"
    )

    #Report model comparison to user
    print("\nVALIDATION MODEL COMPARISON")
    print(validation_df_results)

    best_model_name = validation_df_results.index[0]

    print("\nBest model:", best_model_name)


    # Compare observations against if starting_position was just maintained

    validation_baseline_mask = (
        X_validation["starting_position"].notna()
    )

    validation_baseline_actual = y_validation.loc[
        validation_baseline_mask
    ]

    validation_baseline_predictions = X_validation.loc[
        validation_baseline_mask,
        "starting_position"
    ]

    validation_baseline_mae = mean_absolute_error(
        validation_baseline_actual,
        validation_baseline_predictions
    )

    comparison_data = []

    for name in models:

        model_predictions = validation_predictions[name].loc[
            validation_baseline_mask
        ]

        model_mae = mean_absolute_error(
            validation_baseline_actual,
            model_predictions
        )

        percentage_improvement = (
            (validation_baseline_mae - model_mae)
            / validation_baseline_mae
        ) * 100

        comparison_data.append({
            "Model": name,
            "MAE": model_mae,
            "Improvement (%)": percentage_improvement
        })

    comparison_df = pd.DataFrame(comparison_data)

    comparison_df = comparison_df.sort_values(
        "Improvement (%)",
        ascending=True
    )

    #Report model performance relative to baseline to user
    print("\nMODEL PERFORMANCE RELATIVE TO STARTING GRID")
    print("Starting Grid Validation MAE:",
          round(validation_baseline_mae, 4))
    print(comparison_df)

    
    # Plot percentage improvement
    fig, ax = plt.subplots(figsize=(9, 6))

    bars = ax.bar(
        comparison_df["Model"],
        comparison_df["Improvement (%)"],
        width=0.65
    )

    # Zero reference line
    ax.axhline(
        y=0,
        color="black",
        linewidth=1
    )

    # Add data labels
    for bar, value in zip(
        bars,
        comparison_df["Improvement (%)"]
    ):

        if value >= 0:
            label_y = value + 0.15
            alignment = "bottom"
        else:
            label_y = value - 0.15
            alignment = "top"

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            label_y,
            f"{value:+.2f}%",
            ha="center",
            va=alignment,
            fontsize=10
        )

    ax.set_ylabel(
        "Improvement in MAE Relative to Starting Grid (%)"
    )

    ax.set_title(
        "Model Performance Relative to Starting Grid Baseline"
    )

    ax.set_xticks(range(len(comparison_df)))
    ax.set_xticklabels(
        comparison_df["Model"],
        rotation=20,
        ha="right"
    )

    ax.grid(
        axis="y",
        alpha=0.25
    )

    # Set Bounds for centering of figure
    min_value = comparison_df["Improvement (%)"].min()
    max_value = comparison_df["Improvement (%)"].max()

    ax.set_ylim(
        min(-1, min_value - 1),
        max(1, max_value + 1)
    )

    fig.tight_layout()

    fig.savefig(
        output_dir / "model_comparison.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)



    print("\nFINE-TUNING BEST MODEL...")

    #Hold parameter grids for all possibilities
    parameter_grids = {

        "Linear Regression": [
            {"fit_intercept": True},
            {"fit_intercept": False}
        ],

        "Decision Tree": [
            {
                "max_depth": depth,
                "min_samples_leaf": leaf
            }
            for depth, leaf in product(
                [5, 10, 15, None],
                [2, 5, 10]
            )
        ],

        "Random Forest": [
            {
                "n_estimators": trees,
                "max_depth": depth,
                "min_samples_leaf": leaf
            }
            for trees, depth, leaf in product(
                [200, 300],
                [10, 20, None],
                [2, 5]
            )
        ],

        "Gradient Boosting": [
            {
                "n_estimators": trees,
                "learning_rate": rate,
                "max_depth": depth,
                "min_samples_leaf": leaf
            }
            for trees, rate, depth, leaf in product(
                [100, 200, 300],
                [0.01, 0.05, 0.1],
                [2, 3, 4],
                [2, 5]
            )
        ],

        "Extra Trees": [
            {
                "n_estimators": trees,
                "max_depth": depth,
                "min_samples_leaf": leaf
            }
            for trees, depth, leaf in product(
                [200, 300],
                [10, 20, None],
                [2, 5]
            )
        ]
    }

    best_validation_mae = validation_results[
        best_model_name
    ]["MAE"]

    best_parameters = None
    best_pipeline = trained_models[best_model_name]

    for parameters in parameter_grids[best_model_name]:

        if best_model_name == "Linear Regression":

            regressor = LinearRegression(**parameters)

        elif best_model_name == "Decision Tree":

            regressor = DecisionTreeRegressor(
                random_state=42,
                **parameters
            )

        elif best_model_name == "Random Forest":

            regressor = RandomForestRegressor(
                random_state=42,
                n_jobs=-1,
                **parameters
            )

        elif best_model_name == "Gradient Boosting":

            regressor = GradientBoostingRegressor(
                random_state=42,
                **parameters
            )

        else:

            regressor = ExtraTreesRegressor(
                random_state=42,
                n_jobs=-1,
                **parameters
            )

        pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", regressor)
        ])

        pipeline.fit(X_train, y_train)

        predictions = pipeline.predict(X_validation)

        mae = mean_absolute_error(
            y_validation,
            predictions
        )

        if mae < best_validation_mae:

            best_validation_mae = mae
            best_parameters = parameters
            best_pipeline = pipeline

    print("\nBEST MODEL RESULTS")
    print("Selected model:", best_model_name)
    print("Best parameters:", best_parameters)
    print("Best validation MAE:", round(best_validation_mae, 4))


    #Retrain + validate on final model

    X_train_validation = pd.concat([
        X_train,
        X_validation
    ])

    y_train_validation = pd.concat([
        y_train,
        y_validation
    ])

    final_model = best_pipeline

    final_model.fit(
        X_train_validation,
        y_train_validation
    )

    #Evaluate on test set

    test_predictions = final_model.predict(X_test)

    test_mae = mean_absolute_error(
        y_test,
        test_predictions
    )

    test_rmse = np.sqrt(
        mean_squared_error(y_test, test_predictions)
    )

    test_r2 = r2_score(
        y_test,
        test_predictions
    )

    print("\nFINAL TEST RESULTS")
    print("Model:", best_model_name)
    print("MAE:", round(test_mae, 4))
    print("RMSE:", round(test_rmse, 4))
    print("R2:", round(test_r2, 4))


    # Feature importance graph

    fitted_regressor = final_model.named_steps["model"]

    if hasattr(fitted_regressor, "feature_importances_"):

        importance_df = pd.DataFrame({
            "Feature": usable_features,
            "Importance": fitted_regressor.feature_importances_
        })

        importance_df = importance_df.sort_values(
            "Importance",
            ascending=True
        )

        #Report feature importance to the user
        print("\nFINAL MODEL FEATURE IMPORTANCE")
        print(importance_df.sort_values(
            "Importance",
            ascending=False
        ))

        fig, ax = plt.subplots(figsize=(9, 6))

        ax.barh(
            importance_df["Feature"],
            importance_df["Importance"]
        )

        ax.set_xlabel("Feature Importance")
        ax.set_title(
            f"{best_model_name} Feature Importance"
        )

        ax.grid(axis="x", alpha=0.25)

        fig.tight_layout()

        fig.savefig(
            output_dir / "feature_importance.png",
            dpi=300,
            bbox_inches="tight"
        )

        plt.close(fig)

    else:
        print(
            "The selected model does not provide "
            "built-in feature importance."
        )


    #Compare against baseline

    baseline_mask = X_test["starting_position"].notna()

    baseline_actual = y_test.loc[baseline_mask]

    baseline_predictions = X_test.loc[
        baseline_mask,
        "starting_position"
    ]

    baseline_mae = mean_absolute_error(
        baseline_actual,
        baseline_predictions
    )

    model_predictions = pd.Series(
        test_predictions,
        index=X_test.index
    ).loc[baseline_mask]

    comparable_model_mae = mean_absolute_error(
        baseline_actual,
        model_predictions
    )

    improvement = (
        (baseline_mae - comparable_model_mae)
        / baseline_mae
    ) * 100

    print("\nFINAL BASELINE COMPARISON")
    print("Starting grid MAE:", round(baseline_mae, 4))
    print("Model MAE:", round(comparable_model_mae, 4))
    print("Improvement over baseline:", round(improvement, 2), "%")


    #Evaluate model plot actual vs. predicted
    fig, ax = plt.subplots(figsize=(8, 7))

    ax.scatter(
        y_test,
        test_predictions,
        alpha=0.3,
        s=18
    )

    #Reference line of perfect prediction
    minimum = min(y_test.min(), test_predictions.min())
    maximum = max(y_test.max(), test_predictions.max())

    ax.plot(
        [minimum, maximum],
        [minimum, maximum],
        linestyle="--",
        linewidth=2,
        label="Perfect prediction"
    )

    ax.set_xlabel("Actual Finishing Position")
    ax.set_ylabel("Predicted Finishing Position")

    ax.set_title(
        f"Actual vs. Predicted Finishing Positions\n"
        f"MAE = {test_mae:.2f}, R² = {test_r2:.3f}"
    )

    ax.legend()
    ax.grid(alpha=0.25)

    fig.tight_layout()

    fig.savefig(
        output_dir / "actual_vs_predicted.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

if __name__ == "__main__":
    main()
