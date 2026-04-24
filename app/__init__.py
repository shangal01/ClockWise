from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail

# Initialize extensions
db   = SQLAlchemy()
mail = Mail()


def create_app():
    app = Flask(
        __name__,
        template_folder='../templates',
        static_folder='../static'
    )

    # Load config
    app.config.from_object('config.Config')

    # Init extensions
    db.init_app(app)
    mail.init_app(app)

    # Register blueprints
    from app.controllers.auth_routes     import auth
    from app.controllers.client_routes   import client_bp
    from app.controllers.business_routes import business

    app.register_blueprint(auth)
    app.register_blueprint(client_bp)
    app.register_blueprint(business)

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('403.html'), 403

    @app.errorhandler(500)
    def server_error(e):
        return render_template('404.html'), 500

    # Create tables if needed
    with app.app_context():
        db.create_all()

    return app
