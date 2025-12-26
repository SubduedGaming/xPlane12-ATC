# LLM Integration System Documentation

## Overview

The LLM integration system provides a unified interface for multiple AI providers to generate realistic ATC communications. The system is designed with aviation-specific prompt engineering and supports Ollama (local), OpenAI, and Anthropic providers.

## Architecture

### Core Components

1. **LLMClient** (`src/ai/llm_client.py`)
   - Unified interface for all LLM providers
   - Auto-detection of provider from configuration
   - Thread-safe implementation
   - Automatic retries with exponential backoff
   - Comprehensive error handling

2. **Prompt System** (`src/ai/prompts.py`)
   - Aviation-specific prompt templates
   - Context builders for ATC positions
   - Response formatting and validation
   - ICAO phraseology compliance

### Supported Providers

| Provider | Models | Use Case | API Key Required |
|----------|--------|----------|------------------|
| Ollama | llama3.1, mistral, etc. | Local development, privacy | No |
| OpenAI | GPT-4, GPT-3.5-turbo | Production, best quality | Yes |
| Anthropic | Claude 3.5 Sonnet | Production, aviation expertise | Yes |

## Installation

### Dependencies

```bash
pip install openai>=1.6.0 anthropic>=0.8.0 ollama>=0.1.0
```

### Configuration

1. **Environment Variables** (`.env`):
```bash
# Provider selection
LLM_PROVIDER=ollama  # or 'openai' or 'anthropic'

# API Keys (if using cloud providers)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Ollama configuration (if using local)
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b-instruct-q4_K_M
```

2. **Config File** (`data/config.yaml`):
```yaml
ai:
  provider: ollama
  models:
    ollama: "llama3.1:8b-instruct-q4_K_M"
    openai: "gpt-3.5-turbo"
    anthropic: "claude-3-5-sonnet-20241022"
  timeout: 30.0
  max_retries: 3
  retry_delay: 1.0
```

## Usage

### Basic Usage

```python
from src.config import Config
from src.ai import LLMClient, LLMMessage

# Initialize
config = Config()
client = LLMClient(config)

# Generate response
messages = [
    LLMMessage(role="system", content="You are an ATC controller"),
    LLMMessage(role="user", content="Request taxi clearance")
]

response = client.generate(messages, temperature=0.7)
print(response.content)
```

### Simple API

```python
# Quick single-prompt generation
response_text = client.generate_simple(
    prompt="Request takeoff clearance",
    system_prompt="You are tower control at KJFK"
)
```

### ATC-Specific Usage

```python
from src.ai import (
    ATCPosition,
    AirportContext,
    AircraftContext,
    WeatherContext,
    ATCContext,
    ATCPromptBuilder
)

# Create context
airport = AirportContext(
    icao="KJFK",
    name="John F Kennedy International Airport",
    active_runways=["04L", "04R"],
    departure_runway="04L"
)

aircraft = AircraftContext(
    callsign="AAL123",
    aircraft_type="B738",
    position="Gate 5",
    on_ground=True,
    flight_rules="IFR",
    destination="KLAX"
)

weather = WeatherContext(
    wind_direction=40,
    wind_speed=12,
    visibility=10.0,
    altimeter=29.92
)

context = ATCContext(
    position=ATCPosition.GROUND,
    airport=airport,
    aircraft=aircraft,
    weather=weather
)

# Build prompts
builder = ATCPromptBuilder()
system_prompt = builder.build_system_prompt(context)
user_prompt = builder.build_user_prompt(
    "JFK Ground, AAL123, ready to taxi",
    context
)

# Generate
messages = [
    LLMMessage(role="system", content=system_prompt),
    LLMMessage(role="user", content=user_prompt)
]

response = client.generate(messages)
```

### Convenience Function

