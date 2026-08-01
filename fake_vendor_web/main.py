"""
A tiny Flask app simulating a vendor with NO API -- just an HTML admin panel.
This is what Playwright will drive. Run separately on port 9002:
    python fake_vendor_web/main.py
In-memory storage + a hardcoded login, purely for practicing browser automation.
"""
from flask import Flask, request, redirect, session, render_template_string

app = Flask(__name__)
app.secret_key = "dev-only-secret"

_users = {}  # user_id -> dict

LOGIN_PAGE = """
<form method="post" action="/login">
  <input name="username" placeholder="username" />
  <input name="password" type="password" placeholder="password" />
  <button type="submit">Log In</button>
</form>
"""

CREATE_USER_PAGE = """
<h1>Create User</h1>
<form method="post" action="/users/create">
  <input name="user_id" placeholder="user_id" />
  <input name="email" placeholder="email" />
  <input name="full_name" placeholder="full_name" />
  <button type="submit">Create</button>
</form>
{% if error %}<p style="color:red">{{ error }}</p>{% endif %}
{% if success %}<p style="color:green">{{ success }}</p>{% endif %}
"""


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return LOGIN_PAGE
    username = request.form.get("username")
    password = request.form.get("password")
    if username == "admin" and password == "password123":
        session["logged_in"] = True
        return redirect("/users/new")
    return "Invalid credentials", 401


@app.route("/users/new", methods=["GET"])
def new_user_form():
    if not session.get("logged_in"):
        return redirect("/login")
    return render_template_string(CREATE_USER_PAGE)


@app.route("/users/create", methods=["POST"])
def create_user():
    if not session.get("logged_in"):
        return redirect("/login")
    user_id = request.form.get("user_id")
    email = request.form.get("email")
    full_name = request.form.get("full_name")

    if not user_id or not email:
        return render_template_string(CREATE_USER_PAGE, error="user_id and email are required"), 400

    if user_id in _users:
        return render_template_string(CREATE_USER_PAGE, error=f"User {user_id} already exists"), 409

    _users[user_id] = {"user_id": user_id, "email": email, "full_name": full_name}
    return render_template_string(CREATE_USER_PAGE, success=f"User {user_id} created")


@app.route("/users/<user_id>", methods=["GET"])
def get_user_json(user_id):
    """Not a 'real' vendor API -- just here so the Playwright adapter has an
    easy way to verify a user exists without scraping HTML. In a real vendor
    with no API at all, you'd instead check by navigating to a search page
    and reading the rendered result."""
    from flask import jsonify
    user = _users.get(user_id)
    if not user:
        return jsonify({"found": False}), 404
    return jsonify({"found": True, "user": user})


if __name__ == "__main__":
    app.run(port=9002, debug=True)
