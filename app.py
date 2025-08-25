from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_required, login_user, current_user, logout_user

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///diary.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите в систему'
login_manager.login_message_category = 'error'


# Модели базы данных
class Users(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)

    def __repr__(self):
        return f'<User {self.username}>'


class Card(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    subtitle = db.Column(db.String(200))
    text = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    def __repr__(self):
        return f'<Card {self.title}>'


# Создание таблиц
with app.app_context():
    db.create_all()


@login_manager.user_loader
def load_user(user_id):
    return Users.query.get(int(user_id))


@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if len(username) < 3:
            flash('Имя пользователя должно содержать минимум 3 символа', 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash('Пароль должен содержать минимум 6 символов', 'error')
            return render_template('register.html')

        if password != confirm_password:
            flash('Пароли не совпадают', 'error')
            return render_template('register.html')

        if Users.query.filter_by(username=username).first():
            flash('Пользователь с таким именем уже существует', 'error')
            return render_template('register.html')

        hashed_password = generate_password_hash(password)
        new_user = Users(username=username, password=hashed_password)

        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Регистрация прошла успешно! Теперь вы можете войти.', 'success')
            return redirect(url_for('login'))
        except:
            db.session.rollback()
            flash('Ошибка при регистрации', 'error')
            return render_template('register.html')

    return render_template('register.html')


@app.route("/login/", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = Users.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('Вы успешно вошли в систему!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Неверное имя пользователя или пароль', 'error')

    return render_template('login.html')


@app.route('/logout/')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('home'))


@app.route('/')
def index():
    if current_user.is_authenticated:
        cards = Card.query.filter_by(user_id=current_user.id).order_by(Card.id.desc()).all()
        return render_template('index.html', cards=cards)
    else:
        return redirect(url_for('home'))


@app.route('/home')
def home():
    return render_template('home.html')


@app.route('/card/<int:id>')
@login_required
def card(id):
    card_item = Card.query.get(id)
    if not card_item:
        flash('Карточка не найдена', 'error')
        return redirect(url_for('index'))

    if card_item.user_id != current_user.id:
        flash('У вас нет доступа к этой карточке', 'error')
        return redirect(url_for('index'))

    return render_template('card_detail.html', card=card_item)


@app.route('/create')
@login_required
def create():
    return render_template('create.html')


@app.route('/form_create', methods=['GET', 'POST'])
@login_required
def form_create():
    if request.method == 'POST':
        title = request.form['title']
        subtitle = request.form.get('subtitle', '')
        text = request.form['text']

        if not title or not text:
            flash('Заголовок и текст обязательны для заполнения', 'error')
            return redirect(url_for('create'))

        new_card = Card(
            title=title,
            subtitle=subtitle,
            text=text,
            user_id=current_user.id
        )

        try:
            db.session.add(new_card)
            db.session.commit()
            flash('Карточка успешно создана!', 'success')
            return redirect(url_for('index'))
        except:
            db.session.rollback()
            flash('Ошибка при создании карточки', 'error')
            return redirect(url_for('create'))

    return redirect(url_for('create'))


if __name__ == "__main__":
    app.run(debug=True)