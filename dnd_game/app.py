from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)

# --- БАЗА ДАНИХ ---
def init_db():
    with sqlite3.connect("database.db") as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY,
                side TEXT, traveler_dec TEXT, ally TEXT, 
                trial_dec TEXT, item TEXT, sacrifice TEXT, 
                answer TEXT,acsesory TEXT, score INTEGER DEFAULT 0,last_event TEXT
            )
        """)
        cursor.execute("INSERT OR IGNORE INTO players (id, score) VALUES (1, 0)")
        conn.commit()

init_db()

def get_db():
    conn = sqlite3.connect("database.db")
    return conn, conn.cursor()

# --- МАРШРУТИ ---

@app.route("/")
def index():
    # При поверненні на головну — скидаємо прогрес для нової гри
    conn, cursor = get_db()
    cursor.execute("UPDATE players SET side=NULL, ally=NULL, item=NULL, answer=NULL,trial_dec=NULL,traveler_dec=NULL, score=0 WHERE id=1")
    conn.commit()
    conn.close()
    return render_template("index.html")

@app.route("/choose_side", methods=["GET", "POST"])
def choose_side():
    if request.method == "POST":
        side = request.form.get("side")
        # Світло дає +1, Тінь -1
        score_change = 1 if side == "Світло" else -1
        
        conn, cursor = get_db()
        cursor.execute("UPDATE players SET side=?, score=score+? WHERE id=1", (side, score_change))
        conn.commit()
        conn.close()
        return redirect(url_for("choose_ally"))
    return render_template("choose_side.html")
def update_db(column_name, value, score_to_add=0):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    query = f"""
        UPDATE players
        SET {column_name} = ?,
            score = score + ?
        WHERE id = 1
    """

    cursor.execute(query, (value, score_to_add))
    conn.commit()
    conn.close()





@app.route("/choose_ally", methods=["GET", "POST"])
def choose_ally():
    if request.method == "POST":
        ally = request.form.get("ally")
        conn, cursor = get_db()
        cursor.execute("UPDATE players SET ally=? WHERE id=1", (ally,))
        conn.commit()
        conn.close()
        return redirect(url_for("traveler"))
    return render_template("choose_ally.html")


@app.route("/traveler", methods=["GET", "POST"])
def traveler():
    if request.method == "POST":
        choice = request.form.get("choice")
        score_change=1 if choice=="help" else 0
        dec_text = "Ви допомогли старцю" if choice == "help" else "Ви пограбували мандрівника"
        update_db("traveler_dec", dec_text, score_change)
        return redirect(url_for("choose_item"))
    return render_template("traveler.html")


@app.route("/choose_item", methods=["GET", "POST"])
def choose_item():
    if request.method == "POST":
        item = request.form.get("item")
        # Бонус за артефакт (опціонально)
        bonus = 1 if "Світла" in item else -1 if "Тіні" in item else 0
        
        conn, cursor = get_db()
        cursor.execute("UPDATE players SET item=?, score=score+? WHERE id=1", (item, bonus))
        conn.commit()
        conn.close()
        return redirect(url_for("choose_acsesory"))
    return render_template("choose_item.html")

@app.route("/choose_acsesory", methods=["GET", "POST"])
def choose_acsesory():
    if request.method == "POST":
        item = request.form.get("acsesory")
        # Бонус за артефакт (опціонально)
        
        
        update_db("acsesory",item,)
        return redirect(url_for("get_trial"))
    return render_template("choose_acsesory.html")


@app.route("/trial", methods=["GET", "POST"])
def get_trial():
    if request.method == "POST":
        trial = request.form.get("trial")
        score_change = 1 if trial == "wisdom" else 0
        
        # Мудрість +1, сила 0
        
        dec_text = "Ви розгадали загадку сфінкса" if trial == "wisdom" else "Ви прорубали шлях силою"
        
        update_db("trial_dec", dec_text, score_change)
        return redirect(url_for("final_question"))
    return render_template("trial.html")


@app.route("/final_question", methods=["GET", "POST"])
def final_question():
    
    if request.method == "POST":
        answer = request.form.get("answer")
        # Вплив відповіді на фінал
        bonus = 1 if "милосердя" in answer.lower() else -1
        
        conn, cursor = get_db()
        cursor.execute("UPDATE players SET answer=?, score=score+? WHERE id=1", (answer, bonus))
        conn.commit()
        conn.close()
        return redirect(url_for("result"))
    return render_template("final_question.html")

@app.route("/result")
def result():
    conn, cursor = get_db()
    cursor.execute("SELECT side, ally, item, answer,trial_dec,traveler_dec,acsesory, score FROM players WHERE id=1")
    player = cursor.fetchone()
    conn.close()

    if not player or player[0] is None:
        return redirect(url_for("index"))

    side, ally, item, answer, trial_dec, traveler_dec,acsesory, score = player
    score = int(score) if score is not None else 0
    
    if score >= 3:
        final = "Світло перемогло. Ти став новим божеством порядку."
    elif score <= -3:
        final = "Тінь поглинула світ. Ти правиш руїнами як Темний Лорд."
    elif -2 <= score <= 2:
        final = "Ти обрав шлях смертного. Боги пішли, залишивши світ людям."
    else:
        final = "Світ розпався на шматки через твою нерішучість."

    return render_template(
        "result.html",
        side=side, ally=ally, item=item, answer=answer, score=score,trial_dec=trial_dec,traveler_dec=traveler_dec, final=final,acsesory=acsesory
    )

if __name__ == "__main__":
    app.run(debug=True)