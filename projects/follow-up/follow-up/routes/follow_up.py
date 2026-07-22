from flask_smorest import Blueprint


blp = Blueprint("Follow-Up", __name__, description="Follow Up")


@blp.route("/")
def get():
    message = "Hello World, Follow-Up"
    return message, 200
