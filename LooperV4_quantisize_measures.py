import pyaudio as pyaudio
import numpy as np
import keyboard
import time

# ===== PARAMETERS =====
CHUNK = 512
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100
AMPLIFICATION_FACTOR = 3
SILENCE_THRESHOLD = 500

# Musical settings
BPM = 120                # Beats per minute
BEATS_PER_MEASURE = 4    # e.g., 4/4 time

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
        if np.abs(audio_array).max() > SILENCE_THRESHOLD:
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
    
    stream.stop_stream()
    stream.close()
    return frames


def quantize_to_measures(frames, bpm=BPM, beats_per_measure=BEATS_PER_MEASURE):
    """Trims or pads the audio to fit exact measures based on BPM."""
    print("\nQuantizing loop length to musical measures...")

    full_audio = b"".join(frames)
    samples = np.frombuffer(full_audio, dtype=np.int16)

    samples_per_measure = int(RATE * 60 / bpm * beats_per_measure)
    total_samples = len(samples)

    # Round to nearest full measure
    nearest_measure_samples = int(round(total_samples / samples_per_measure) * samples_per_measure)

    if nearest_measure_samples <= 0:
        print("Not enough audio data to quantize.")
        return frames

    # Trim or pad
    if total_samples > nearest_measure_samples:
        samples = samples[:nearest_measure_samples]
        print("Trimmed extra samples to fit exact measures.")
    else:
        pad = nearest_measure_samples - total_samples
        samples = np.pad(samples, (0, pad), mode='constant')
        print("Padded end with silence to complete full measures.")

    loop_duration = nearest_measure_samples / RATE
    measures = nearest_measure_samples / samples_per_measure
    print(f"Final loop: {loop_duration:.2f} sec = {measures:.2f} measures @ {bpm} BPM\n")

    return [samples.tobytes()]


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
def generate_click():
    """Generate a short metronome click sound."""
    click_length = int(0.01 * RATE)   # 10 ms click
    click = np.zeros(click_length, dtype=np.int16)
    click[:100] = 20000               # sharp transient click
    return click.tobytes()

def play_metronome(bpm=BPM):
    """Play a metronome click at the given BPM until 'M' is pressed again."""
    interval = 60.0 / bpm
    click_sound = generate_click()

    stream = audio.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        output=True)

    print("Metronome ON. Press 'M' again to stop.")

    try:
        while True:
            if keyboard.is_pressed('m'):   # toggle off
                time.sleep(0.3)
                print("Metronome OFF.")
                break

            stream.write(click_sound)
            time.sleep(interval)
    finally:
        stream.stop_stream()
        stream.close()


def main():
    print("Press 'P' to start recording. Press 'M' to toggle metronome.")
    while True:

        if keyboard.is_pressed('m'):
            time.sleep(0.3)  # debounce
            play_metronome()

        if keyboard.is_pressed('p'):
            print("Prepare to record. Start playing when ready.")
            detect_audio_start()
            frames = record_audio()

            frames = quantize_to_measures(frames, bpm=BPM, beats_per_measure=BEATS_PER_MEASURE)

            print("Do you want to play the loop? Press 'Space' to play or 'Esc' to exit.")
            while True:
                if keyboard.is_pressed('space'):
                    print("Playing loop...")
                    play_audio(frames)
                elif keyboard.is_pressed('esc'):
                    print("Exiting program.")
                    audio.terminate()
                    return
                time.sleep(0.1)



if __name__ == "__main__":
    main()
