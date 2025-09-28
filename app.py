from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from datetime import datetime, timedelta
import json
import os
import uuid
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import random
import string
import hashlib

app = Flask(__name__)
app.secret_key = 'skillswap-secret-key-2023'
app.config['STATIC_FOLDER'] = 'static'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Создаем папку для загрузок если не существует
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Настройки email (замените на реальные)
EMAIL_CONFIG = {
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'email': 'smtp@gmail.com',
    'password': '123'
}

# База данных пользователей
users_db = {
    'user1@example.com': {
        'username': 'Анна К.',
        'email': 'user1@example.com',
        'password': 'password123',
        'skills_offer': ['Графический дизайн', 'Фотография'],
        'skills_learn': ['Python', 'Веб-разработка'],
        'bio': 'Дизайнер с 5-летним опытом, хочу научиться программировать',
        'avatar': 'https://i.pravatar.cc/150?img=1',
        'created_at': '2023-01-15',
        'email_verified': True,
        'verification_token': None,
        'ip_address': '192.168.1.1',
        'is_blocked': False,
        'role': 'user'
    },
    'user2@example.com': {
        'username': 'Максим П.',
        'email': 'user2@example.com',
        'password': 'password123',
        'skills_offer': ['Python', 'JavaScript'],
        'skills_learn': ['Английский язык', 'Маркетинг'],
        'bio': 'Разработчик, ищу партнера для изучения английского',
        'avatar': 'https://i.pravatar.cc/150?img=5',
        'created_at': '2023-02-20',
        'email_verified': True,
        'verification_token': None,
        'ip_address': '192.168.1.2',
        'is_blocked': False,
        'role': 'user'
    },
    'admin@skillswap.com': {
        'username': 'Администратор',
        'email': 'admin@skillswap.com',
        'password': 'admin123',
        'skills_offer': [],
        'skills_learn': [],
        'bio': 'Администратор платформы SkillSwap',
        'avatar': 'https://i.pravatar.cc/150?img=29',
        'created_at': '2023-01-01',
        'email_verified': True,
        'verification_token': None,
        'ip_address': '192.168.1.100',
        'is_blocked': False,
        'role': 'admin'
    }
}

# База данных сообщений
messages_db = {}

# База данных чатов
chats_db = {}

# База данных для капчи
captcha_db = {}

# База данных для блокировок
blocked_ips = {}
blocked_emails = {}

# База данных для модерации
reported_messages = []
moderation_queue = []

skills_db = [
    {
        'id': 1,
        'name': 'Программирование',
        'category': 'IT',
        'description': 'Python, JavaScript, Java и другие языки программирования',
        'icon': 'code',
        'mentors_count': 12,
        'color': 'primary'
    },
    {
        'id': 2,
        'name': 'Языки',
        'category': 'Образование',
        'description': 'Английский, испанский, китайский и другие языки',
        'icon': 'globe',
        'mentors_count': 23,
        'color': 'secondary'
    },
    {
        'id': 3,
        'name': 'Музыка',
        'category': 'Искусство',
        'description': 'Гитара, фортепиано, вокал и другие музыкальные навыки',
        'icon': 'music',
        'mentors_count': 8,
        'color': 'yellow'
    }
]


def generate_captcha():
    """Генерация капчи"""
    captcha_text = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    captcha_id = str(uuid.uuid4())
    captcha_db[captcha_id] = captcha_text
    return captcha_id, captcha_text


def verify_captcha(captcha_id, user_input):
    """Проверка капчи"""
    if captcha_id in captcha_db and captcha_db[captcha_id].lower() == user_input.lower():
        del captcha_db[captcha_id]
        return True
    return False


def send_verification_email(email, verification_token):
    """Отправка email для подтверждения"""
    try:
        verification_url = f"http://localhost:5000/verify_email/{verification_token}"

        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG['email']
        msg['To'] = email
        msg['Subject'] = 'Подтверждение email - SkillSwap'

        body = f"""
        <h2>Добро пожаловать в SkillSwap!</h2>
        <p>Для завершения регистрации подтвердите ваш email адрес.</p>
        <p>Нажмите на ссылку ниже для подтверждения:</p>
        <a href="{verification_url}" style="background-color: #6366f1; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Подтвердить Email</a>
        <p>Если вы не регистрировались на SkillSwap, проигнорируйте это письмо.</p>
        """

        msg.attach(MIMEText(body, 'html'))

        server = smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port'])
        server.starttls()
        server.login(EMAIL_CONFIG['email'], EMAIL_CONFIG['password'])
        server.send_message(msg)
        server.quit()

        return True
    except Exception as e:
        print(f"Ошибка отправки email: {e}")
        return False


