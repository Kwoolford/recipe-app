# CLAUDE.md

## Project: Pantry Pairing Recipe App

Build a small Python app that suggests recipes from user constraints and uses a local LLM to synthesize fun, useful recipe ideas.

Keep this project intentionally small for the first version. Prioritize a working prototype over perfect architecture.

## Tooling

Use `uv` for package management.

Expected setup:

```bash
uv init
uv add streamlit requests pydantic
uv run streamlit run app.py
```

Use Python 3.12+ if available.

Use Ollama as the local LLM runtime.

Expected local model examples:

```bash
ollama pull gemma4
# or
ollama pull llama4
```

The app should call Ollama through its local HTTP API at:

```text
http://localhost:11434/api/chat
```

Default model name should be configurable in the UI or in a constant near the top of `app.py`.

## App Goal

Create a simple recipe suggestion app where the user enters:

- Ingredients they already have
- Desired total time from start to finish
- Meal type, such as breakfast, lunch, dinner, snack, dessert
- Cooking effort level
- Dietary preferences or restrictions
- Flavor mood, such as cozy, spicy, fresh, high-protein, comfort food, date night, fun/weird
- Optional cuisine direction
- Optional equipment available

The app should generate:

- 3 recipe ideas
- Estimated total time
- Ingredients used from the pantry list
- Extra ingredients needed
- Step-by-step instructions
- Fun pairing suggestions
- A short explanation of why the recipe fits the constraints

## First Milestone

Create a single-file Streamlit app in `app.py`.

The first working version should include:

- A clean page title and short description
- A form for user inputs
- A button to generate recipes
- A local Ollama API call
- Clear rendered recipe cards
- Basic error handling if Ollama is not running
- A fallback mock recipe response if the model call fails

Do not build authentication, deployment, accounts, image generation, grocery APIs, nutrition APIs, or complex databases in the first version.

## Recommended Architecture

Start with one file:

```text
app.py
```

Inside `app.py`, keep code organized with simple functions:

- `build_recipe_prompt(inputs)`
- `call_ollama(prompt, model)`
- `parse_or_display_response(response_text)`
- `render_recipe_card(recipe_text)`
- `main()`

Use Pydantic only if helpful for validating the form data. Do not overcomplicate parsing in v1.

## Prompting Requirements

The model prompt should ask for structured Markdown output.

Require the model to follow this format:

```markdown
## Recipe 1: Name

**Why it fits:** ...
**Estimated time:** ...
**Pantry ingredients used:** ...
**Extra ingredients needed:** ...
**Steps:**
1. ...
2. ...
3. ...

**Fun pairings:**
- Drink: ...
- Side: ...
- Vibe: ...
```

Ask for 3 recipes unless the user requests otherwise.

Tell the model:

- Prefer ingredients the user already has.
- Respect time constraints.
- Be honest if the recipe may exceed the requested time.
- Include substitutions when helpful.
- Avoid unsafe food handling advice.
- Mention allergen/diet conflicts if detected.

## UX Scope

Keep the UI cozy, lightweight, and fun.

Suggested controls:

- Text area: ingredients on hand
- Slider: max total cooking time
- Selectbox: meal type
- Selectbox: effort level
- Text input: dietary restrictions
- Text input: flavor mood
- Text input: cuisine direction
- Text input: equipment available
- Selectbox/text input: local model name
- Button: Generate recipes

Optional only if easy:

- Save favorite recipe to a local JSON file
- Show recent generated recipes
- Random “surprise me” flavor mood

## Local LLM Guidance

Use Ollama first because it avoids manual CUDA/PyTorch setup.

The app should not assume the model is perfect. Treat the model as a creative synthesizer, not a nutrition authority.

If Ollama is unavailable, show a helpful message:

```text
Ollama does not appear to be running. Start it, pull a model, then try again.
Example:
ollama pull gemma4
ollama run gemma4
```

## Development Workflow

Work in small testable steps:

1. Create the Streamlit form.
2. Add mock recipe output.
3. Add Ollama API call.
4. Add error handling.
5. Improve the prompt.
6. Add recipe card formatting.
7. Add optional favorites.

After each milestone, run:

```bash
uv run streamlit run app.py
```

Tell the user exactly what to test in the browser.

## Definition of Done

The prototype is done when:

- `uv run streamlit run app.py` launches successfully.
- User can enter ingredients, time, meal type, restrictions, and mood.
- The app calls a local Ollama model.
- The app returns 3 useful recipe ideas with steps and pairings.
- The app handles Ollama connection errors gracefully.
