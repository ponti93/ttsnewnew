import gradio as gr
from utils.analysis_utils import analyze_pronunciation  # your existing TTS/analysis code
import os

def gradio_fn(phrase, audio_path):
    return analyze_pronunciation(phrase, audio_path)

iface = gr.Interface(
    fn=gradio_fn,
    inputs=["text", "text"],  # adjust if using actual audio file input
    outputs="json"
)

if __name__ == "__main__":
    # Use environment variable or fallback to local port
    port = int(os.environ.get("GRADIO_PORT", 7860))
    iface.launch(
        server_name="127.0.0.1",
        server_port=port,
        share=False,
        prevent_thread_lock=True
    )
