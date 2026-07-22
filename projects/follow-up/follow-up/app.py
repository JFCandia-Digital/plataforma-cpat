import os
import warnings
from flask import Flask
from flask_cors import CORS
from smorest_crud import CRUD
from flask_smorest import Api
from dotenv import load_dotenv
from flask_migrate import Migrate
from flask_seeder import FlaskSeeder
from config import db, cache, check_permission
from routes.follow_up import blp as FollowUpBlueprint
from routes.law import blp as LawBlueprint
from routes.axis import blp as AxisBlueprint
from routes.initiative import blp as InitiativeBlueprint
from routes.oae import blp as OaeBlueprint
from routes.phase import blp as PhaseBlueprint
from routes.form import blp as FormBlueprint
from routes.section import blp as SectionBlueprint
from routes.question import blp as QuestionBlueprint
from routes.item import blp as ItemBlueprint
from routes.period import blp as PeriodBlueprint
from routes.massive_load import blp as MassiveLoadBlueprint
from routes.subgroup import blp as SubgroupBlueprint
from routes.plan import blp as PlanBlueprint
from routes.implement import blp as ImplementBlueprint
from routes.otf import blp as OtfBlueprint
from jobs.scheduler import init_scheduler, scheduler


warnings.filterwarnings(
    "ignore",
    message="Multiple schemas resolved to the name "
)

def create_app(db_url=None):
    app = Flask(__name__)
    load_dotenv()

    """ Exeptions """
    app.config["PROPAGATE_EXCEPTIONS"] = True

    """ Swagger """
    app.config["API_TITLE"] = "Follow-Up API Services"
    app.config["API_VERSION"] = "v1"
    app.config["OPENAPI_VERSION"] = "3.0.3"
    app.config["OPENAPI_URL_PREFIX"] = "/follow-up"
    app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
    app.config["OPENAPI_SWAGGER_UI_URL"] = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    """ Database """
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url or os.getenv(
        "DATABASE_URL", "sqlite:///data.db")
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    """ Cache """
    cache.init_app(app)

    db.init_app(app)

    """ Seeder """
    seeder = FlaskSeeder()
    seeder.init_app(app, db)

    Migrate(app, db)
    CRUD(app)

    api = Api(app)
    check_permission.init_app(app, os.getenv(
        "AUTHORIZER_URL", "http://authorizer:8001"))
    prefix ="/follow-up"
    api.register_blueprint(FollowUpBlueprint, url_prefix=prefix)
    api.register_blueprint(LawBlueprint, url_prefix=prefix)
    api.register_blueprint(AxisBlueprint, url_prefix=prefix)
    api.register_blueprint(InitiativeBlueprint, url_prefix=prefix)
    api.register_blueprint(OaeBlueprint, url_prefix=prefix)
    api.register_blueprint(PhaseBlueprint, url_prefix=prefix)
    api.register_blueprint(FormBlueprint, url_prefix=prefix)
    api.register_blueprint(SectionBlueprint, url_prefix=prefix)
    api.register_blueprint(QuestionBlueprint, url_prefix=prefix)
    api.register_blueprint(ItemBlueprint, url_prefix=prefix)
    api.register_blueprint(PeriodBlueprint, url_prefix=prefix)
    api.register_blueprint(MassiveLoadBlueprint, url_prefix=prefix)
    api.register_blueprint(SubgroupBlueprint, url_prefix=prefix)
    api.register_blueprint(PlanBlueprint, url_prefix=prefix)
    api.register_blueprint(ImplementBlueprint, url_prefix=prefix)
    api.register_blueprint(OtfBlueprint, url_prefix=prefix)

    CORS(app, expose_headers=["X-OAE-ID", "X-ROLE-ID"])

    with app.app_context():
        if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
            init_scheduler(app)
            scheduler.app = app
    return app
