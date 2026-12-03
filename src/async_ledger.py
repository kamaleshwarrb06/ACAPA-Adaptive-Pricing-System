import threading
from queue import Queue

import psycopg2

from ledger_writer import (
    write_ledger_entry_with_connection
)


# ============================================================
# ACAPA ASYNCHRONOUS LEDGER WRITER
#
# OPTIMIZED VERSION
#
# Architecture:
#
# Prediction Service
#       |
#       v
#      Queue
#       |
#       v
# Background Worker
#       |
#       v
# Persistent PostgreSQL Connection
#
# ============================================================


class AsyncLedgerWriter:

    def __init__(
        self,
        db_config
    ):

        self.db_config = db_config

        self.queue = Queue()

        self.worker_thread = None

        self.running = False

        self.successful_writes = 0

        self.failed_writes = 0


    # ========================================================
    # CREATE DATABASE CONNECTION
    # ========================================================

    def _create_connection(self):

        return psycopg2.connect(
            **self.db_config
        )


    # ========================================================
    # START ASYNC WORKER
    # ========================================================

    def start(self):

        if self.running:
            return

        self.running = True

        self.worker_thread = threading.Thread(
            target=self._worker,
            daemon=False
        )

        self.worker_thread.start()


    # ========================================================
    # SUBMIT LEDGER ENTRY
    # ========================================================

    def submit(
        self,
        result
    ):

        if not self.running:

            raise RuntimeError(
                "AsyncLedgerWriter has not been started."
            )

        self.queue.put(
            result
        )


    # ========================================================
    # BACKGROUND WORKER
    # ========================================================

    def _worker(self):

        conn = None
        cursor = None

        try:

            # =================================================
            # ONE CONNECTION FOR WORKER LIFETIME
            # =================================================

            conn = (
                self._create_connection()
            )

            cursor = (
                conn.cursor()
            )


            while True:

                result = (
                    self.queue.get()
                )


                # =============================================
                # SHUTDOWN SENTINEL
                # =============================================

                if result is None:

                    self.queue.task_done()

                    break


                try:

                    # =========================================
                    # PERSIST USING SAME DB CONNECTION
                    # =========================================

                    write_ledger_entry_with_connection(
                        result=result,
                        conn=conn,
                        cursor=cursor,
                        commit=True
                    )


                    self.successful_writes += 1


                except (
                    psycopg2.InterfaceError,
                    psycopg2.OperationalError
                ) as error:

                    # =========================================
                    # CONNECTION FAILURE
                    #
                    # Attempt one reconnect and retry.
                    # =========================================

                    print(
                        "\nLedger database connection error:"
                    )

                    print(
                        error
                    )

                    try:

                        if cursor is not None:

                            try:
                                cursor.close()
                            except Exception:
                                pass


                        if conn is not None:

                            try:
                                conn.close()
                            except Exception:
                                pass


                        conn = (
                            self._create_connection()
                        )

                        cursor = (
                            conn.cursor()
                        )


                        write_ledger_entry_with_connection(
                            result=result,
                            conn=conn,
                            cursor=cursor,
                            commit=True
                        )


                        self.successful_writes += 1


                    except Exception as retry_error:

                        self.failed_writes += 1

                        print(
                            "\nLedger retry failed:"
                        )

                        print(
                            retry_error
                        )


                except Exception as error:

                    # =========================================
                    # NON-CONNECTION WRITE FAILURE
                    # =========================================

                    self.failed_writes += 1

                    print(
                        "\nLedger write failed:"
                    )

                    print(
                        error
                    )


                finally:

                    self.queue.task_done()


        except Exception as startup_error:

            print(
                "\nAsync ledger worker startup failed:"
            )

            print(
                startup_error
            )


        finally:

            # =================================================
            # CLOSE PERSISTENT CONNECTION AT WORKER SHUTDOWN
            # =================================================

            if cursor is not None:

                try:
                    cursor.close()
                except Exception:
                    pass


            if conn is not None:

                try:
                    conn.close()
                except Exception:
                    pass


            self.running = False


    # ========================================================
    # WAIT UNTIL ALL RECORDS ARE WRITTEN
    # ========================================================

    def wait_until_drained(self):

        self.queue.join()


    # ========================================================
    # GET QUEUE SIZE
    # ========================================================

    def queue_size(self):

        return self.queue.qsize()


    # ========================================================
    # GET STATISTICS
    # ========================================================

    def get_statistics(self):

        return {
            "successful_writes":
                self.successful_writes,

            "failed_writes":
                self.failed_writes,

            "queue_size":
                self.queue.qsize()
        }


    # ========================================================
    # STOP ASYNC WRITER
    # ========================================================

    def stop(self):

        if not self.running:

            return


        # ====================================================
        # WAIT FOR EXISTING RECORDS TO FINISH
        # ====================================================

        self.queue.join()


        # ====================================================
        # SEND STOP SIGNAL
        # ====================================================

        self.queue.put(
            None
        )


        # ====================================================
        # WAIT FOR WORKER THREAD
        # ====================================================

        if self.worker_thread is not None:

            self.worker_thread.join()


        self.running = False