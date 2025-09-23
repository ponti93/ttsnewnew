"""
Single-port version for Render (Flask + Gradio combined)
Run with: python render-single-port.py
"""

from dotenv import load_dotenv
load_dotenv()

import os
from flask import Flask, render_template, redirect, url_for, request, jsonify
from flask_login import LoginManager, current_user, login_required
from models.models import db, User, PracticeSession, PhonemeDetail

# -------------------------- Flask App --------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "supersecretkey")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Init DB and Login
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# -------------------------- Blueprints --------------------------
from auth.routes import auth_bp
app.register_blueprint(auth_bp, url_prefix='/auth')

# -------------------------- Gradio Mounting --------------------------
import gradio
from gradio_server import get_gradio_app

# Create and mount Gradio app
gradio_app = get_gradio_app(app)
gradio.mount_gradio_app(app, gradio_app, path="/gradio")

# -------------------------- Routes --------------------------
@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("practice"))
    return render_template("index.html")

@app.route("/practice")
@login_required
def practice():
    # Gradio is now served at /gradio
    return render_template("practice.html", gradio_url="/gradio", is_authenticated=True)

@app.route('/progress')
@login_required
def progress():
    try:
        practice_sessions = PracticeSession.query.filter_by(user_id=current_user.id).order_by(
            PracticeSession.created_at.desc()
        ).all()

        sessions_data = []
        for session in practice_sessions:
            sessions_data.append({
                'created_at': session.created_at,
                'target_phrase': session.target_phrase,
                'overall_score': float(session.overall_score) if session.overall_score else 0,
                'word_accuracy': float(session.word_accuracy) if session.word_accuracy else 0,
                'phoneme_accuracy': float(session.phoneme_accuracy) if session.phoneme_accuracy else 0
            })
        practice_sessions = sessions_data

        total_sessions = len(practice_sessions)
        if total_sessions > 0:
            avg_overall_score = sum(session['overall_score'] for session in practice_sessions) / total_sessions
            avg_word_accuracy = sum(session['word_accuracy'] for session in practice_sessions) / total_sessions
            avg_phoneme_accuracy = sum(session['phoneme_accuracy'] for session in practice_sessions) / total_sessions

            most_practiced = (
                PracticeSession.query.filter_by(user_id=current_user.id)
                .with_entities(
                    PracticeSession.target_phrase,
                    func.count(PracticeSession.id).label('count'),
                    func.avg(PracticeSession.overall_score).label('avg_score')
                )
                .group_by(PracticeSession.target_phrase)
                .order_by(func.count(PracticeSession.id).desc())
                .limit(5)
                .all()
            )

            problematic_phonemes = (
                PhonemeDetail.query.join(PracticeSession)
                .filter(PracticeSession.user_id == current_user.id)
                .filter(PhonemeDetail.is_correct == False)
                .with_entities(
                    PhonemeDetail.target_phoneme,
                    func.count(PhonemeDetail.id).label('error_count')
                )
                .group_by(PhonemeDetail.target_phoneme)
                .order_by(func.count(PhonemeDetail.id).desc())
                .limit(5)
                .all()
            )
        else:
            avg_overall_score = avg_word_accuracy = avg_phoneme_accuracy = 0
            most_practiced = problematic_phonemes = []

        return render_template(
            'progress.html',
            practice_sessions=practice_sessions,
            total_sessions=total_sessions,
            avg_overall_score=avg_overall_score,
            avg_word_accuracy=avg_word_accuracy,
            avg_phoneme_accuracy=avg_phoneme_accuracy,
            most_practiced=most_practiced,
            problematic_phonemes=problematic_phonemes
        )

    except Exception as e:
        import traceback
        print("Error:", e)
        print(traceback.format_exc())
        return f"Error: {str(e)}", 500

@app.before_request
def create_tables():
    db.create_all()

# -------------------------- Entrypoint --------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))  # Render provides PORT env var
    app.run(host="0.0.0.0", port=port)