def get_user_ip():
    """Получение IP адреса пользователя"""
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0]
    else:
        return request.remote_addr


def is_user_blocked(email=None, ip=None):
    """Проверка блокировки пользователя"""
    if email and email in blocked_emails:
        return True
    if ip and ip in blocked_ips:
        return True
    return False


def check_auth():
    """Проверка аутентификации и блокировки"""
    if 'user_email' not in session:
        return False, 'Необходимо авторизоваться'

    user_email = session['user_email']
    user_ip = get_user_ip()

    if is_user_blocked(email=user_email, ip=user_ip):
        return False, 'Ваш аккаунт заблокирован'

    user = users_db.get(user_email)
    if not user:
        return False, 'Пользователь не найден'

    if not user.get('email_verified', False):
        return False, 'Email не подтвержден'

    return True, user


def get_user_chats(user_email):
    """Получить все чаты пользователя"""
    user_chats = []
    for chat_id, chat in chats_db.items():
        if user_email in chat['participants']:
            other_user_email = [p for p in chat['participants'] if p != user_email][0]
            other_user = users_db.get(other_user_email, {})

            last_message = None
            if chat_id in messages_db and messages_db[chat_id]:
                last_message = messages_db[chat_id][-1]

            user_chats.append({
                'chat_id': chat_id,
                'other_user': other_user,
                'last_message': last_message,
                'unread_count': chat['unread_count'].get(user_email, 0)
            })

    return user_chats


def get_or_create_chat(user1_email, user2_email):
    """Получить существующий чат или создать новый"""
    for chat_id, chat in chats_db.items():
        if set(chat['participants']) == {user1_email, user2_email}:
            return chat_id

    chat_id = str(uuid.uuid4())
    chats_db[chat_id] = {
        'participants': [user1_email, user2_email],
        'created_at': datetime.now().isoformat(),
        'unread_count': {user1_email: 0, user2_email: 0}
    }
    messages_db[chat_id] = []

    return chat_id


def moderate_message(message_text):
    """Модерация сообщения (простая проверка на запрещенные слова)"""
    forbidden_words = ['спам', 'мошенничество', 'обман', 'взлом']
    for word in forbidden_words:
        if word in message_text.lower():
            return False
    return True


@app.route('/')
def index():
    captcha_id, captcha_text = generate_captcha()
    session['captcha_id'] = captcha_id
    return render_template('index.html', skills=skills_db[:3], captcha_id=captcha_id)


@app.route('/login')
def login():
    captcha_id, captcha_text = generate_captcha()
    session['captcha_id'] = captcha_id
    return render_template('login.html', captcha_id=captcha_id)


@app.route('/verify_email/<token>')
def verify_email(token):
    for email, user in users_db.items():
        if user.get('verification_token') == token:
            user['email_verified'] = True
            user['verification_token'] = None
            return render_template('verify_success.html')

    return render_template('verify_error.html')


@app.route('/profile')
def profile():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        flash(user_or_error, 'error')
        return redirect(url_for('login'))

    return render_template('profile.html', user=user_or_error, skills=skills_db)


@app.route('/matches')
def matches():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        flash(user_or_error, 'error')
        return redirect(url_for('login'))

    current_user = user_or_error

    matches = []
    for email, user in users_db.items():
        if email != current_user['email'] and not user.get('is_blocked', False):
            common_skills_offer = set(current_user['skills_offer']) & set(user['skills_learn'])
            common_skills_learn = set(current_user['skills_learn']) & set(user['skills_offer'])

            if common_skills_offer or common_skills_learn:
                match_score = len(common_skills_offer) + len(common_skills_learn)
                matches.append({
                    'user': user,
                    'common_skills_offer': list(common_skills_offer),
                    'common_skills_learn': list(common_skills_learn),
                    'match_score': match_score
                })

    matches.sort(key=lambda x: x['match_score'], reverse=True)

    return render_template('matches.html', matches=matches, current_user=current_user)


@app.route('/messages')
def messages():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        flash(user_or_error, 'error')
        return redirect(url_for('login'))

    user = user_or_error
    user_chats = get_user_chats(user['email'])

    return render_template('messages.html', user=user, chats=user_chats)


