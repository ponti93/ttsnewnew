from dotenv import load_dotenv
from pathlib import Path
import os
load_dotenv(Path(__file__).parent / ".env")
from flask import Flask, render_template, redirect, url_for, request, jsonify
from flask_login import LoginManager, current_user, login_required
from models.models import db, User, PracticeSession, PhonemeDetail
from sqlalchemy import func
from sqlalchemy import func as db_func

# -------------------------- --------
# Flask app setup
# -------------------------- --------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "supersecretkey")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# 🔹 Initialize DB
db.init_app(app)

# 🔹 Login manager
login_manager = LoginManager()
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# -------------------------- --------
# Blueprints
# -------------------------- --------
from auth.routes import auth_bp
app.register_blueprint(auth_bp, url_prefix='/auth')

# Import gradio server
from gradio_server import launch_server

# Start Gradio server in background thread
import threading
gradio_thread = threading.Thread(target=lambda: launch_server(app))
gradio_thread.daemon = True
gradio_thread.start()

# --------------------------
# Routes
# --------------------------
@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("practice"))
    return render_template("index.html")


@app.route("/practice")
@login_required
def practice():
    # Embed Gradio frontend via iframe
    gradio_url = os.environ.get("GRADIO_URL", "https://ttsnew.root.sx:7860")
    return render_template(
        "practice.html",
        gradio_url=gradio_url,
        user_id=current_user.id,
        is_authenticated=True
    )


@app.route('/progress')
@login_required
def progress():
    print(f"Fetching progress for user {current_user.id}")
    print(f"User authenticated: {current_user.is_authenticated}")
    
    try:
        # Get user's practice sessions
        practice_sessions = PracticeSession.query.filter_by(user_id=current_user.id).order_by(
            PracticeSession.created_at.desc()
        ).all()
        
        # Convert sessions to JSON-serializable format, but keep created_at as datetime
        sessions_data = []
        for session in practice_sessions:
            sessions_data.append({
                'created_at': session.created_at,  # Pass as datetime object
                'target_phrase': session.target_phrase,
                'overall_score': float(session.overall_score) if session.overall_score else 0,
                'word_accuracy': float(session.word_accuracy) if session.word_accuracy else 0,
                'phoneme_accuracy': float(session.phoneme_accuracy) if session.phoneme_accuracy else 0
            })
        practice_sessions = sessions_data
        print(f"Found {len(practice_sessions)} practice sessions")
        
        # Print details of each session (using dictionary access)
        for session in practice_sessions:
            print(f"Session: Phrase='{session['target_phrase']}', Score={session['overall_score']}, Created={session['created_at']}")
            
        # Debug information about the save_practice_session function
        print("\nChecking recent database activity:")
        all_sessions = PracticeSession.query.order_by(PracticeSession.created_at.desc()).limit(5).all()
        print(f"Last 5 practice sessions across all users:")
        for session in all_sessions:
            print(f"Session {session.id}: User={session.user_id}, Phrase='{session.target_phrase}', Score={session.overall_score}, Created={session.created_at}")
            
    except Exception as e:
        print(f"Error fetching practice sessions: {str(e)}")
        import traceback
        print(traceback.format_exc())
        practice_sessions = []
    
    # Calculate overall stats
    total_sessions = len(practice_sessions)
    if total_sessions > 0:
        avg_overall_score = sum(session['overall_score'] for session in practice_sessions) / total_sessions
        avg_word_accuracy = sum(session['word_accuracy'] for session in practice_sessions) / total_sessions
        avg_phoneme_accuracy = sum(session['phoneme_accuracy'] for session in practice_sessions) / total_sessions
        
        # Get most practiced phrases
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
        
        # Get problematic phonemes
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
        avg_overall_score = 0
        avg_word_accuracy = 0
        avg_phoneme_accuracy = 0
        most_practiced = []
        problematic_phonemes = []
    
    return render_template('progress.html',
                         practice_sessions=practice_sessions,
                         total_sessions=total_sessions,
                         avg_overall_score=avg_overall_score,
                         avg_word_accuracy=avg_word_accuracy,
                         avg_phoneme_accuracy=avg_phoneme_accuracy,
                         most_practiced=most_practiced,
                         problematic_phonemes=problematic_phonemes)



@app.before_request
def create_tables():
    db.create_all()


# --------------------------
# Entrypoint
# --------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    app.run(host="127.0.0.1", port=port)
