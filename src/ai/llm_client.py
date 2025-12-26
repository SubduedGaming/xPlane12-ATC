"""
LLM Client for XPlane ATC AI

Provides a unified interface for multiple LLM providers:
- Ollama (local models)
- OpenAI (GPT-4, GPT-3.5)
- Anthropic (Claude)

Features:
- Auto-detection of provider from configuration
- Automatic retries with exponential backoff
- Comprehensive error handling and logging
- Thread-safe implementation
- Timeout management
- Streaming support
"""

import logging
import time
import threading
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Generator
from dataclasses import dataclass
from enum import Enum

# Provider-specific imports
try:
    import openai
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("OpenAI library not available. Install with: pip install openai")

try:
    import anthropic
    from anthropic import Anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    logging.warning("Anthropic library not available. Install with: pip install anthropic")

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    logging.warning("Ollama library not available. Install with: pip install ollama")


logger = logging.getLogger(__name__)


class LLMProvider(Enum):
    """Supported LLM providers"""
    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


@dataclass
class LLMMessage:
    """Represents a message in the conversation"""
    role: str  # system, user, assistant
    content: str


@dataclass
class LLMResponse:
    """Standardized LLM response"""
    content: str
    provider: str
    model: str
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    finish_reason: Optional[str] = None
    latency_ms: Optional[float] = None


class LLMError(Exception):
    """Base exception for LLM-related errors"""
    pass


class LLMProviderError(LLMError):
    """Provider-specific error"""
    pass


class LLMTimeoutError(LLMError):
    """Request timeout error"""
    pass