@app.route('/chat/<chat_id>')
def chat(chat_id):
    auth_result, user_or_error = check_auth()
    if not auth_result:
        flash(user_or_error, 'error')
        return redirect(url_for('login'))

    user = user_or_error

    if chat_id not in chats_db or user['email'] not in chats_db[chat_id]['participants']:
        return redirect(url_for('messages'))

    chat_messages = messages_db.get(chat_id, [])
    other_user_email = [p for p in chats_db[chat_id]['participants'] if p != user['email']][0]
    other_user = users_db.get(other_user_email, {})

    if chat_id in chats_db:
        chats_db[chat_id]['unread_count'][user['email']] = 0

    return render_template('chat.html',
                           user=user,
                           other_user=other_user,
                           chat_messages=chat_messages,
                           chat_id=chat_id)


@app.route('/admin')
def admin():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        flash(user_or_error, 'error')
        return redirect(url_for('login'))

    if user_or_error.get('role') != 'admin':
        flash('Доступ запрещен', 'error')
        return redirect(url_for('index'))

    # Статистика для админ-панели
    stats = {
        'total_users': len(users_db),
        'active_chats': len(chats_db),
        'total_messages': sum(len(messages) for messages in messages_db.values()),
        'blocked_users': len(blocked_emails),
        'reported_messages': len(reported_messages)
    }

    return render_template('admin.html',
                           users=users_db,
                           blocked_emails=blocked_emails,
                           blocked_ips=blocked_ips,
                           reported_messages=reported_messages,
                           stats=stats)


# API endpoints
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    captcha_id = data.get('captcha_id')
    captcha_text = data.get('captcha_text')

    # Проверка капчи
    if not verify_captcha(captcha_id, captcha_text):
        return jsonify({'success': False, 'message': 'Неверная капча'})

    # Проверка блокировки по IP
    user_ip = get_user_ip()
    if is_user_blocked(ip=user_ip):
        return jsonify({'success': False, 'message': 'Доступ заблокирован'})

    if email in users_db:
        return jsonify({'success': False, 'message': 'Пользователь с таким email уже существует'})

    # Генерация токена верификации
    verification_token = str(uuid.uuid4())

    users_db[email] = {
        'username': username,
        'email': email,
        'password': password,
        'skills_offer': [],
        'skills_learn': [],
        'bio': '',
        'avatar': f'https://i.pravatar.cc/150?img={len(users_db) + 10}',
        'created_at': datetime.now().strftime('%Y-%m-%d'),
        'email_verified': False,
        'verification_token': verification_token,
        'ip_address': user_ip,
        'is_blocked': False,
        'role': 'user'
    }

    # Отправка email для подтверждения
    # if send_verification_email(email, verification_token):
    #     session['user_email'] = email
    #     return jsonify({
    #         'success': True,
    #         'message': 'Регистрация успешна! Проверьте ваш email для подтверждения.',
    #         'user': {
    #             'username': username,
    #             'email': email
    #         }
    #     })
    # else:
    #     return jsonify({'success': False, 'message': 'Ошибка отправки email для подтверждения'})


@app.route('/api/login', methods=['POST'])
def login_api():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    captcha_id = data.get('captcha_id')
    captcha_text = data.get('captcha_text')

    # Проверка капчи
    if not verify_captcha(captcha_id, captcha_text):
        return jsonify({'success': False, 'message': 'Неверная капча'})

    # Проверка блокировки
    user_ip = get_user_ip()
    if is_user_blocked(email=email, ip=user_ip):
        return jsonify({'success': False, 'message': 'Аккаунт заблокирован'})

    user = users_db.get(email)
    if user and user['password'] == password:
        if not user.get('email_verified', False):
            return jsonify({'success': False, 'message': 'Email не подтвержден. Проверьте вашу почту.'})

        session['user_email'] = email
        return jsonify({
            'success': True,
            'message': 'Вход выполнен успешно!',
            'user': {
                'username': user['username'],
                'email': user['email']
            }
        })

    return jsonify({'success': False, 'message': 'Неверный email или пароль'})


