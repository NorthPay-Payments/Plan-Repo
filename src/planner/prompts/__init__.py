"""Versioned prompt templates. Bump PROMPT_VERSION whenever a template changes."""
from importlib import resources

# 0.4.0: understand.md reverted to 0.2.0 wording (0.3.0 over-blocked clear tickets on qwen2.5:7b);
#        vague tickets are handled by planner.vagueness instead.
# 0.5.0: plan.md adds numbered requirements, the covers rule and concrete-criterion rule.
# 0.5.1: same text, tighter schema. 0.6.0: plan.md gets retrieved team conventions.
PROMPT_VERSION = "planner-prompts/0.7.1"


def load(name: str) -> str:
    return resources.files("planner.prompts").joinpath(f"{name}.md").read_text()


def render(name: str, **values: str) -> str:
    text = load(name)
    for key, val in values.items():
        text = text.replace("{{" + key + "}}", val)
    return text
