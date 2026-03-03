from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room
import random
import time
import threading

app = Flask(__name__)
app.config['SECRET_KEY'] = 'trivia_battle_secret_2024'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# ── Question Bank ──────────────────────────────────────────────────────────────
QUESTIONS = [
    {"q": "What is the atomic number of an element?", "options": ["Number of neutrons", "Number of protons", "Number of electrons and neutrons", "Atomic mass"], "answer": "Number of protons"},
    {"q": "Which element has the chemical symbol 'Na'?", "options": ["Nitrogen", "Neon", "Sodium", "Nickel"], "answer": "Sodium"},
    {"q": "What is the most abundant element in the universe?", "options": ["Oxygen", "Carbon", "Hydrogen", "Helium"], "answer": "Hydrogen"},
    {"q": "Which group on the periodic table is known as the noble gases?", "options": ["Group 1", "Group 2", "Group 17", "Group 18"], "answer": "Group 18"},
    {"q": "What is the symbol for gold?", "options": ["Ag", "Au", "Gd", "Go"], "answer": "Au"},
    {"q": "Which element is a liquid at room temperature?", "options": ["Mercury", "Iron", "Sodium", "Aluminum"], "answer": "Mercury"},
    {"q": "What do elements in the same group have in common?", "options": ["Same atomic mass", "Same number of neutrons", "Same number of valence electrons", "Same number of energy levels"], "answer": "Same number of valence electrons"},
    {"q": "Which element has the symbol 'Fe'?", "options": ["Fluorine", "Iron", "Francium", "Fermium"], "answer": "Iron"},
    {"q": "What is the lightest element on the periodic table?", "options": ["Helium", "Hydrogen", "Lithium", "Carbon"], "answer": "Hydrogen"},
    {"q": "What is the atomic mass mainly determined by?", "options": ["Protons only", "Electrons only", "Protons and neutrons", "Neutrons only"], "answer": "Protons and neutrons"},
    {"q": "Which family of elements is highly reactive and located in Group 1?", "options": ["Halogens", "Noble gases", "Alkali metals", "Transition metals"], "answer": "Alkali metals"},
    {"q": "What is the symbol for potassium?", "options": ["P", "Pt", "K", "Po"], "answer": "K"},
    {"q": "Which element is essential for breathing and has the symbol 'O'?", "options": ["Osmium", "Oxygen", "Oganesson", "Oxide"], "answer": "Oxygen"},
    {"q": "What are the horizontal rows on the periodic table called?", "options": ["Groups", "Periods", "Families", "Columns"], "answer": "Periods"},
    {"q": "Which element is a halogen?", "options": ["Chlorine", "Neon", "Magnesium", "Calcium"], "answer": "Chlorine"},
    {"q": "What is the symbol for silver?", "options": ["Si", "Ag", "Sv", "Sl"], "answer": "Ag"},
    {"q": "Which element has atomic number 6?", "options": ["Carbon", "Calcium", "Copper", "Cobalt"], "answer": "Carbon"},
    {"q": "What is the symbol for helium?", "options": ["H", "He", "Hl", "Hm"], "answer": "He"},
    {"q": "Which type of elements are good conductors of heat and electricity?", "options": ["Metals", "Nonmetals", "Metalloids", "Noble gases"], "answer": "Metals"},
    {"q": "Which element is found in all organic compounds?", "options": ["Hydrogen", "Oxygen", "Carbon", "Nitrogen"], "answer": "Carbon"},
    {"q": "What is the symbol for calcium?", "options": ["Ca", "Cl", "C", "Cal"], "answer": "Ca"},
    {"q": "Which element is in Group 17 and is very reactive?", "options": ["Neon", "Fluorine", "Argon", "Helium"], "answer": "Fluorine"},
    {"q": "What is the atomic number of oxygen?", "options": ["6", "7", "8", "9"], "answer": "8"},
    {"q": "Which element is used in pencils?", "options": ["Diamond", "Graphite (Carbon)", "Lead", "Silicon"], "answer": "Graphite (Carbon)"},
    {"q": "What are vertical columns on the periodic table called?", "options": ["Periods", "Rows", "Groups", "Levels"], "answer": "Groups"},
    {"q": "Which element has the symbol 'Mg'?", "options": ["Manganese", "Magnesium", "Mercury", "Molybdenum"], "answer": "Magnesium"},
    {"q": "Which element is a noble gas?", "options": ["Nitrogen", "Oxygen", "Neon", "Chlorine"], "answer": "Neon"},
    {"q": "What is the symbol for iron?", "options": ["Ir", "In", "Fe", "Fi"], "answer": "Fe"},
    {"q": "Which element has atomic number 1?", "options": ["Helium", "Hydrogen", "Lithium", "Beryllium"], "answer": "Hydrogen"},
    {"q": "Which element is a metalloid?", "options": ["Silicon", "Sodium", "Sulfur", "Scandium"], "answer": "Silicon"},
    {"q": "What is the symbol for nitrogen?", "options": ["Ni", "N", "Nt", "Ng"], "answer": "N"},
    {"q": "Which element is needed for strong bones and teeth?", "options": ["Iron", "Calcium", "Sodium", "Zinc"], "answer": "Calcium"},
    {"q": "Which element has the symbol 'Cl'?", "options": ["Calcium", "Chlorine", "Copper", "Chromium"], "answer": "Chlorine"},
    {"q": "What is the atomic number of carbon?", "options": ["4", "5", "6", "7"], "answer": "6"},
    {"q": "Which element is a transition metal?", "options": ["Oxygen", "Iron", "Helium", "Fluorine"], "answer": "Iron"},
    {"q": "What is the symbol for aluminum?", "options": ["Al", "Am", "Au", "An"], "answer": "Al"},
    {"q": "Which element is the main component of the Sun?", "options": ["Oxygen", "Hydrogen", "Carbon", "Iron"], "answer": "Hydrogen"},
    {"q": "Which element has the symbol 'Zn'?", "options": ["Zirconium", "Zinc", "Xenon", "Zircon"], "answer": "Zinc"},
    {"q": "What is the atomic number of helium?", "options": ["1", "2", "3", "4"], "answer": "2"},
    {"q": "Which element is a nonmetal?", "options": ["Copper", "Sulfur", "Silver", "Gold"], "answer": "Sulfur"},
    {"q": "What is the symbol for phosphorus?", "options": ["Ph", "P", "Ps", "Po"], "answer": "P"},
    {"q": "Which element is in Group 2 and known as an alkaline earth metal?", "options": ["Calcium", "Chlorine", "Carbon", "Copper"], "answer": "Calcium"},
    {"q": "Which element has atomic number 11?", "options": ["Sodium", "Silicon", "Sulfur", "Scandium"], "answer": "Sodium"},
    {"q": "What is the symbol for copper?", "options": ["Co", "Cu", "Cp", "Cr"], "answer": "Cu"},
    {"q": "Which element is used in balloons to make them float?", "options": ["Hydrogen", "Oxygen", "Helium", "Nitrogen"], "answer": "Helium"},
    {"q": "Which element has the symbol 'K'?", "options": ["Krypton", "Potassium", "Kelvin", "Kobalt"], "answer": "Potassium"},
    {"q": "What is the atomic number of nitrogen?", "options": ["5", "6", "7", "8"], "answer": "7"},
    {"q": "Which element is a halogen found in table salt?", "options": ["Chlorine", "Fluorine", "Neon", "Argon"], "answer": "Chlorine"},
    {"q": "What is the symbol for lead?", "options": ["Ld", "Le", "Pb", "Pl"], "answer": "Pb"},
    {"q": "Which element has atomic number 17?", "options": ["Argon", "Chlorine", "Sulfur", "Phosphorus"], "answer": "Chlorine"},
]

