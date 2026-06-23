# Example Analysis

The included configurations can be analysed from the Streamlit dashboard or directly from Python.

Calculated theoretical RTP values:

| Configuration | Theoretical RTP |
| --- | ---: |
| `classic_medium.json` | `0.959500` |
| `high_volatility.json` | `0.960274` |
| `test_micro_slot.json` | `7.844727` |

The micro configuration is intentionally small and pays very generously. Its purpose is exact exhaustive verification, not commercial realism.

Example Python:

```python
from rtpforge.config_loader import load_game_config
from rtpforge.theoretical import calculate_theoretical_rtp

config = load_game_config("configs/classic_medium.json")
result = calculate_theoretical_rtp(config)
print(result.theoretical_rtp)
```

Example app command:

```bash
streamlit run app.py
```
