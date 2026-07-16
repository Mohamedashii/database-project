from flask import Flask, jsonify, redirect, url_for
from config import config_by_name
from database import init_db

# Blueprints
from modules.auth import auth_bp, current_user
from modules.students import students_bp
from modules.attendance import attendance_bp
from modules.fees import fees_bp
from modules.leaves import leaves_bp
from modules.contacts import contacts_bp
from modules.reports import reports_bp
from modules.atm import atm_bp, init_wallet_table


def create_app(env="development"):
    """
    Application factory. Creates and configures the Flask app.
    Usage: app = create_app("development")
    """
    app = Flask(__name__)
    app.config.from_object(config_by_name[env])

    # Register all blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(fees_bp)
    app.register_blueprint(leaves_bp)
    app.register_blueprint(contacts_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(atm_bp)

    # ---------- Core routes ----------

    @app.route("/")
    def index():
        user = current_user()
        if user:
            return redirect(url_for("dashboard"))
        return redirect(url_for("auth.login"))

    @app.route("/dashboard")
    def dashboard():
        user = current_user()
        if not user:
            return redirect(url_for("auth.login"))
        return jsonify({
            "message": f"Welcome, {user['username']}",
            "role": user["role"],
        })

    @app.route("/health")
    def health():
        """Simple health-check endpoint, useful for uptime monitoring."""
        return jsonify({"status": "ok"})

    # ---------- Error handlers ----------

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Internal server error"}), 500

    return app


# Create the app instance at module level (needed for `flask run` / gunicorn)
app = create_app("development")


if __name__ == "__main__":
    # Make sure tables exist before the server starts
    init_db()
    init_wallet_table()

    app.run(debug=app.config.get("DEBUG", True), host="0.0.0.0", port=5000)