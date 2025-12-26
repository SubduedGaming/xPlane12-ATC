# LLM Integration Quick Start Guide

## 5-Minute Setup

### 1. Install Dependencies

```bash
pip install openai anthropic ollama
```

### 2. Configure Provider

Choose one:

**Option A: Ollama (Local - Free)**
```bash
# Install Ollama from https://ollama.ai
ollama pull llama3.1:8b-instruct-q4_K_M
ollama serve

# Set in .env
LLM_PROVIDER=ollama
```

**Option B: OpenAI (Cloud - Paid)**
```bash
# Set in .env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
```

**Option C: Anthropic (Cloud - Paid)**
```bash
# Set in .env
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### 3. Basic Usage

```python
from src.config import Config
from src.ai import LLMClient, LLMMessage

# Initialize
config = Config()
client = LLMClient(config)

# Generate
messages = [
    LLMMessage(role="system", content="You are an ATC controller"),
    LLMMessage(role="user", content="Request taxi clearance")
]

response = client.generate(messages)
print(response.content)
```

## Common Patterns

### Ground Control

```python
from src.ai import create_atc_prompt, ATCPosition, LLMMessage

system, user = create_atc_prompt(
    position=ATCPosition.GROUND,
    pilot_message="Ready to taxi",
    callsign="N12345",
    airport_icao="KJFK",
    airport_name="JFK International",
    active_runways=["04L"],
    wind_direction=40,
    wind_speed=12
)

messages = [
    LLMMessage("system", system),
    LLMMessage("user", user)
]

response = client.generate(messages, temperature=0.7)
```

### Tower Control

```python
system, user = create_atc_prompt(
    position=ATCPosition.TOWER,
    pilot_message="Ready for departure",
    callsign="AAL123",
    airport_icao="KJFK",
    airport_name="JFK International",
    aircraft_type="B738",
    position="Runway 04L",
    departure_runway="04L",
    wind_direction=40,
    wind_speed=12
)

response = client.generate([
    LLMMessage("system", system),
    LLMMessage("user", user)
])
```

### Clearance Delivery

```python
system, user = create_atc_prompt(
    position=ATCPosition.CLEARANCE_DELIVERY,
    pilot_message="Request IFR clearance to KLAX",
    callsign="N12345",
    airport_icao="KJFK",
    airport_name="JFK International",
    destination="KLAX",
    flight_rules="IFR",
    aircraft_type="C172"
)

response = client.generate([
    LLMMessage("system", system),
    LLMMessage("user", user)
], temperature=0.5)  # Lower temp for clearances
```

## Error Handling

```python
from src.ai import LLMError

try:
    response = client.generate(messages)
except LLMError as e:
    # Fallback to canned response
    response_text = "Stand by"
    print(f"Error: {e}")
```

## Testing

```bash
# Run tests
python examples/test_llm_integration.py

# Run conversation example
python examples/atc_conversation_example.py
```

## Configuration Tips

### For Best Quality
```yaml
ai:
  provider: openai
  models:
    openai: "gpt-4"
  temperature: 0.7
```

### For Speed
```yaml
ai:
  provider: openai
  models:
    openai: "gpt-3.5-turbo"
  timeout: 10.0
```

### For Privacy/Offline
```yaml
ai:
  provider: ollama
  models:
    ollama: "llama3.1:8b-instruct-q4_K_M"
```

## Temperature Guide

| Temp | Use Case | Example |
|------|----------|---------|
| 0.3 | Critical clearances | IFR clearances, hold short instructions |
| 0.5 | Standard operations | Taxi clearances, takeoff clearances |
| 0.7 | General communications | Pattern work, traffic advisories |
| 0.9 | Casual/training | Non-critical conversations |

## Common Issues

**"Provider not found"**
- Check .env file has LLM_PROVIDER set
- Verify provider library is installed

**"API key missing"**
- Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env
- Make sure .env is in project root

**"Connection refused" (Ollama)**
- Run: `ollama serve`
- Check OLLAMA_HOST in .env (default: http://localhost:11434)

**Poor quality responses**
- Lower temperature for more consistency
- Add more context to prompts
- Use better model (GPT-4, Claude)

## Next Steps

- Read full documentation: [docs/LLM_INTEGRATION.md](LLM_INTEGRATION.md)
- Review examples: [examples/](../examples/)
- Integrate with your ATC system

## Support

For issues or questions:
1. Check documentation
2. Review examples
3. Check logs for errors