@app.route('/api/update_profile', methods=['POST'])
def update_profile():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        return jsonify({'success': False, 'message': user_or_error})

    user_email = session['user_email']
    user = users_db.get(user_email)

    data = request.json
    user['username'] = data.get('username', user['username'])
    user['bio'] = data.get('bio', user['bio'])
    user['skills_offer'] = data.get('skills_offer', user['skills_offer'])
    user['skills_learn'] = data.get('skills_learn', user['skills_learn'])

    return jsonify({'success': True, 'message': 'Профиль обновлен!'})


@app.route('/api/upload_avatar', methods=['POST'])
def upload_avatar():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        return jsonify({'success': False, 'message': user_or_error})

    if 'avatar' not in request.files:
        return jsonify({'success': False, 'message': 'Файл не выбран'})

    file = request.files['avatar']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'Файл не выбран'})

    if file and allowed_file(file.filename):
        filename = str(uuid.uuid4()) + '.' + file.filename.rsplit('.', 1)[1].lower()
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        user_email = session['user_email']
        users_db[user_email]['avatar'] = f'/static/uploads/{filename}'

        return jsonify({'success': True, 'message': 'Аватар обновлен!', 'avatar_url': f'/static/uploads/{filename}'})

    return jsonify({'success': False, 'message': 'Недопустимый формат файла'})


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}


@app.route('/api/send_message', methods=['POST'])
def send_message():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        return jsonify({'success': False, 'message': user_or_error})

    user_email = session['user_email']
    data = request.json
    receiver_email = data.get('receiver_email')
    message_text = data.get('message')

    if not receiver_email or not message_text:
        return jsonify({'success': False, 'message': 'Не все поля заполнены'})

    # Проверка модерации
    if not moderate_message(message_text):
        # Добавляем сообщение в очередь модерации
        moderation_queue.append({
            'sender_email': user_email,
            'receiver_email': receiver_email,
            'message_text': message_text,
            'timestamp': datetime.now().isoformat()
        })
        return jsonify({'success': False, 'message': 'Сообщение отправлено на модерацию'})

    # Получаем или создаем чат
    chat_id = get_or_create_chat(user_email, receiver_email)

    # Создаем сообщение
    message = {
        'id': str(uuid.uuid4()),
        'sender_email': user_email,
        'receiver_email': receiver_email,
        'text': message_text,
        'timestamp': datetime.now().isoformat(),
        'read': False,
        'moderated': True
    }

    # Сохраняем сообщение
    messages_db[chat_id].append(message)

    # Увеличиваем счетчик непрочитанных для получателя
    chats_db[chat_id]['unread_count'][receiver_email] += 1

    return jsonify({'success': True, 'message': 'Сообщение отправлено', 'chat_id': chat_id})


@app.route('/api/report_message', methods=['POST'])
def report_message():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        return jsonify({'success': False, 'message': user_or_error})

    data = request.json
    message_id = data.get('message_id')
    reason = data.get('reason')

    # Находим сообщение по ID
    for chat_id, messages in messages_db.items():
        for message in messages:
            if message['id'] == message_id:
                reported_messages.append({
                    'message_id': message_id,
                    'chat_id': chat_id,
                    'sender_email': message['sender_email'],
                    'receiver_email': message['receiver_email'],
                    'message_text': message['text'],
                    'reason': reason,
                    'reported_by': session['user_email'],
                    'timestamp': datetime.now().isoformat()
                })
                return jsonify({'success': True, 'message': 'Жалоба отправлена'})

    return jsonify({'success': False, 'message': 'Сообщение не найдено'})


@app.route('/api/get_messages/<chat_id>', methods=['GET'])
def get_messages(chat_id):
    auth_result, user_or_error = check_auth()
    if not auth_result:
        return jsonify({'success': False, 'message': user_or_error})

    user_email = session['user_email']

    if chat_id not in chats_db or user_email not in chats_db[chat_id]['participants']:
        return jsonify({'success': False, 'message': 'Чат не найден'})

    if chat_id in chats_db:
        chats_db[chat_id]['unread_count'][user_email] = 0

    return jsonify({'success': True, 'messages': messages_db.get(chat_id, [])})


@app.route('/api/get_chats', methods=['GET'])
def get_chats():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        return jsonify({'success': False, 'message': user_or_error})

    user_email = session['user_email']
    user_chats = get_user_chats(user_email)

    return jsonify({'success': True, 'chats': user_chats})


