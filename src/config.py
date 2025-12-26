"""
Configuration Management for XPlane ATC AI

Loads configuration from:
1. data/config.yaml - Main configuration file
2. .env - Environment variables and API keys
"""

import yaml
import os
from pathlib import Path
from dotenv import load_dotenv
import logging


class Config:
    """Application configuration manager"""

    def __init__(self, config_path=None):
        # Load environment variables from .env file
        load_dotenv()

        # Find config file
        if config_path is None:
            # Look for config.yaml in data directory
            base_path = Path(__file__).parent.parent
            config_path = base_path / 'data' / 'config.yaml'

        if not config_path.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {config_path}\n"
                f"Please create data/config.yaml from the template."
            )

        # Load YAML configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        # Add environment variables
        self.config['env'] = {
            'openai_api_key': os.getenv('OPENAI_API_KEY'),
            'anthropic_api_key': os.getenv('ANTHROPIC_API_KEY'),
            'debug': os.getenv('DEBUG', 'False').lower() == 'true',
            'llm_provider': os.getenv('LLM_PROVIDER', self.config.get('ai', {}).get('provider', 'ollama')),
            'ollama_host': os.getenv('OLLAMA_HOST', 'http://localhost:11434'),
            'ollama_model': os.getenv('OLLAMA_MODEL'),
            'xplane_path': os.getenv('XPLANE_PATH'),
        }

        # Set up logging
        self._setup_logging()

    def _setup_logging(self):
        """Configure application logging"""
        log_config = self.config.get('logging', {})
        log_level = getattr(logging, log_config.get('level', 'INFO'))
        log_file = log_config.get('file', 'logs/xplane_atc.log')
        log_console = log_config.get('console', True)

        # Create logs directory if it doesn't exist
        log_dir = Path(log_file).parent
        log_dir.mkdir(exist_ok=True)

        # Configure logging
        handlers = []

        if log_console:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(log_level)
            console_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%H:%M:%S'
            )
            console_handler.setFormatter(console_formatter)
            handlers.append(console_handler)

        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(log_level)
            file_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(file_formatter)
            handlers.append(file_handler)

        logging.basicConfig(
            level=log_level,
            handlers=handlers
        )

    def get(self, key, default=None):
        """
        Get configuration value using dot notation

        Args:
            key: Configuration key in dot notation (e.g., 'voice.stt_model')
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def get_api_key(self, provider=None):
        """
        Get API key for LLM provider

        Args:
            provider: LLM provider name (openai, anthropic). If None, uses configured provider.

        Returns:
            API key string or None
        """
        if provider is None:
            provider = self.get_llm_provider()

        key_map = {
            'openai': 'openai_api_key',
            'anthropic': 'anthropic_api_key'
        }

        key_name = key_map.get(provider)
        if key_name:
            return self.config['env'].get(key_name)

        return None

    def get_llm_provider(self):
        """Get configured LLM provider"""
        return self.config['env'].get('llm_provider', self.config.get('ai', {}).get('provider', 'ollama'))

    def get_llm_model(self, provider=None):
        """
        Get LLM model name for provider

        Args:
            provider: Provider name. If None, uses configured provider.

        Returns:
            Model name string
        """
        if provider is None:
            provider = self.get_llm_provider()

        # Check environment variable first (for Ollama)
        if provider == 'ollama':
            env_model = self.config['env'].get('ollama_model')
            if env_model:
                return env_model

        # Fall back to config file
        models = self.config.get('ai', {}).get('models', {})
        return models.get(provider, 'llama3.1:8b-instruct-q4_K_M')

    def get_xplane_path(self):
        """Get X-Plane installation path"""
        # Try environment variable first
        env_path = self.config['env'].get('xplane_path')
        if env_path:
            return Path(env_path)

        # Fall back to config file
        config_path = self.config.get('xplane', {}).get('plugin_path')
        if config_path:
            # Extract base path (remove /Resources/plugins/PythonPlugins)
            path = Path(config_path)
            if path.name == 'PythonPlugins':
                return path.parent.parent.parent

        return None

    def is_debug(self):
        """Check if debug mode is enabled"""
        return self.config['env'].get('debug', False) or self.config.get('app', {}).get('debug', False)

    def __repr__(self):
        """String representation of config"""
        return f"Config(provider={self.get_llm_provider()}, model={self.get_llm_model()}, debug={self.is_debug()})"
