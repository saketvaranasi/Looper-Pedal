import pyaudio
import numpy as np
import keyboard
import time

# Parameters for audio
CHUNK = 512  # Smaller buffer size for reduced delay
FORMAT = pyaudio.paInt16  # 16-bit resolution
CHANNELS = 1  # Mono audio
RATE = 44100  # Sampling rate (44.1 kHz)
AMPLIFICATION_FACTOR = 3 #pq ume multiplier (2.0 = 200%)
SILENCE_THRESHOLD = 500  # Minimum amplitude to start recording

# Initialize PyAudio
audio = pyaudio.PyAudio()

def amplify_audio(data, factor):
    """Amplifies the audio data by a given factor."""
    audio_array = np.frombuffer(data, dtype=np.int16)
    amplified_array = np.clip(audio_array * factor, -32768, 32767).astype(np.int16)
    return amplified_array.tobytes()

def detect_audio_start():
    """Waits for a sound above the threshold to start recording."""
    stream = audio.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        input=True,
                        frames_per_buffer=CHUNK)
    print("Waiting for sound to start recording...")
    while True:
        data = stream.read(CHUNK, exception_on_overflow=False)
        audio_array = np.frombuffer(data, dtype=np.int16)
        if np.abs(audio_array).max() > SILENCE_THRESHOLD:  # Detect sound
            print("Sound detected. Recording...")
            stream.stop_stream()
            stream.close()
            return

def record_audio():
    """Records audio when sound is detected and stops on 'Q'."""
    frames = []
    stream = audio.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        input=True,
                        frames_per_buffer=CHUNK)
    
    print("Recording... Press 'Q' to stop.")
    try:
        while True:
            if keyboard.is_pressed('q'):
                print("Recording stopped.")
                break
            data = stream.read(CHUNK, exception_on_overflow=False)
            amplified_data = amplify_audio(data, AMPLIFICATION_FACTOR)
            frames.append(amplified_data)
    except Exception as e:
        print(f"Error: {e}")
    
    # Close the recording stream
    stream.stop_stream()
    stream.close()
    return frames

def play_audio(frames):
    """Plays the recorded audio in a seamless loop."""
    stream = audio.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        output=True,
                        frames_per_buffer=CHUNK)
    
    print("Playing loop... Press 'Ctrl+C' to stop playback.")
    try:
        while True:
            for frame in frames:
                stream.write(frame)
    except KeyboardInterrupt:
        print("\nPlayback stopped.")
    finally:
        stream.stop_stream()
        stream.close()

def main():
    print("Press 'P' to start the recording process.")
    while True:
        if keyboard.is_pressed('p'):
            print("Prepare to record. Start playing your guitar when ready.")
            detect_audio_start()  # Wait for sound before recording
            frames = record_audio()  # Start recording
            
            print("Do you want to play the loop? Press 'Space' to play or 'Esc' to exit.")
            while True:
                if keyboard.is_pressed('space'):
                    print("Playing loop...")
                    play_audio(frames)  # Play seamlessly without saving
                elif keyboard.is_pressed('esc'):
                    print("Exiting program.")
                    audio.terminate()
                    return
                time.sleep(0.1)  # Small delay to avoid high CPU usage

if __name__ == "__main__":
    main()