```python
from src.ai import create_atc_prompt, LLMMessage

# Quick prompt creation
system_prompt, user_prompt = create_atc_prompt(
    position=ATCPosition.CLEARANCE_DELIVERY,
    pilot_message="Request IFR clearance to KLAX",
    callsign="N12345",
    airport_icao="KJFK",
    airport_name="John F Kennedy International",
    aircraft_type="C172",
    destination="KLAX",
    wind_direction=40,
    wind_speed=12
)

messages = [
    LLMMessage(role="system", content=system_prompt),
    LLMMessage(role="user", content=user_prompt)
]

response = client.generate(messages)
```

## ATC Positions

The system supports multiple ATC positions with specialized prompts:

### Clearance Delivery (CD)
- Issues IFR clearances
- Provides routing, altitude, frequency, squawk
- Example: "Cleared to KLAX airport via CANDR3 departure..."

### Ground Control (GC)
- Issues taxi clearances
- Manages ground traffic
- Example: "Taxi to runway 04L via Alpha, Bravo, hold short of runway 04L"

### Tower (TWR)
- Issues takeoff/landing clearances
- Manages runway operations
- Example: "Runway 27, wind 250 at 12, cleared for takeoff"

### Approach/Departure (APP/DEP)
- Provides radar vectors
- Issues approach clearances
- Example: "Turn left heading 180, descend and maintain 3000"

### Center (CTR)
- En-route radar services
- Altitude changes and routing
- Example: "Climb and maintain flight level 350"

## Error Handling

### Exception Hierarchy

```
LLMError (base)
├── LLMProviderError (provider-specific errors)
├── LLMTimeoutError (timeout errors)
└── LLMRateLimitError (rate limit errors)
```

### Retry Logic

The client automatically retries on:
- Rate limit errors (exponential backoff)
- Timeout errors (fixed delay)
- Transient network errors

Configuration:
```yaml
ai:
  max_retries: 3
  retry_delay: 1.0  # seconds
  timeout: 30.0     # seconds
```

### Example Error Handling

```python
from src.ai import LLMClient, LLMError, LLMTimeoutError, LLMRateLimitError

try:
    response = client.generate(messages)
except LLMRateLimitError as e:
    print(f"Rate limit hit: {e}")
    # Wait and retry or use different provider
except LLMTimeoutError as e:
    print(f"Timeout: {e}")
    # Try with shorter prompt or longer timeout
except LLMError as e:
    print(f"LLM error: {e}")
    # Fallback to canned response
```

## Response Formatting

### LLMResponse Object

```python
@dataclass
class LLMResponse:
    content: str                    # Generated text
    provider: str                   # Provider name
    model: str                      # Model name
    prompt_tokens: Optional[int]    # Input tokens
    completion_tokens: Optional[int] # Output tokens
    total_tokens: Optional[int]     # Total tokens
    finish_reason: Optional[str]    # Why generation stopped
    latency_ms: Optional[float]     # Response time
```

### Response Formatter

```python
from src.ai import ATCResponseFormatter

formatter = ATCResponseFormatter()

# Format with callsign
formatted = formatter.format_response(
    response.content,
    callsign="AAL123",
    position=ATCPosition.GROUND
)

# Validate response
is_valid = formatter.validate_response(response.content)

# Extract clearance items
items = formatter.extract_clearance_items(response.content)
# Returns: {'destination': 'KLAX', 'altitude': '5000', ...}
```

## Thread Safety

The LLMClient is thread-safe and can be used from multiple threads:

```python
import threading

client = LLMClient(config)

def worker(messages):
    response = client.generate(messages)
    print(response.content)

threads = [
    threading.Thread(target=worker, args=(messages,))
    for _ in range(10)
]

for t in threads:
    t.start()
for t in threads:
    t.join()
```

## Performance Optimization

### Temperature Settings

- **0.0-0.3**: Very deterministic, best for clearances and precise instructions
- **0.4-0.7**: Balanced, good for most ATC communications
- **0.8-1.0**: Creative, use for variety in non-critical responses

### Token Limits

