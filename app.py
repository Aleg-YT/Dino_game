from flask import Flask, render_template, request, jsonify
import redis
import os

app = Flask(__name__)

# Подключаемся к Redis. host='redis' берется из названия сервиса в docker-compose
r = redis.Redis(host=os.environ.get('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/save_score', methods=['POST'])
def save_score():
    data = request.json
    name = data.get('name', '').strip()
    score = int(data.get('score', 0))

    if not name:
        return jsonify({'error': 'Имя не может быть пустым'}), 400

    # Проверяем, есть ли уже такое имя в базе
    if r.zscore('leaderboard', name) is not None:
        return jsonify({'error': 'Это имя уже занято, выбери другое!'}), 400

    # Добавляем результат (Redis сам отсортирует по очкам)
    r.zadd('leaderboard', {name: score})
    
    # Оставляем только Топ-100 (удаляем с конца списка всё, что ниже 100 места)
    r.zremrangebyrank('leaderboard', 0, -101)

    return jsonify({'success': True})

@app.route('/api/leaderboard', methods=['GET'])
def get_leaderboard():
    # Получаем Топ-100 по убыванию (от большего к меньшему)
    top_players = r.zrevrange('leaderboard', 0, 99, withscores=True)
    leaderboard = [{'name': name, 'score': int(score)} for name, score in top_players]
    return jsonify(leaderboard)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)