# ── Game State ─────────────────────────────────────────────────────────────────
rooms = {}  # room_code -> { players, scores, question_index, phase, used_questions }

def make_room(code):
    return {
        "players": {},       # sid -> name
        "scores": {},        # name -> score
        "question_index": 0,
        "phase": "lobby",    # lobby | question | answer | finished
        "current_question": None,
        "answers_received": {},
        "used_questions": [],
        "timer_thread": None,
    }

def get_next_question(room):
    available = [q for q in QUESTIONS if q not in room["used_questions"]]
    if not available:
        return None
    q = random.choice(available)
    room["used_questions"].append(q)
    return q

def broadcast_scoreboard(code):
    room = rooms[code]
    scores = sorted(room["scores"].items(), key=lambda x: x[1], reverse=True)
    socketio.emit("scoreboard", {"scores": scores}, room=code)

def run_question_round(code):
    room = rooms[code]
    question = get_next_question(room)
    if not question or room["question_index"] >= 10:
        room["phase"] = "finished"
        broadcast_scoreboard(code)
        socketio.emit("game_over", {"scores": sorted(room["scores"].items(), key=lambda x: x[1], reverse=True)}, room=code)
        return

    room["current_question"] = question
    room["answers_received"] = {}
    room["phase"] = "question"
    room["question_index"] += 1

    socketio.emit("new_question", {
        "question": question["q"],
        "options": question["options"],
        "number": room["question_index"],
        "total": 10,
    }, room=code)

    # 15-second countdown then reveal answer
    for i in range(15, 0, -1):
        if room["phase"] != "question":
            return
        socketio.emit("timer", {"seconds": i}, room=code)
        time.sleep(1)

    reveal_answer(code)