@app.route('/api/start_chat', methods=['POST'])
def start_chat():
    auth_result, user_or_error = check_auth()
    if not auth_result:
        return jsonify({'success': False, 'message': user_or_error})

    user_email = session['user_email']
    data = request.json
    other_user_email = data.get('other_user_email')

    if not other_user_email:
        return jsonify({'success': False, 'message': 'Пользователь не указан'})

    # Получаем или создаем чат
    chat_id = get_or_create_chat(user_email, other_user_email)

    return jsonify({'success': True, 'chat_id': chat_id})


# Админские API endpoints
@app.route('/api/admin/block_user', methods=['POST'])
def admin_block_user():
    auth_result, user_or_error = check_auth()
    if not auth_result or user_or_error.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Доступ запрещен'})

    data = request.json
    email = data.get('email')
    reason = data.get('reason', '')

    if email in users_db:
        blocked_emails[email] = {
            'email': email,
            'reason': reason,
            'blocked_by': session['user_email'],
            'blocked_at': datetime.now().isoformat()
        }
        users_db[email]['is_blocked'] = True
        return jsonify({'success': True, 'message': 'Пользователь заблокирован'})

    return jsonify({'success': False, 'message': 'Пользователь не найден'})


@app.route('/api/admin/unblock_user', methods=['POST'])
def admin_unblock_user():
    auth_result, user_or_error = check_auth()
    if not auth_result or user_or_error.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Доступ запрещен'})

    data = request.json
    email = data.get('email')

    if email in blocked_emails:
        del blocked_emails[email]
    if email in users_db:
        users_db[email]['is_blocked'] = False

    return jsonify({'success': True, 'message': 'Пользователь разблокирован'})


@app.route('/api/admin/block_ip', methods=['POST'])
def admin_block_ip():
    auth_result, user_or_error = check_auth()
    if not auth_result or user_or_error.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Доступ запрещен'})

    data = request.json
    ip = data.get('ip')
    reason = data.get('reason', '')

    blocked_ips[ip] = {
        'ip': ip,
        'reason': reason,
        'blocked_by': session['user_email'],
        'blocked_at': datetime.now().isoformat()
    }

    return jsonify({'success': True, 'message': 'IP адрес заблокирован'})


@app.route('/api/admin/unblock_ip', methods=['POST'])
def admin_unblock_ip():
    auth_result, user_or_error = check_auth()
    if not auth_result or user_or_error.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Доступ запрещен'})

    data = request.json
    ip = data.get('ip')

    if ip in blocked_ips:
        del blocked_ips[ip]

    return jsonify({'success': True, 'message': 'IP адрес разблокирован'})


@app.route('/api/admin/get_all_messages', methods=['GET'])
def admin_get_all_messages():
    auth_result, user_or_error = check_auth()
    if not auth_result or user_or_error.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Доступ запрещен'})

    all_messages = []
    for chat_id, messages in messages_db.items():
        for message in messages:
            message_with_chat = message.copy()
            message_with_chat['chat_id'] = chat_id
            all_messages.append(message_with_chat)

    all_messages.sort(key=lambda x: x['timestamp'], reverse=True)

    return jsonify({'success': True, 'messages': all_messages})


@app.route('/api/admin/delete_message', methods=['POST'])
def admin_delete_message():
    auth_result, user_or_error = check_auth()
    if not auth_result or user_or_error.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Доступ запрещен'})

    data = request.json
    message_id = data.get('message_id')
    chat_id = data.get('chat_id')

    if chat_id in messages_db:
        messages_db[chat_id] = [msg for msg in messages_db[chat_id] if msg['id'] != message_id]

    return jsonify({'success': True, 'message': 'Сообщение удалено'})


@app.route('/api/logout', methods=['POST'])
def logout():
    session.pop('user_email', None)
    return jsonify({'success': True, 'message': 'Вы вышли из системы'})


@app.route('/api/captcha', methods=['GET'])
def get_captcha():
    captcha_id, captcha_text = generate_captcha()
    session['captcha_id'] = captcha_id
    return jsonify({'success': True, 'captcha_id': captcha_id, 'captcha_text': captcha_text})

@app.route('/captcha/<captcha_id>')
def get_captcha_text(captcha_id):
    """Получить текст капчи по ID"""
    captcha_text = captcha_db.get(captcha_id, '')
    return jsonify({'text': captcha_text})

# Контекстный процессор для передачи данных во все шаблоны
@app.context_processor
def inject_global_data():
    return {
        'users_db': users_db,
        'captcha_db': captcha_db
    }

if __name__ == '__main__':
    app.run(debug=True)