```python
# Clearance delivery (detailed)
response = client.generate(messages, max_tokens=300)

# Ground control (concise)
response = client.generate(messages, max_tokens=150)

# Tower (brief)
response = client.generate(messages, max_tokens=100)
```

### Provider Selection

**Ollama (Local)**
- Pros: Free, private, no API limits
- Cons: Slower, requires GPU for good performance
- Best for: Development, testing

**OpenAI**
- Pros: Fast, high quality, reliable
- Cons: Costs money, requires API key
- Best for: Production, best results

**Anthropic**
- Pros: Excellent for complex reasoning, aviation knowledge
- Cons: Costs money, requires API key
- Best for: Production, complex scenarios

## Testing

Run the test suite:

```bash
python examples/test_llm_integration.py
```

This tests:
- Basic client functionality
- All ATC positions
- Error handling
- Response formatting
- Thread safety

## Logging

Configure logging in your application:

```python
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Or configure specific logger
logger = logging.getLogger('src.ai')
logger.setLevel(logging.DEBUG)
```

Logs include:
- Provider initialization
- Request/response timing
- Error details and retries
- Token usage

## Best Practices

### 1. Use Context Objects

Always provide complete context for realistic responses:

```python
# Good
context = ATCContext(
    position=ATCPosition.GROUND,
    airport=airport,
    aircraft=aircraft,
    weather=weather,
    atis_code="Information Alpha"
)

# Bad - minimal context
context = ATCContext(
    position=ATCPosition.GROUND,
    airport=AirportContext(icao="KJFK", name="JFK"),
    aircraft=AircraftContext(callsign="AAL123")
)
```

### 2. Handle Errors Gracefully

```python
try:
    response = client.generate(messages)
except LLMError:
    # Fallback to canned response
    response_text = "Stand by"
```

### 3. Validate Responses

```python
formatter = ATCResponseFormatter()

if formatter.validate_response(response.content):
    # Use response
    speak(response.content)
else:
    # Use fallback
    speak("Say again")
```

### 4. Cache Client Instance

```python
# Good - reuse client
client = LLMClient(config)
for message in messages:
    response = client.generate(message)

# Bad - create new client each time
for message in messages:
    client = LLMClient(config)  # Wasteful!
    response = client.generate(message)
```

### 5. Use Appropriate Temperature

```python
# Critical clearances - deterministic
clearance = client.generate(messages, temperature=0.3)

# Casual communications - more natural
response = client.generate(messages, temperature=0.7)
```

## Advanced Usage

### Provider-Specific Parameters

```python
# OpenAI - use function calling
response = client.generate(
    messages,
    functions=[...],
    function_call="auto"
)

# Anthropic - longer outputs
response = client.generate(
    messages,
    max_tokens=4096
)
```

### Custom Providers

To add a new provider:

1. Create class inheriting from `BaseLLMProvider`
2. Implement `get_default_model()` and `_generate_internal()`
3. Add to `LLMClient._initialize_provider()`

```python
class CustomProvider(BaseLLMProvider):
    def get_default_model(self) -> str:
        return "custom-model"

    def _generate_internal(self, messages, temperature, max_tokens, **kwargs):
        # Your implementation
        pass
```

## Troubleshooting

### "Provider not available"
- Check that the required library is installed
- For Ollama: ensure Ollama is running (`ollama serve`)
- For API providers: verify API key is set

### "Rate limit exceeded"
- Increase `retry_delay` in config
- Use local Ollama instead
- Upgrade API tier

### "Timeout error"
- Increase `timeout` in config
- Use smaller `max_tokens`
- Check network connection

### Poor quality responses
- Provide more context in prompts
- Use higher quality model (GPT-4, Claude)
- Adjust temperature (lower for more consistency)
- Review and improve prompt templates

## API Reference

See inline documentation in source files:
- `src/ai/llm_client.py` - LLM client and providers
- `src/ai/prompts.py` - Prompt system and formatters

## License

Part of the XPlane ATC AI system.