def reveal_answer(code):
    room = rooms[code]
    if room["phase"] != "question":
        return
    room["phase"] = "answer"
    correct = room["current_question"]["answer"]

    # Award points for fast correct answers (if not already awarded)
    socketio.emit("reveal_answer", {
        "correct_answer": correct,
        "answers": room["answers_received"],
    }, room=code)

    broadcast_scoreboard(code)
    time.sleep(3)

    if room["phase"] == "answer":
        t = threading.Thread(target=run_question_round, args=(code,))
        t.daemon = True
        t.start()

# ── Routes ─────────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

# ── Socket Events ──────────────────────────────────────────────────────────────
@socketio.on('create_room')
def on_create_room(data):
    name = data.get('name', 'Player').strip() or 'Player'
    code = str(random.randint(1000, 9999))
    while code in rooms:
        code = str(random.randint(1000, 9999))

    rooms[code] = make_room(code)
    rooms[code]["players"][request.sid] = name
    rooms[code]["scores"][name] = 0
    join_room(code)

    emit('room_created', {'code': code, 'name': name})
    emit('player_list', {'players': list(rooms[code]["scores"].keys())}, room=code)

@socketio.on('join_room_event')
def on_join_room(data):
    code = data.get('code', '').strip()
    name = data.get('name', 'Player').strip() or 'Player'

    if code not in rooms:
        emit('error', {'message': 'Room not found! Check the code.'})
        return
    if rooms[code]["phase"] != "lobby":
        emit('error', {'message': 'Game already in progress!'})
        return

    rooms[code]["players"][request.sid] = name
    rooms[code]["scores"][name] = 0
    join_room(code)

    emit('room_joined', {'code': code, 'name': name})
    socketio.emit('player_list', {'players': list(rooms[code]["scores"].keys())}, room=code)
    socketio.emit('chat_message', {'msg': f'⚡ {name} joined the battle!'}, room=code)

@socketio.on('start_game')
def on_start_game(data):
    code = data.get('code')
    if code not in rooms:
        return
    room = rooms[code]
    if room["phase"] != "lobby":
        return
    if len(room["players"]) < 1:
        return

    room["phase"] = "starting"
    socketio.emit('game_starting', {}, room=code)
    time.sleep(2)

    t = threading.Thread(target=run_question_round, args=(code,))
    t.daemon = True
    t.start()

@socketio.on('submit_answer')
def on_submit_answer(data):
    code = data.get('code')
    answer = data.get('answer')
    time_left = data.get('time_left', 0)

    if code not in rooms:
        return
    room = rooms[code]
    if room["phase"] != "question":
        return

    name = room["players"].get(request.sid, "Unknown")
    if name in room["answers_received"]:
        return  # already answered

    correct = room["current_question"]["answer"]
    is_correct = answer == correct
    points = 0
    if is_correct:
        points = 100 + (time_left * 5)  # bonus for speed
        room["scores"][name] = room["scores"].get(name, 0) + points

    room["answers_received"][name] = {
        "answer": answer,
        "correct": is_correct,
        "points": points,
    }

    emit('answer_received', {'correct': is_correct, 'points': points})

    # If everyone answered, reveal early
    if len(room["answers_received"]) >= len(room["players"]):
        reveal_answer(code)

@socketio.on('disconnect')
def on_disconnect():
    for code, room in list(rooms.items()):
        if request.sid in room["players"]:
            name = room["players"].pop(request.sid)
            room["scores"].pop(name, None)
            leave_room(code)
            if not room["players"]:
                del rooms[code]
            else:
                socketio.emit('player_list', {'players': list(room["scores"].keys())}, room=code)
                socketio.emit('chat_message', {'msg': f'💨 {name} left the game.'}, room=code)
            break

if __name__ == '__main__':
    print("\n🎮 Trivia Battle Server Starting...")
    print("🌐 Open your browser at: http://127.0.0.1:5000\n")
    import os

    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host="0.0.0.0", port=port, debug=False, allow_unsafe_werkzeug=True)
