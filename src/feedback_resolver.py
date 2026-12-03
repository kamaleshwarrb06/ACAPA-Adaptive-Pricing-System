import os
from dotenv import load_dotenv
import psycopg2
from datetime import datetime



PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

# =================================================
# ACAPA DATABASE CONFIGURATION
# =================================================
#
# Use the SAME credentials as prediction_service.py
# =================================================

DB_CONFIG = {

    "host": "localhost",

    "database": "ACAPA_DB",

    "user": "postgres",

    "password": os.getenv("DB_PASSWORD") or os.getenv("ACAPA_DB_PASSWORD"),

    "port": os.getenv("DB_PORT", "5432")
}
if not DB_CONFIG["password"]:
    raise RuntimeError("Set DB_PASSWORD in the project .env file before resolving feedback.")


# =================================================
# FEEDBACK RESOLVER
# =================================================

def resolve_feedback():

    conn = None

    cursor = None


    try:

        # =========================================
        # 1. CONNECT TO POSTGRESQL
        # =========================================

        conn = psycopg2.connect(

            host=DB_CONFIG[
                "host"
            ],

            database=DB_CONFIG[
                "database"
            ],

            user=DB_CONFIG[
                "user"
            ],

            password=DB_CONFIG[
                "password"
            ],

            port=DB_CONFIG[
                "port"
            ]
        )


        cursor = conn.cursor()


        # =========================================
        # 2. FIND MATURED PREDICTIONS
        # =========================================
        #
        # Only predictions whose target time
        # has already passed are eligible.
        #
        # SKIP LOCKED will later help if multiple
        # resolver workers run concurrently.
        # =========================================

        pending_query = """
        SELECT

            ledger_id,

            product_id,

            predicted_future_demand,

            stockout_probability,

            predicted_delivery_delay,

            predicted_at,

            target_at

        FROM acapa_feedback_ledger

        WHERE
            feedback_status = 'PENDING'

            AND

            target_at IS NOT NULL

            AND

            target_at <= CURRENT_TIMESTAMP

        ORDER BY
            target_at ASC

        FOR UPDATE SKIP LOCKED;
        """


        cursor.execute(
            pending_query
        )


        pending_predictions = (
            cursor.fetchall()
        )


        # =========================================
        # 3. NO MATURED PREDICTIONS
        # =========================================

        if not pending_predictions:

            print(
                "\nNo matured predictions "
                "available for feedback evaluation."
            )

            print(
                "Predictions remain PENDING until "
                "their target_at time is reached."
            )

            conn.commit()

            return


        print(
            "\n============================================"
        )

        print(
            "ACAPA FEEDBACK RESOLVER"
        )

        print(
            "============================================"
        )

        print(
            "Predictions ready for evaluation:",
            len(
                pending_predictions
            )
        )


        # =========================================
        # 4. PROCESS EACH MATURED PREDICTION
        # =========================================

        evaluated_count = 0


        for prediction in pending_predictions:

            (
                ledger_id,

                product_id,

                predicted_future_demand,

                stockout_probability,

                predicted_delivery_delay,

                predicted_at,

                target_at

            ) = prediction


            # =====================================
            # 4.1 READ ACTUAL CURRENT STATE
            # =====================================

            actual_query = """
            SELECT

                d.demand_score,

                i.stock_quantity,

                dm.average_delay_minutes

            FROM products p

            JOIN inventory i

                ON p.product_id
                = i.product_id

            JOIN demand_metrics d

                ON p.product_id
                = d.product_id

            JOIN delivery_metrics dm

                ON p.product_id
                = dm.product_id

            WHERE
                p.product_id = %s;
            """


            cursor.execute(

                actual_query,

                (
                    product_id,
                )
            )


            actual_row = (
                cursor.fetchone()
            )


            # =====================================
            # 4.2 PRODUCT STATE MISSING
            # =====================================

            if actual_row is None:

                print(
                    "\nProduct",
                    product_id,
                    "could not be evaluated."
                )

                continue


            # =====================================
            # 4.3 EXTRACT ACTUAL VALUES
            # =====================================

            actual_future_demand = float(
                actual_row[0]
            )


            actual_inventory = int(
                actual_row[1]
            )


            actual_delivery_delay = float(
                actual_row[2]
            )


            actual_stockout = (
                actual_inventory <= 0
            )


            # =====================================
            # 4.4 CALCULATE DEMAND ERROR
            # =====================================
            #
            # Absolute prediction error
            # =====================================

            demand_error = abs(

                float(
                    predicted_future_demand
                )

                -

                actual_future_demand
            )


            # =====================================
            # 4.5 CALCULATE DELIVERY ERROR
            # =====================================

            delivery_error = abs(

                float(
                    predicted_delivery_delay
                )

                -

                actual_delivery_delay
            )


            # =====================================
            # 4.6 STOCKOUT PREDICTION
            # =====================================
            #
            # Same threshold selected in Module 4.
            # =====================================

            STOCKOUT_THRESHOLD = 0.40


            predicted_stockout = (

                float(
                    stockout_probability
                )

                >=

                STOCKOUT_THRESHOLD
            )


            # =====================================
            # 4.7 STOCKOUT CORRECTNESS
            # =====================================

            stockout_correct = (

                predicted_stockout
                ==
                actual_stockout
            )


            # =====================================
            # 4.8 UPDATE FEEDBACK LEDGER
            # =====================================

            update_query = """
            UPDATE acapa_feedback_ledger

            SET

                actual_future_demand = %s,

                actual_stockout = %s,

                actual_delivery_delay = %s,

                demand_error = %s,

                delivery_error = %s,

                stockout_correct = %s,

                feedback_status = 'EVALUATED',

                evaluated_at = CURRENT_TIMESTAMP,

                feedback_updated_at =
                    CURRENT_TIMESTAMP

            WHERE
                ledger_id = %s;
            """


            cursor.execute(

                update_query,

                (

                    actual_future_demand,

                    actual_stockout,

                    actual_delivery_delay,

                    demand_error,

                    delivery_error,

                    stockout_correct,

                    ledger_id
                )
            )


            evaluated_count += 1


            # =====================================
            # 4.9 DISPLAY RESULT
            # =====================================

            print(
                "\n--------------------------------------------"
            )


            print(
                "Ledger ID:",
                ledger_id
            )


            print(
                "Product ID:",
                product_id
            )


            print(
                "Predicted At:",
                predicted_at
            )


            print(
                "Target At:",
                target_at
            )


            print(
                "Predicted Demand:",
                round(
                    float(
                        predicted_future_demand
                    ),
                    2
                )
            )


            print(
                "Actual Demand:",
                round(
                    actual_future_demand,
                    2
                )
            )


            print(
                "Demand Error:",
                round(
                    demand_error,
                    2
                )
            )


            print(
                "Predicted Stockout:",
                predicted_stockout
            )


            print(
                "Actual Stockout:",
                actual_stockout
            )


            print(
                "Stockout Correct:",
                stockout_correct
            )


            print(
                "Predicted Delivery Delay:",
                round(
                    float(
                        predicted_delivery_delay
                    ),
                    2
                )
            )


            print(
                "Actual Delivery Delay:",
                round(
                    actual_delivery_delay,
                    2
                )
            )


            print(
                "Delivery Error:",
                round(
                    delivery_error,
                    2
                )
            )


        # =========================================
        # 5. COMMIT ALL FEEDBACK UPDATES
        # =========================================

        conn.commit()


        print(
            "\n============================================"
        )


        print(
            "Feedback evaluation completed."
        )


        print(
            "Ledger rows evaluated:",
            evaluated_count
        )


        print(
            "============================================"
        )


    # =============================================
    # ERROR HANDLING
    # =============================================

    except Exception as error:

        if conn is not None:

            conn.rollback()


        print(
            "\nFeedback resolver failed:",
            error
        )


    # =============================================
    # CLEANUP
    # =============================================

    finally:

        if cursor is not None:

            cursor.close()


        if conn is not None:

            conn.close()


# =================================================
# PROGRAM ENTRY POINT
# =================================================

if __name__ == "__main__":

    resolve_feedback()
