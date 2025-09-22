import os
import re # Import the regular expression module
import uuid
import subprocess
from flask import Flask, render_template, request, send_from_directory, flash, redirect, url_for, session

# --- Configuration ---
app = Flask(__name__)
# IMPORTANT: Change this to your own secret key for security
app.config['SECRET_KEY'] = 'a-super-secret-key-that-you-should-change'
DOWNLOAD_FOLDER = os.path.join(os.getcwd(), "downloads")
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/download', methods=['POST'])
def download():
    url = request.form.get('url')
    choice = request.form.get('format')

    # --- NEW: YouTube URL Validation ---
    # This pattern checks for standard youtube.com and youtu.be links
    youtube_regex = (
        r'(https?://)?(www\.)?'
        '(youtube|youtu|youtube-nocookie)\.(com|be)/'
        '(watch\?v=|embed/|v/|.+\?v=)?([^&=%\?]{11})')
    
    if not url or not re.match(youtube_regex, url):
        # If the URL is empty or doesn't match the pattern, flash an error
        flash("❌ Please enter a valid YouTube URL.", "error")
        return redirect(url_for('index'))
    # --- End of New Code ---

    try:
        session['unique_id'] = str(uuid.uuid4())
        flash("🚀 Starting your download... Please be patient.", "info")

        output_template = os.path.join(DOWNLOAD_FOLDER, f"{session['unique_id']}.%(ext)s")
        
        # NOTE: Using the direct path to FFmpeg can prevent hosting issues.
        # If you have FFmpeg at a known location on your server, use this:
        # "--ffmpeg-location", "/path/to/your/ffmpeg/bin"
        ydl_opts = [
            "yt-dlp", "-o", output_template, "--no-playlist", "--max-filesize", "500m","--ffmpeg-location", "C:/ffmpeg/bin" # Use your actual path here
        ]

        if choice == "mp3":
            ydl_opts.extend(["-x", "--audio-format", "mp3", "--audio-quality", "0"])
        else:  # mp4
            ydl_opts.extend(["-f", "bestvideo+bestaudio/best", "--remux-video", "mp4"])
        
        ydl_opts.append(url)
        
        # Using check=True will raise an error if yt-dlp fails
        subprocess.run(ydl_opts, check=True, timeout=300)

        downloaded_file = None
        for file in os.listdir(DOWNLOAD_FOLDER):
            if file.startswith(session['unique_id']):
                downloaded_file = file
                break
        
        if downloaded_file:
            return redirect(url_for('serve_file', filename=downloaded_file))
        else:
            flash("❌ Could not find the downloaded file on the server.", "error")

    except subprocess.TimeoutExpired:
        flash("❌ Download timed out. The video may be too long.", "error")
    except subprocess.CalledProcessError:
        # This catches errors from yt-dlp, like for private or deleted videos
        flash("❌ Download failed. The video may be private, deleted, or region-locked.", "error")
    except Exception as e:
        flash(f"❌ An unexpected error occurred: {e}", "error")
    
    return redirect(url_for('index'))


@app.route('/serve/<filename>')
def serve_file(filename):
    """ Serves the downloaded file to the user and then cleans it up. """
    try:
        # Basic security check
        if ".." in filename or filename.startswith("/"):
            raise ValueError("Invalid filename")

        file_path = os.path.join(DOWNLOAD_FOLDER, filename)
        if not os.path.exists(file_path):
             flash("❌ File not found.", "error")
             return redirect(url_for('index'))

        response = send_from_directory(DOWNLOAD_FOLDER, filename, as_attachment=True)
        
        # Clean up the file after it's sent
        @response.call_on_close
        def cleanup():
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"Error cleaning up file {file_path}: {e}")

        return response

    except Exception as e:
        flash(f"❌ Error serving file: {e}", "error")
        return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)

