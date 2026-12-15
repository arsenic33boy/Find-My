"""Optional Chrome end-to-end test, isolated from the real database."""
import logging
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from werkzeug.serving import make_server
from app import create_app


def main():
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with TemporaryDirectory() as temp:
        uri = "sqlite:///" + (Path(temp) / "browser.db").as_posix()
        app = create_app({"SQLALCHEMY_DATABASE_URI": uri})
        result = app.test_cli_runner().invoke(args=["seed-demo"])
        if result.exit_code:
            raise RuntimeError("Could not initialize temporary users") from result.exception
        accounts = dict(line.split() for line in result.output.splitlines())
        server = make_server("127.0.0.1", 0, app)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run(["node", "tests/browser.cjs"], check=True, cwd=Path(__file__).parent,
                           env={**os.environ, "URL": f"http://127.0.0.1:{server.server_port}",
                                "ADMIN_PASS": accounts["admin@demo.test"],
                                "STUDENT_PASS": accounts["student@demo.test"]})
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
            with app.app_context():
                from app.extensions import db
                db.engine.dispose()


if __name__ == "__main__":
    main()
