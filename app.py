"""
Trading Bot V1 - Aplicación Flask
Aplicación web escalable para análisis de trading automático
"""

from flask import Flask
from config.settings import config
from views.main_routes import main_bp
from views.ml_routes import ml_bp
from views.admin_routes import admin_bp

def create_app(config_object=None):
    """Factory function para crear la aplicación Flask"""
    app = Flask(__name__)
    
    # Configuración
    if config_object:
        app.config.from_object(config_object)
    else:
        app.config.from_object(config)
    
    # Registrar Blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(ml_bp)
    app.register_blueprint(admin_bp)
    
    return app

# Crear instancia de la aplicación
app = create_app()

if __name__ == '__main__':
    print("🚀============================================================🚀")
    print("    TRADING BOT V1 - Dashboard Web Escalable")
    print("================================================================")
    print(f"📊 Dashboard disponible en: http://localhost:{config.PORT}")
    print(f"🔄 Actualizaciones automáticas cada {config.AUTO_REFRESH_INTERVAL_MS//1000} segundos")
    print("🏗️  Arquitectura escalable con blueprints")
    print("📦 Modelos y servicios separados")
    print("================================================================")
    print()
    
    app.run(
        debug=config.DEBUG,
        host=config.HOST,
        port=config.PORT
    )