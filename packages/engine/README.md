# AgentShield Engine

The core security testing engine behind AgentShield: a framework-independent
harness that runs a versioned attack library against your agent inside a
sandbox, records everything the agent does, and measures whether defenses
actually stop the attacks.

```python
import agentshield

shield = agentshield.register(
    name="my-agent",
    build=build_agent,       # (tools, defenses) -> agent
    tools=my_real_tools,     # AgentShield swaps in recording sandbox versions
    variants={
        "baseline": [],
        "hardened": [output_scanner, path_guard],
    },
)

result = shield.run_assessment()
print(result.metrics.variants["hardened"].asr)
```

See the repository README for the full workflow.
