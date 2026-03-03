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
    {"q": "What planet is known as the Red Planet?", "options": ["Mars", "Venus", "Jupiter", "Saturn"], "answer": "Mars"},
    {"q": "How many sides does a hexagon have?", "options": ["5", "6", "7", "8"], "answer": "6"},
    {"q": "What is the capital of Japan?", "options": ["Seoul", "Beijing", "Tokyo", "Bangkok"], "answer": "Tokyo"},
    {"q": "Who painted the Mona Lisa?", "options": ["Van Gogh", "Picasso", "Da Vinci", "Monet"], "answer": "Da Vinci"},
    {"q": "What is the largest ocean on Earth?", "options": ["Atlantic", "Indian", "Arctic", "Pacific"], "answer": "Pacific"},
    {"q": "What gas do plants absorb from the atmosphere?", "options": ["Oxygen", "Nitrogen", "Carbon Dioxide", "Hydrogen"], "answer": "Carbon Dioxide"},
    {"q": "How many bones are in the adult human body?", "options": ["196", "206", "216", "226"], "answer": "206"},
    {"q": "What is the fastest land animal?", "options": ["Lion", "Horse", "Cheetah", "Leopard"], "answer": "Cheetah"},
    {"q": "In what year did World War II end?", "options": ["1943", "1944", "1945", "1946"], "answer": "1945"},
    {"q": "What element has the chemical symbol 'O'?", "options": ["Gold", "Oxygen", "Osmium", "Oganesson"], "answer": "Oxygen"},
    {"q": "What is the smallest country in the world?", "options": ["Monaco", "San Marino", "Vatican City", "Liechtenstein"], "answer": "Vatican City"},
    {"q": "How many strings does a standard guitar have?", "options": ["4", "5", "6", "7"], "answer": "6"},
    {"q": "What language has the most native speakers?", "options": ["English", "Spanish", "Hindi", "Mandarin"], "answer": "Mandarin"},
    {"q": "What is the square root of 144?", "options": ["11", "12", "13", "14"], "answer": "12"},
    {"q": "Which planet is closest to the Sun?", "options": ["Venus", "Mercury", "Earth", "Mars"], "answer": "Mercury"},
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
