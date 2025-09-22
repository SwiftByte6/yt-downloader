import os
import re
import uuid
import subprocess
import time
from flask import Flask, render_template, request, send_from_directory, flash, redirect, url_for, session

# --- Configuration ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'a-super-secret-key-that-you-should-change'
DOWNLOAD_FOLDER = os.path.join(os.getcwd(), "downloads")
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

# --- Helper function for cleanup ---
def cleanup_old_files():
    # ... (existing cleanup code) ...
    try:
        for filename in os.listdir(DOWNLOAD_FOLDER):
            file_path = os.path.join(DOWNLOAD_FOLDER, filename)
            if time.time() - os.path.getmtime(file_path) > 600:
                os.remove(file_path)
    except Exception as e:
        print(f"Error during scheduled cleanup: {e}")

# --- Routes ---

@app.route('/')
def index():
    cleanup_old_files()
    return render_template('index.html')

@app.route('/download', methods=['POST'])
def download():
    url = request.form.get('url')
    choice = request.form.get('format')

    # ... (existing URL validation code) ...
    youtube_regex = (
        r'(https?://)?(www\.)?'
        '(youtube|youtu|youtube-nocookie)\.(com|be)/'
        '(watch\?v=|embed/|v/|.+\?v=)?([^&=%\?]{11})')
    if not url or not re.match(youtube_regex, url):
        flash("❌ Please enter a valid YouTube URL.", "error")
        return redirect(url_for('index'))

    try:
        session['unique_id'] = str(uuid.uuid4())
        flash("🚀 Starting your download...", "info")
        output_template = os.path.join(DOWNLOAD_FOLDER, f"{session['unique_id']}.%(ext)s")

        ydl_opts = [
            "yt-dlp",
            "-o", output_template,
            "--no-playlist",
            "--max-filesize", "500m",
            "--rm-cache-dir",
            "--no-check-certificate",
            "--force-ipv4",
            "--sleep-requests", "1"
        ]

        # --- ADDED: Logic to use cookies if the file exists ---
        cookies_file = os.path.join(os.getcwd(), "cookies.txt")
        if os.path.exists(cookies_file):
            ydl_opts.extend(["--cookies", cookies_file])
        # --------------------------------------------------------

        if choice == "mp3":
            ydl_opts.extend(["-x", "--audio-format", "mp3", "--audio-quality", "0"])
        else:  # mp4
            ydl_opts.extend(["-f", "bestvideo+bestaudio/best"])
            ydl_opts.extend(["--remux-video", "mp4"])

        ydl_opts.append(url)

        subprocess.run(ydl_opts, check=True, timeout=300)

        downloaded_file = None
        for file in os.listdir(DOWNLOAD_FOLDER):
            if file.startswith(session['unique_id']):
                downloaded_file = file
                break
        
        if downloaded_file:
            return redirect(url_for('serve_file', filename=downloaded_file))
        else:
            flash("❌ Could not find the downloaded file after processing.", "error")

    except subprocess.TimeoutExpired:
        flash("❌ Download timed out.", "error")
    except subprocess.CalledProcessError:
        flash("❌ Download failed. YouTube is blocking the server. If using cookies, they may be expired.", "error")
    except Exception as e:
        flash(f"❌ An unexpected error occurred.", "error")
    
    return redirect(url_for('index'))

@app.route('/serve/<filename>')
def serve_file(filename):
    # ... (existing serve_file code) ...
    try:
        file_path = os.path.join(DOWNLOAD_FOLDER, filename)
        if not os.path.exists(file_path):
             flash("❌ File not found.", "error")
             return redirect(url_for('index'))

        response = send_from_directory(DOWNLOAD_FOLDER, filename, as_attachment=True)
        
        @response.call_on_close
        def cleanup():
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"Error cleaning up file {file_path}: {e}")

        return response
    except Exception as e:
        flash(f"❌ Error serving file.", "error")
        return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)

