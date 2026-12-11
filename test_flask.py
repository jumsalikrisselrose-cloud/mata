from flask import Flask
from app.database.connection import init_db

init_db()
app = Flask(__name__)

@app.get("/")
def home():
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)