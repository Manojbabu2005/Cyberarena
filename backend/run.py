"""
FILE: backend/run.py

PURPOSE:
    Development entry point: `python run.py` starts Flask and the lab sweeper.

BEFORE MODIFYING:
    The server listens on 127.0.0.1 only. This process runs Flask's debugger
    and can start containers, so it must not be reachable from the network.
    Set BACKEND_HOST deliberately if you really need something else.
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    host = os.getenv("BACKEND_HOST", "127.0.0.1")
    port = int(os.getenv("BACKEND_PORT", "5000"))
    # The debugger lets a visitor run code, so production never gets it.
    debug = app.config["ENV_NAME"] != "production" and os.getenv("FLASK_DEBUG", "1") == "1"
    # With the reloader Flask starts two processes; only the serving one sweeps.
    if not debug or os.getenv("WERKZEUG_RUN_MAIN") == "true":
        from app.services.lab_maintenance import start_background_sweeper

        start_background_sweeper(app)
    app.run(host=host, port=port, debug=debug)