class LLMRateLimitError(LLMError):
    """Rate limit exceeded error"""
    pass


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers"""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the provider

        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.model = config.get('model', self.get_default_model())
        self.timeout = config.get('timeout', 30.0)
        self.max_retries = config.get('max_retries', 3)
        self.retry_delay = config.get('retry_delay', 1.0)
        self._lock = threading.Lock()

        logger.info(f"Initialized {self.__class__.__name__} with model: {self.model}")

    @abstractmethod
    def get_default_model(self) -> str:
        """Get the default model name for this provider"""
        pass

    @abstractmethod
    def _generate_internal(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Internal method to generate completion (provider-specific)

        Args:
            messages: List of conversation messages
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters

        Returns:
            LLMResponse object
        """
        pass

    def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Generate completion with retry logic

        Args:
            messages: List of conversation messages
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters

        Returns:
            LLMResponse object

        Raises:
            LLMError: If generation fails after retries
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                start_time = time.time()
                response = self._generate_internal(messages, temperature, max_tokens, **kwargs)
                response.latency_ms = (time.time() - start_time) * 1000

                logger.debug(
                    f"Generated response in {response.latency_ms:.2f}ms "
                    f"(tokens: {response.total_tokens})"
                )

                return response

            except LLMRateLimitError as e:
                last_error = e
                # Exponential backoff for rate limits
                delay = self.retry_delay * (2 ** attempt)
                logger.warning(
                    f"Rate limit hit, retrying in {delay:.1f}s "
                    f"(attempt {attempt + 1}/{self.max_retries})"
                )
                time.sleep(delay)

            except LLMTimeoutError as e:
                last_error = e
                logger.warning(
                    f"Request timeout, retrying "
                    f"(attempt {attempt + 1}/{self.max_retries})"
                )
                time.sleep(self.retry_delay)

            except Exception as e:
                last_error = e
                logger.error(f"Generation error: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    raise LLMError(f"Generation failed after {self.max_retries} attempts: {e}")

        raise LLMError(f"Generation failed after {self.max_retries} attempts: {last_error}")

    def validate_messages(self, messages: List[LLMMessage]) -> None:
        """
        Validate message format

        Args:
            messages: List of messages to validate

        Raises:
            ValueError: If messages are invalid
        """
        if not messages:
            raise ValueError("Messages list cannot be empty")

        valid_roles = {'system', 'user', 'assistant'}
        for msg in messages:
            if msg.role not in valid_roles:
                raise ValueError(f"Invalid role: {msg.role}. Must be one of {valid_roles}")
            if not msg.content or not msg.content.strip():
                raise ValueError("Message content cannot be empty")


class OllamaProvider(BaseLLMProvider):
    """Ollama provider for local LLM models"""

    def __init__(self, config: Dict[str, Any]):
        if not OLLAMA_AVAILABLE:
            raise ImportError("Ollama library not installed. Install with: pip install ollama")

        super().__init__(config)
        self.host = config.get('host', 'http://localhost:11434')

        # Test connection
        try:
            ollama.list()
            logger.info(f"Connected to Ollama at {self.host}")
        except Exception as e:
            logger.warning(f"Could not connect to Ollama: {e}")

    def get_default_model(self) -> str:
        return "llama3.1:8b-instruct-q4_K_M"

    def _generate_internal(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """Generate completion using Ollama"""
        self.validate_messages(messages)

        # Convert messages to Ollama format
        ollama_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

        try:
            # Build options
            options = {
                "temperature": temperature,
            }
            if max_tokens:
                options["num_predict"] = max_tokens

            # Make request
            response = ollama.chat(
                model=self.model,
                messages=ollama_messages,
                options=options,
                **kwargs
            )

            # Extract response data
            content = response.get('message', {}).get('content', '')

            # Parse token usage if available
            prompt_tokens = response.get('prompt_eval_count')
            completion_tokens = response.get('eval_count')
            total_tokens = None
            if prompt_tokens and completion_tokens:
                total_tokens = prompt_tokens + completion_tokens

            return LLMResponse(
                content=content,
                provider="ollama",
                model=self.model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                finish_reason=response.get('done_reason')
            )

        except Exception as e:
            logger.error(f"Ollama generation error: {e}")
            raise LLMProviderError(f"Ollama error: {e}")


class OpenAIProvider(BaseLLMProvider):
    """OpenAI provider (GPT-4, GPT-3.5, etc.)"""

    def __init__(self, config: Dict[str, Any]):
        if not OPENAI_AVAILABLE:
            raise ImportError("OpenAI library not installed. Install with: pip install openai")

        super().__init__(config)

        api_key = config.get('api_key')
        if not api_key:
            raise ValueError("OpenAI API key required")

        self.client = OpenAI(
            api_key=api_key,
            timeout=self.timeout
        )

        logger.info("Initialized OpenAI client")

    def get_default_model(self) -> str:
        return "gpt-3.5-turbo"

    def _generate_internal(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """Generate completion using OpenAI"""
        self.validate_messages(messages)

        # Convert messages to OpenAI format
        openai_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

        try:
            # Build request parameters
            request_params = {
                "model": self.model,
                "messages": openai_messages,
                "temperature": temperature,
            }

            if max_tokens:
                request_params["max_tokens"] = max_tokens

            # Add any additional kwargs
            request_params.update(kwargs)

            # Make request
            response = self.client.chat.completions.create(**request_params)

            # Extract response data
            choice = response.choices[0]
            content = choice.message.content

            # Token usage
            usage = response.usage

            return LLMResponse(
                content=content,
                provider="openai",
                model=self.model,
                prompt_tokens=usage.prompt_tokens if usage else None,
                completion_tokens=usage.completion_tokens if usage else None,
                total_tokens=usage.total_tokens if usage else None,
                finish_reason=choice.finish_reason
            )

        except openai.RateLimitError as e:
            raise LLMRateLimitError(f"OpenAI rate limit: {e}")
        except openai.Timeout as e:
            raise LLMTimeoutError(f"OpenAI timeout: {e}")
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            raise LLMProviderError(f"OpenAI error: {e}")


class AnthropicProvider(BaseLLMProvider):
    """Anthropic provider (Claude models)"""

    def __init__(self, config: Dict[str, Any]):
        if not ANTHROPIC_AVAILABLE:
            raise ImportError("Anthropic library not installed. Install with: pip install anthropic")

        super().__init__(config)

        api_key = config.get('api_key')
        if not api_key:
            raise ValueError("Anthropic API key required")

        self.client = Anthropic(
            api_key=api_key,
            timeout=self.timeout
        )

        logger.info("Initialized Anthropic client")

    def get_default_model(self) -> str:
        return "claude-3-5-sonnet-20241022"

    def _generate_internal(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """Generate completion using Anthropic Claude"""
        self.validate_messages(messages)

        # Anthropic requires system message separate
        system_message = None
        anthropic_messages = []

        for msg in messages:
            if msg.role == 'system':
                system_message = msg.content
            else:
                anthropic_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })

        if not anthropic_messages:
            raise ValueError("At least one non-system message required")

        try:
            # Build request parameters
            request_params = {
                "model": self.model,
                "messages": anthropic_messages,
                "temperature": temperature,
                "max_tokens": max_tokens or 1024,  # Required by Anthropic
            }

            if system_message:
                request_params["system"] = system_message

            # Add any additional kwargs
            request_params.update(kwargs)

            # Make request
            response = self.client.messages.create(**request_params)

            # Extract response data
            content = response.content[0].text if response.content else ""

            # Token usage
            usage = response.usage

            return LLMResponse(
                content=content,
                provider="anthropic",
                model=self.model,
                prompt_tokens=usage.input_tokens if usage else None,
                completion_tokens=usage.output_tokens if usage else None,
                total_tokens=(usage.input_tokens + usage.output_tokens) if usage else None,
                finish_reason=response.stop_reason
            )

        except anthropic.RateLimitError as e:
            raise LLMRateLimitError(f"Anthropic rate limit: {e}")
        except anthropic.APITimeoutError as e:
            raise LLMTimeoutError(f"Anthropic timeout: {e}")
        except Exception as e:
            logger.error(f"Anthropic generation error: {e}")
            raise LLMProviderError(f"Anthropic error: {e}")


class LLMClient:
    """
    Unified LLM client supporting multiple providers

    This class provides a simple interface for generating text using various
    LLM providers. It automatically selects the appropriate provider based on
    configuration and handles provider-specific details internally.

    Example:
        >>> from src.config import Config
        >>> config = Config()
        >>> client = LLMClient(config)
        >>> messages = [
        ...     LLMMessage(role="system", content="You are an ATC controller"),
        ...     LLMMessage(role="user", content="Request taxi clearance")
        ... ]
        >>> response = client.generate(messages)
        >>> print(response.content)
    """

    def __init__(self, config):
        """
        Initialize LLM client

        Args:
            config: Config object from src.config
        """
        self.config = config
        self._provider = None
        self._lock = threading.Lock()

        # Initialize provider
        self._initialize_provider()

    def _initialize_provider(self):
        """Initialize the appropriate provider based on configuration"""
        provider_name = self.config.get_llm_provider().lower()

        logger.info(f"Initializing LLM provider: {provider_name}")

        try:
            if provider_name == 'ollama':
                self._provider = self._create_ollama_provider()
            elif provider_name == 'openai':
                self._provider = self._create_openai_provider()
            elif provider_name == 'anthropic':
                self._provider = self._create_anthropic_provider()
            else:
                raise ValueError(
                    f"Unsupported provider: {provider_name}. "
                    f"Supported providers: ollama, openai, anthropic"
                )

            logger.info(f"Successfully initialized {provider_name} provider")

        except Exception as e:
            logger.error(f"Failed to initialize provider {provider_name}: {e}")
            raise

    def _create_ollama_provider(self) -> OllamaProvider:
        """Create Ollama provider"""
        config = {
            'model': self.config.get_llm_model('ollama'),
            'host': self.config.get('env.ollama_host', 'http://localhost:11434'),
            'timeout': self.config.get('ai.timeout', 30.0),
            'max_retries': self.config.get('ai.max_retries', 3),
            'retry_delay': self.config.get('ai.retry_delay', 1.0),
        }
        return OllamaProvider(config)

    def _create_openai_provider(self) -> OpenAIProvider:
        """Create OpenAI provider"""
        api_key = self.config.get_api_key('openai')
        if not api_key:
            raise ValueError(
                "OpenAI API key not found. Set OPENAI_API_KEY environment variable."
            )

        config = {
            'model': self.config.get_llm_model('openai'),
            'api_key': api_key,
            'timeout': self.config.get('ai.timeout', 30.0),
            'max_retries': self.config.get('ai.max_retries', 3),
            'retry_delay': self.config.get('ai.retry_delay', 1.0),
        }
        return OpenAIProvider(config)

    def _create_anthropic_provider(self) -> AnthropicProvider:
        """Create Anthropic provider"""
        api_key = self.config.get_api_key('anthropic')
        if not api_key:
            raise ValueError(
                "Anthropic API key not found. Set ANTHROPIC_API_KEY environment variable."
            )

        config = {
            'model': self.config.get_llm_model('anthropic'),
            'api_key': api_key,
            'timeout': self.config.get('ai.timeout', 30.0),
            'max_retries': self.config.get('ai.max_retries', 3),
            'retry_delay': self.config.get('ai.retry_delay', 1.0),
        }
        return AnthropicProvider(config)

    def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Generate completion using configured provider

        Args:
            messages: List of LLMMessage objects (system, user, assistant)
            temperature: Sampling temperature (0.0-1.0). Lower = more deterministic
            max_tokens: Maximum tokens to generate (None = provider default)
            **kwargs: Additional provider-specific parameters

        Returns:
            LLMResponse with generated text and metadata

        Raises:
            LLMError: If generation fails

        Example:
            >>> messages = [
            ...     LLMMessage("system", "You are an ATC controller"),
            ...     LLMMessage("user", "Request takeoff clearance")
            ... ]
            >>> response = client.generate(messages, temperature=0.5)
        """
        with self._lock:
            return self._provider.generate(messages, temperature, max_tokens, **kwargs)

    def generate_simple(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """
        Simple generation with a single prompt

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters

        Returns:
            Generated text string

        Example:
            >>> text = client.generate_simple(
            ...     "Request taxi clearance",
            ...     system_prompt="You are an ATC controller"
            ... )
        """
        messages = []

        if system_prompt:
            messages.append(LLMMessage(role="system", content=system_prompt))

        messages.append(LLMMessage(role="user", content=prompt))

        response = self.generate(messages, temperature, max_tokens, **kwargs)
        return response.content

    @property
    def provider_name(self) -> str:
        """Get the current provider name"""
        return self.config.get_llm_provider()

    @property
    def model_name(self) -> str:
        """Get the current model name"""
        return self._provider.model if self._provider else None

    def __repr__(self):
        return f"LLMClient(provider={self.provider_name}, model={self.model_name})"
