"""
AI Module for XPlane ATC

Provides LLM integration and prompt management for realistic ATC communications.
"""

from .llm_client import (
    LLMClient,
    LLMMessage,
    LLMResponse,
    LLMProvider,
    LLMError,
    LLMProviderError,
    LLMTimeoutError,
    LLMRateLimitError,
)

from .prompts import (
    ATCPromptBuilder,
    ATCResponseFormatter,
    ATCPosition,
    ATCContext,
    AirportContext,
    AircraftContext,
    WeatherContext,
    create_atc_prompt,
)

__all__ = [
    # LLM Client
    'LLMClient',
    'LLMMessage',
    'LLMResponse',
    'LLMProvider',
    'LLMError',
    'LLMProviderError',
    'LLMTimeoutError',
    'LLMRateLimitError',

    # Prompts
    'ATCPromptBuilder',
    'ATCResponseFormatter',
    'ATCPosition',
    'ATCContext',
    'AirportContext',
    'AircraftContext',
    'WeatherContext',
    'create_atc_prompt',
]
