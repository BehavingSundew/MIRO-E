import os
import wave
from gtts import gTTS
from pydub import AudioSegment

class MiroAudioHandler:
    def __init__(self, lang='en', tld='com'):
        self.lang = lang
        self.tld = tld # Change to 'co.uk' or 'com.au' for different accents

    def generate_greeting(self, text, output_path="greeting.wav"):
        """Fetches audio from Google and resamples for MIRO-E."""
        temp_mp3 = "temp_speech.mp3"
        
        # 1. Get audio from Google
        tts = gTTS(text=text, lang=self.lang, tld=self.tld, slow=False)
        tts.save(temp_mp3)
        
        # 2. Resample to MIRO-E standard: 8000Hz, Mono, 16-bit
        # Pydub makes this very easy
        audio = AudioSegment.from_mp3(temp_mp3)
        audio = audio.set_frame_rate(8000).set_channels(1).set_sample_width(2)
        
        # 3. Export as a standard WAV file
        audio.export(output_path, format="wav")
        
        # Cleanup temp file
        if os.path.exists(temp_mp3):
            os.remove(temp_mp3)
            
        return output_path

    def get_raw_buffers(self, file_path):
        """Reads the WAV file in chunks for ROS streaming."""
        with wave.open(file_path, 'rb') as wf:
            chunk_size = 1024
            data = wf.readframes(chunk_size)
            while len(data) > 0:
                yield data
                data = wf.readframes(chunk_size)