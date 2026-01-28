"""
Blueprints del Trading Bot
Registro centralizado de todas las rutas
"""

from .main_routes import main_bp
from .ml_routes import ml_bp  
from .admin_routes import admin_bp

def register_blueprints(app):
    """Registra todos los blueprints en la aplicación Flask"""
    app.register_blueprint(main_bp)
    app.register_blueprint(ml_bp)
    app.register_blueprint(admin_bp)