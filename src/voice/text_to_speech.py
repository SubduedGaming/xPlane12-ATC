"""
Text-to-Speech for ATC Voice Output

This module provides text-to-speech functionality for simulating ATC voice responses.
It uses pyttsx3 for offline, cross-platform TTS with a queuing system for async playback.

Features:
- Async speech queuing (non-blocking)
- Configurable voice rate/speed
- Male/female voice selection
- Thread-safe queue management

Author: XPlane ATC AI Project
"""

import pyttsx3
import threading
import queue
import logging
import time

logger = logging.getLogger(__name__)


class TextToSpeech:
    """
    Converts text to speech with queuing for async playback.

    This class manages TTS output with a queue-based system that allows
    multiple messages to be spoken sequentially without blocking the main thread.

    Attributes:
        config: Configuration object
        engine: pyttsx3 TTS engine
        speech_queue: Queue of text to speak
        speaking (bool): Whether currently speaking
        worker_thread: Background thread for speech processing
    """

    def __init__(self, config):
        """
        Initialize TextToSpeech engine.

        Args:
            config: Configuration object with voice settings
        """
        self.config = config
        self.engine = None
        self.speech_queue = queue.Queue()
        self.speaking = False
        self.worker_thread = None
        self._stop_event = threading.Event()

        # Initialize TTS engine
        self._initialize_engine()

    def _initialize_engine(self):
        """Initialize pyttsx3 engine with configured settings."""
        try:
            self.engine = pyttsx3.init()

            # Configure speech rate (words per minute)
            rate = self.config.get('voice.tts_rate', 150)
            self.engine.setProperty('rate', rate)

            # Configure volume (0.0 to 1.0)
            volume = self.config.get('voice.tts_volume', 0.9)
            self.engine.setProperty('volume', volume)

            # Try to find an appropriate voice
            voices = self.engine.getProperty('voices')
            preferred_voice = self._select_voice(voices)

            if preferred_voice:
                self.engine.setProperty('voice', preferred_voice.id)
                logger.info(f"TTS: Using voice '{preferred_voice.name}'")
            else:
                logger.warning("TTS: Using default voice")

            logger.info(f"TTS initialized (rate={rate} wpm, volume={volume})")

        except Exception as e:
            logger.error(f"Failed to initialize TTS engine: {e}")
            raise

    def _select_voice(self, voices):
        """
        Select the best voice for ATC (prefer male voice).

        Args:
            voices: List of available voices from pyttsx3

        Returns:
            Voice object or None
        """
        if not voices:
            return None

        # Preference order: male > female > any
        male_voices = []
        female_voices = []

        for voice in voices:
            name_lower = voice.name.lower()

            # Try to identify male voices
            if any(keyword in name_lower for keyword in ['male', 'david', 'alex', 'james', 'mark']):
                if 'female' not in name_lower:
                    male_voices.append(voice)

            # Try to identify female voices
            elif any(keyword in name_lower for keyword in ['female', 'samantha', 'victoria', 'karen']):
                female_voices.append(voice)

        # Prefer male voice for ATC realism
        if male_voices:
            return male_voices[0]
        elif female_voices:
            return female_voices[0]
        else:
            return voices[0]  # Fallback to first available

    def start(self):
        """
        Start the TTS worker thread.

        This begins the background thread that processes the speech queue.
        Must be called before using speak() method.
        """
        if self.worker_thread and self.worker_thread.is_alive():
            logger.warning("TTS worker already running")
            return

        self._stop_event.clear()
        self.worker_thread = threading.Thread(
            target=self._speech_worker,
            daemon=True,
            name="TTS-Worker"
        )
        self.worker_thread.start()
        logger.info("TTS worker thread started")

    def stop(self):
        """
        Stop the TTS worker thread and clear the queue.

        Signals the worker thread to stop and waits for it to finish.
        Clears any remaining queued messages.
        """
        logger.info("Stopping TTS...")

        # Signal worker to stop
        self._stop_event.set()
        self.speech_queue.put(None)  # Wake up worker if waiting

        # Wait for worker to finish
        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=2.0)

        # Clear any remaining items
        self.clear_queue()

        logger.info("TTS stopped")

    def speak(self, text, blocking=False):
        """
        Speak text using TTS.

        Args:
            text (str): Text to speak
            blocking (bool): If True, wait for speech to complete before returning.
                           If False, add to queue and return immediately.

        Example:
            >>> tts = TextToSpeech(config)
            >>> tts.start()
            >>> tts.speak("November one two three four five, cleared for takeoff")
        """
        if not text or not text.strip():
            logger.warning("Empty text provided to speak()")
            return

        if blocking:
            # Speak immediately and wait
            self._speak_sync(text)
        else:
            # Add to queue for async playback
            self.speech_queue.put(text)
            logger.debug(f"Added to speech queue: '{text[:50]}...'")

    def _speak_sync(self, text):
        """
        Speak text synchronously (blocking).

        Args:
            text (str): Text to speak
        """
        try:
            logger.info(f"Speaking: '{text}'")
            self.speaking = True

            # Use pyttsx3 to speak
            self.engine.say(text)
            self.engine.runAndWait()

        except Exception as e:
            logger.error(f"TTS error: {e}")

        finally:
            self.speaking = False

    def _speech_worker(self):
        """
        Worker thread that processes the speech queue.

        This runs in a background thread and speaks queued messages
        sequentially. It continues until stop() is called.
        """
        logger.debug("TTS worker thread started")

        while not self._stop_event.is_set():
            try:
                # Wait for next message (with timeout to check stop event)
                text = self.speech_queue.get(timeout=0.5)

                # Check for stop signal
                if text is None or self._stop_event.is_set():
                    break

                # Speak the message
                self._speak_sync(text)

                # Mark task as done
                self.speech_queue.task_done()

            except queue.Empty:
                # Timeout reached, check stop event and continue
                continue

            except Exception as e:
                logger.error(f"Error in speech worker: {e}")

        logger.debug("TTS worker thread stopped")

    def is_speaking(self):
        """
        Check if currently speaking.

        Returns:
            bool: True if currently speaking, False otherwise
        """
        return self.speaking

    def get_queue_size(self):
        """
        Get number of messages waiting in speech queue.

        Returns:
            int: Number of queued messages
        """
        return self.speech_queue.qsize()

    def clear_queue(self):
        """
        Clear all pending speech messages from the queue.

        This removes all queued messages but does not interrupt
        currently playing speech.
        """
        cleared = 0
        while not self.speech_queue.empty():
            try:
                self.speech_queue.get_nowait()
                cleared += 1
            except queue.Empty:
                break

        if cleared > 0:
            logger.info(f"Cleared {cleared} messages from speech queue")

    def wait_until_done(self, timeout=None):
        """
        Wait until all queued speech has completed.

        Args:
            timeout (float): Maximum time to wait in seconds (None = wait forever)

        Returns:
            bool: True if queue is empty, False if timeout reached
        """
        try:
            # Wait for queue to be empty
            start_time = time.time()

            while not self.speech_queue.empty() or self.speaking:
                if timeout and (time.time() - start_time) > timeout:
                    logger.warning(f"wait_until_done() timeout after {timeout}s")
                    return False

                time.sleep(0.1)

            return True

        except Exception as e:
            logger.error(f"Error in wait_until_done(): {e}")
            return False

    def set_rate(self, rate):
        """
        Set speech rate (words per minute).

        Args:
            rate (int): Words per minute (typical range: 100-200)
        """
        try:
            self.engine.setProperty('rate', rate)
            logger.info(f"TTS rate set to {rate} wpm")
        except Exception as e:
            logger.error(f"Failed to set TTS rate: {e}")

    def set_volume(self, volume):
        """
        Set speech volume.

        Args:
            volume (float): Volume level (0.0 to 1.0)
        """
        try:
            volume = max(0.0, min(1.0, volume))  # Clamp to valid range
            self.engine.setProperty('volume', volume)
            logger.info(f"TTS volume set to {volume}")
        except Exception as e:
            logger.error(f"Failed to set TTS volume: {e}")

    def get_available_voices(self):
        """
        Get list of available TTS voices.

        Returns:
            list: List of dictionaries with voice information
        """
        voices = []

        try:
            for voice in self.engine.getProperty('voices'):
                voices.append({
                    'id': voice.id,
                    'name': voice.name,
                    'languages': voice.languages,
                    'gender': voice.gender if hasattr(voice, 'gender') else 'unknown'
                })

        except Exception as e:
            logger.error(f"Failed to get voice list: {e}")

        return voices

    def test_speech(self, message=None):
        """
        Test TTS with a sample ATC message.

        Args:
            message (str): Custom test message (uses default if None)
        """
        if message is None:
            message = "November one two three four five, contact tower on one one eight point one"

        logger.info("Testing TTS...")
        self.speak(message, blocking=True)
        logger.info("TTS test complete")

    def __del__(self):
        """Cleanup when object is destroyed."""
        try:
            if hasattr(self, '_stop_event'):
                self.stop()
        except:
            pass
