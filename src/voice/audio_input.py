"""
Audio Input - Microphone handling with push-to-talk functionality

This module handles real-time audio capture from a microphone with support for
push-to-talk recording. It manages audio streaming and buffering for voice input.

Key Features:
- 16kHz mono recording (optimized for Whisper)
- Push-to-talk recording mode
- Real-time audio buffering
- WAV file export for testing/debugging

Author: XPlane ATC AI Project
"""

import pyaudio
import wave
import threading
import time
from collections import deque
import logging

logger = logging.getLogger(__name__)


class AudioInput:
    """
    Handles microphone input with push-to-talk functionality.

    This class manages audio capture from a microphone, buffering audio data
    during recording sessions triggered by push-to-talk events.

    Audio Format:
        - Sample Rate: 16kHz (optimal for Whisper STT)
        - Channels: 1 (mono)
        - Format: 16-bit PCM
        - Chunk Size: 1024 samples

    Attributes:
        config: Configuration object
        recording (bool): Whether currently recording
        audio_buffer (deque): Buffer storing audio chunks during recording
        CHUNK (int): Number of frames per buffer
        FORMAT: PyAudio sample format (16-bit PCM)
        CHANNELS (int): Number of audio channels (1 = mono)
        RATE (int): Sample rate in Hz
    """

    def __init__(self, config):
        """
        Initialize AudioInput with configuration.

        Args:
            config: Configuration object with voice settings
        """
        self.config = config
        self.recording = False
        self.audio_buffer = deque(maxlen=100)  # Store last 10 seconds at 16kHz

        # Audio settings optimized for Whisper
        self.CHUNK = 1024  # Frames per buffer
        self.FORMAT = pyaudio.paInt16  # 16-bit PCM
        self.CHANNELS = 1  # Mono
        self.RATE = 16000  # 16kHz sample rate (Whisper's native rate)

        # PyAudio instance and stream
        self.audio = pyaudio.PyAudio()
        self.stream = None

        logger.info("AudioInput initialized (16kHz mono, 16-bit PCM)")

    def start_listening(self):
        """
        Start the audio input stream from the microphone.

        Opens the audio stream using the configured input device (or default if not specified).
        The stream will continuously capture audio, but only buffer it when recording is active.

        Raises:
            Exception: If the audio stream cannot be opened
        """
        device_index = self.config.get('voice.input_device')

        try:
            self.stream = self.audio.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=self.CHUNK,
                stream_callback=None  # We'll read manually for better control
            )

            logger.info(f"Microphone ready (device: {device_index or 'default'})")

        except Exception as e:
            logger.error(f"Failed to open audio stream: {e}")
            raise

    def stop_listening(self):
        """
        Stop the audio input stream and clean up resources.

        Closes the audio stream and terminates PyAudio. Call this when done
        with audio input to free system resources.
        """
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            logger.debug("Audio stream closed")

        self.audio.terminate()
        logger.info("AudioInput stopped")

    def start_recording(self):
        """
        Start recording audio (push-to-talk pressed).

        Clears the audio buffer and begins storing incoming audio chunks.
        Call this when the user activates push-to-talk.
        """
        self.recording = True
        self.audio_buffer.clear()
        logger.debug("Recording started")

    def stop_recording(self):
        """
        Stop recording and return captured audio data.

        Stops the recording process and returns all buffered audio data
        as a single bytes object. Call this when push-to-talk is released.

        Returns:
            bytes: Raw audio data (16-bit PCM, 16kHz, mono)
        """
        self.recording = False
        num_chunks = len(self.audio_buffer)
        duration = (num_chunks * self.CHUNK) / self.RATE

        logger.debug(f"Recording stopped ({num_chunks} chunks, ~{duration:.1f}s)")

        # Convert buffer to single audio data block
        audio_data = b''.join(self.audio_buffer)
        return audio_data

    def is_recording(self):
        """
        Check if currently recording.

        Returns:
            bool: True if recording, False otherwise
        """
        return self.recording

    def read_audio_chunk(self):
        """
        Read one chunk of audio from the microphone.

        This method should be called repeatedly in a loop to continuously
        read audio. If recording is active, the chunk will be added to the buffer.

        Returns:
            bytes: Audio data chunk, or None if error/stream not active
        """
        if self.stream and not self.stream.is_stopped():
            try:
                # Read audio chunk (non-blocking)
                data = self.stream.read(self.CHUNK, exception_on_overflow=False)

                # Add to buffer if recording
                if self.recording:
                    self.audio_buffer.append(data)

                return data

            except Exception as e:
                logger.error(f"Error reading audio: {e}")
                return None
        return None

    def save_recording(self, audio_data, filename="test_recording.wav"):
        """
        Save recorded audio to a WAV file for testing/debugging.

        Args:
            audio_data (bytes): Raw audio data from stop_recording()
            filename (str): Output WAV file path
        """
        try:
            wf = wave.open(filename, 'wb')
            wf.setnchannels(self.CHANNELS)
            wf.setsampwidth(self.audio.get_sample_size(self.FORMAT))
            wf.setframerate(self.RATE)
            wf.writeframes(audio_data)
            wf.close()

            logger.info(f"Recording saved to {filename}")

        except Exception as e:
            logger.error(f"Failed to save recording: {e}")

    def get_audio_info(self):
        """
        Get information about the audio configuration.

        Returns:
            dict: Audio configuration details
        """
        return {
            'sample_rate': self.RATE,
            'channels': self.CHANNELS,
            'format': 'PCM_16',
            'chunk_size': self.CHUNK,
            'buffer_max_chunks': self.audio_buffer.maxlen,
            'buffer_max_duration_sec': (self.audio_buffer.maxlen * self.CHUNK) / self.RATE
        }

    def list_audio_devices(self):
        """
        List all available audio input devices.

        Returns:
            list: List of dictionaries with device information
        """
        devices = []
        for i in range(self.audio.get_device_count()):
            device_info = self.audio.get_device_info_by_index(i)
            if device_info['maxInputChannels'] > 0:  # Input device
                devices.append({
                    'index': i,
                    'name': device_info['name'],
                    'channels': device_info['maxInputChannels'],
                    'sample_rate': int(device_info['defaultSampleRate'])
                })
        return devices
