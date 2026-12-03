import time
from datetime import datetime

from feedback_resolver import resolve_feedback


# =================================================
# ACAPA AUTOMATIC FEEDBACK WORKER
# =================================================
#
# This process continuously checks for matured
# PENDING predictions and evaluates them.
#
# Default check interval:
#     every 60 seconds
# =================================================


CHECK_INTERVAL_SECONDS = 60


def run_feedback_worker():

    print(
        "\n============================================"
    )

    print(
        "ACAPA AUTOMATIC FEEDBACK WORKER STARTED"
    )

    print(
        "============================================"
    )

    print(
        "Check interval:",
        CHECK_INTERVAL_SECONDS,
        "seconds"
    )

    print(
        "Press CTRL + C to stop."
    )


    while True:

        try:

            print(
                "\n--------------------------------------------"
            )

            print(
                "Feedback check started at:",
                datetime.now()
            )

            # =====================================
            # RUN FEEDBACK RESOLVER
            # =====================================

            resolve_feedback()


            print(
                "\nNext feedback check in",
                CHECK_INTERVAL_SECONDS,
                "seconds..."
            )


            # =====================================
            # WAIT BEFORE NEXT CHECK
            # =====================================

            time.sleep(
                CHECK_INTERVAL_SECONDS
            )


        # =========================================
        # SAFE MANUAL SHUTDOWN
        # =========================================

        except KeyboardInterrupt:

            print(
                "\n============================================"
            )

            print(
                "ACAPA feedback worker stopped safely."
            )

            print(
                "============================================"
            )

            break


        # =========================================
        # WORKER-LEVEL ERROR HANDLING
        # =========================================

        except Exception as error:

            print(
                "\nFeedback worker error:",
                error
            )

            print(
                "Worker will retry in",
                CHECK_INTERVAL_SECONDS,
                "seconds."
            )

            time.sleep(
                CHECK_INTERVAL_SECONDS
            )


# =================================================
# PROGRAM ENTRY POINT
# =================================================

if __name__ == "__main__":

    run_feedback_worker()