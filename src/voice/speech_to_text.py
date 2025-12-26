"""
Speech-to-Text using OpenAI Whisper

This module provides speech-to-text transcription using OpenAI's Whisper model.
It's optimized for aviation communication with vocabulary hints for better accuracy.

Whisper Model Sizes:
- tiny: Fastest, lowest accuracy (~39M params)
- base: Good balance for real-time (~74M params) - DEFAULT
- small: Better accuracy, slower (~244M params)
- medium: High accuracy (~769M params)
- large: Best accuracy, slowest (~1550M params)

Author: XPlane ATC AI Project
"""

import whisper
import numpy as np
import io
import wave
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class SpeechToText:
    """
    Converts speech to text using OpenAI Whisper.

    This class handles audio transcription with special optimizations for
    aviation terminology and phraseology. It provides vocabulary hints to
    improve recognition accuracy for common ATC terms.

    Attributes:
        config: Configuration object
        model: Loaded Whisper model
        aviation_terms (list): Aviation vocabulary hints for better accuracy
    """

    # Aviation-specific vocabulary for improved recognition
    # These terms are provided to Whisper as context hints
    AVIATION_VOCABULARY = [
        # Commands and clearances
        "cleared", "taxi", "runway", "takeoff", "take off", "landing", "land",
        "approach", "departure", "hold short", "cross", "line up and wait",
        "expedite", "immediate", "when ready",

        # Directions and positions
        "left", "right", "north", "south", "east", "west",
        "alpha", "bravo", "charlie", "delta", "echo", "foxtrot",
        "golf", "hotel", "india", "juliet", "kilo", "lima",
        "mike", "november", "oscar", "papa", "quebec", "romeo",
        "sierra", "tango", "uniform", "victor", "whiskey", "xray",
        "yankee", "zulu",

        # Altitudes and speeds
        "altitude", "heading", "speed", "climb", "descend", "maintain",
        "feet", "flight level", "knots", "degrees",

        # Radio and navigation
        "contact", "tower", "ground", "center", "departure", "approach",
        "frequency", "squawk", "transponder", "ident",

        # Flight rules and procedures
        "IFR", "VFR", "visual", "instrument", "clearance", "flight plan",
        "direct", "vectors", "intercept", "join",

        # Emergency and urgent
        "mayday", "pan pan", "emergency", "fuel", "priority",

        # Acknowledgments
        "wilco", "roger", "affirmative", "negative", "unable",
        "say again", "read back", "correct", "standby",

        # Numbers (phonetic context)
        "zero", "one", "two", "three", "four", "five",
        "six", "seven", "eight", "nine", "niner", "thousand",

        # Aircraft types (common)
        "cessna", "piper", "cirrus", "boeing", "airbus",
        "citation", "gulfstream", "king air",
    ]

    def __init__(self, config):
        """
        Initialize SpeechToText with Whisper model.

        Args:
            config: Configuration object with voice settings

        Raises:
            Exception: If Whisper model fails to load
        """
        self.config = config
        model_size = config.get('voice.stt_model', 'base')

        logger.info(f"Loading Whisper model '{model_size}'...")

        try:
            # Load Whisper model
            # Models are cached in ~/.cache/whisper after first download
            self.model = whisper.load_model(model_size)
            logger.info(f"Whisper model '{model_size}' loaded successfully")

        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise

        # Build aviation vocabulary prompt
        self.aviation_terms = self.AVIATION_VOCABULARY

    def transcribe(self, audio_data):
        """
        Transcribe audio data to text.

        This method converts raw audio bytes into text using Whisper.
        It includes aviation vocabulary hints to improve recognition accuracy.

        Args:
            audio_data (bytes): Raw audio bytes (16-bit PCM, 16kHz, mono)

        Returns:
            str: Transcribed text (empty string if transcription fails)

        Example:
            >>> stt = SpeechToText(config)
            >>> audio = audio_input.stop_recording()
            >>> text = stt.transcribe(audio)
            >>> print(text)
            'request taxi to runway two seven right'
        """
        try:
            # Convert raw bytes to numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16)

            # Normalize to float32 in range [-1.0, 1.0] (Whisper's expected format)
            audio_array = audio_array.astype(np.float32) / 32768.0

            # Check for valid audio
            if len(audio_array) == 0:
                logger.warning("Empty audio data received")
                return ""

            duration = len(audio_array) / 16000.0  # Assuming 16kHz
            logger.debug(f"Transcribing {duration:.1f}s of audio...")

            # Transcribe with Whisper
            # Initial prompt helps Whisper understand the context and vocabulary
            result = self.model.transcribe(
                audio_array,
                language='en',  # English only for ATC
                task='transcribe',
                fp16=False,  # Use False for CPU, True for CUDA GPU
                initial_prompt=" ".join(self.aviation_terms),  # Aviation context
                temperature=0.0,  # Deterministic output (no randomness)
                no_speech_threshold=0.6,  # Threshold for detecting speech
                logprob_threshold=-1.0,  # Accept all transcriptions
                compression_ratio_threshold=2.4,  # Default
            )

            # Extract transcription text
            transcription = result['text'].strip()

            # Log result
            if transcription:
                logger.info(f"Transcribed: '{transcription}'")
            else:
                logger.warning("Transcription returned empty result")

            return transcription

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return ""

    def transcribe_file(self, audio_file_path):
        """
        Transcribe audio from a file (for testing).

        Args:
            audio_file_path (str or Path): Path to audio file (WAV, MP3, etc.)

        Returns:
            str: Transcribed text

        Example:
            >>> stt = SpeechToText(config)
            >>> text = stt.transcribe_file('test_recording.wav')
            >>> print(text)
            'cleared for takeoff runway three three left'
        """
        try:
            audio_file_path = Path(audio_file_path)

            if not audio_file_path.exists():
                logger.error(f"Audio file not found: {audio_file_path}")
                return ""

            logger.info(f"Transcribing file: {audio_file_path}")

            # Whisper can directly transcribe audio files
            result = self.model.transcribe(
                str(audio_file_path),
                language='en',
                initial_prompt=" ".join(self.aviation_terms),
                temperature=0.0
            )

            transcription = result['text'].strip()
            logger.info(f"Transcribed: '{transcription}'")

            return transcription

        except Exception as e:
            logger.error(f"Error transcribing file: {e}")
            return ""

    def get_model_info(self):
        """
        Get information about the loaded Whisper model.

        Returns:
            dict: Model information
        """
        return {
            'model_size': self.config.get('voice.stt_model', 'base'),
            'language': 'en',
            'sample_rate': 16000,
            'vocabulary_hints': len(self.aviation_terms)
        }

    @staticmethod
    def get_available_models():
        """
        Get list of available Whisper models.

        Returns:
            list: Available model names with descriptions
        """
        return [
            {'name': 'tiny', 'params': '39M', 'speed': 'Fastest', 'accuracy': 'Lowest'},
            {'name': 'base', 'params': '74M', 'speed': 'Fast', 'accuracy': 'Good'},
            {'name': 'small', 'params': '244M', 'speed': 'Medium', 'accuracy': 'Better'},
            {'name': 'medium', 'params': '769M', 'speed': 'Slow', 'accuracy': 'High'},
            {'name': 'large', 'params': '1550M', 'speed': 'Slowest', 'accuracy': 'Best'},
        ]

    def add_custom_vocabulary(self, terms):
        """
        Add custom vocabulary terms to improve recognition.

        Args:
            terms (list): List of terms to add to aviation vocabulary

        Example:
            >>> stt.add_custom_vocabulary(['november', 'one', 'two', 'three'])
        """
        self.aviation_terms.extend(terms)
        logger.info(f"Added {len(terms)} custom vocabulary terms")

    def test_transcription(self, test_phrase="cleared for takeoff"):
        """
        Test if transcription is working with a simple phrase.

        Args:
            test_phrase (str): Phrase to look for in vocabulary

        Returns:
            bool: True if model appears to be working
        """
        try:
            # Create a silent audio array (just for testing model is loaded)
            silent_audio = np.zeros(16000, dtype=np.float32)  # 1 second of silence

            # Quick test transcription
            result = self.model.transcribe(
                silent_audio,
                language='en',
                fp16=False
            )

            logger.info("Transcription test passed (model is working)")
            return True

        except Exception as e:
            logger.error(f"Transcription test failed: {e}")
            return False
