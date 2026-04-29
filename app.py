import json
import os
import random
import streamlit as st
from datetime import datetime
from ollama import chat, ResponseError

DEFAULT_MODEL = "gemma4"
PANTRIES_FILE = "pantries.json"

FLAVOR_MOODS = [
    "cozy", "spicy", "fresh", "high-protein", "comfort food",
    "date night", "fun/weird", "light & healthy", "indulgent",
]

MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack", "dessert", "drinks"]
EFFORT_LEVELS = ["minimal (15 min or less)", "easy (30 min)", "moderate (1 hr)", "involved (2+ hrs)"]
CUISINE_OPTIONS = ["Any", "Italian", "Mexican", "Asian", "Mediterranean", "American", "Indian", "French", "Middle Eastern"]


# --- Pantry persistence ---

def load_pantries() -> dict:
    try:
        with open(PANTRIES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_pantries(pantries: dict) -> None:
    with open(PANTRIES_FILE, "w", encoding="utf-8") as f:
        json.dump(pantries, f, indent=2)


# --- Ollama calls ---

def build_recipe_prompt(ingredients: str, max_time: int, meal_types: list[str], effort: str,
                         dietary: str, mood: str, cuisine: str, equipment: str, steering: str = "") -> str:
    meal_str = ", ".join(meal_types) if meal_types else "any"
    steering_line = f"\n- Creative direction: {steering}" if steering.strip() else ""
    return f"""You are a creative home cooking assistant. Suggest exactly 3 recipes based on the constraints below.

**Constraints:**
- Ingredients on hand: {ingredients or "anything common"}
- Max total time (prep + cook): {max_time} minutes
- Meal type(s): {meal_str}
- Effort level: {effort}
- Dietary restrictions: {dietary or "none"}
- Flavor mood: {mood}
- Cuisine direction: {cuisine if cuisine != "Any" else "open to anything"}
- Equipment available: {equipment or "standard kitchen"}{steering_line}

**Rules:**
- Prefer ingredients the user already has. Minimize extra shopping.
- Respect the time constraint. If a recipe may run over, say so honestly.
- Include substitutions when helpful.
- Mention any allergen or diet conflicts you detect.
- Avoid unsafe food handling advice.
- Be creative and fun — match the flavor mood.
- If meal type includes "drinks", generate drink recipes (cocktails, mocktails, smoothies, etc.) instead of food. Still include steps, ingredients, and fun pairings (pair drinks with a snack or dish instead).
- If a creative direction is provided, treat it as the strongest signal — steer all 3 recipes toward that vibe, theme, or specific dish.

**Output exactly this format for each recipe (repeat 3 times):**

## Recipe 1: [Name]

**Why it fits:** [one sentence]
**Estimated time:** [X minutes]
**Pantry ingredients used:** [comma-separated list]
**Extra ingredients needed:** [comma-separated list, or "none"]
**Steps:**
1. [step]
2. [step]
3. [step]
(continue as needed)

**Fun pairings:**
- Drink: [suggestion]
- Side: [suggestion]
- Vibe: [short vibe description]

---

Repeat for Recipe 2 and Recipe 3. Do not add any text before Recipe 1 or after Recipe 3."""


def build_refine_prompt(recipe_text: str, question: str) -> str:
    return f"""You previously suggested this recipe:

{recipe_text}

The user has a follow-up question or constraint:
{question}

Respond helpfully. If they are adjusting an ingredient quantity or substitution, rewrite the affected steps.
If they are asking a question, answer it directly and concisely. Keep your response focused on this recipe."""


def call_ollama(prompt: str, model: str) -> str | None:
    try:
        response = chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.message.content
    except ConnectionError:
        return None
    except ResponseError as e:
        return f"__ERROR__: {e}"
    except Exception as e:
        return f"__ERROR__: {e}"


# --- Favorites ---

def save_recipe_to_txt(recipe_text: str, mood: str, meal_types: list[str]) -> str:
    os.makedirs("favorites", exist_ok=True)
    first_line = recipe_text.strip().splitlines()[0]
    name = first_line.replace("## Recipe", "").strip().replace(" ", "_").replace(":", "").replace("/", "-")[:40]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"favorites/{timestamp}_{name}.txt"
    meal_str = ", ".join(meal_types) if meal_types else "any"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"Mood: {mood} | Meal type: {meal_str}\n")
        f.write("=" * 60 + "\n\n")
        f.write(recipe_text.strip() + "\n")
    return filename


# --- Parsing ---

def parse_recipes(response_text: str) -> list[str]:
    parts = response_text.split("## Recipe")
    recipes = []
    for part in parts[1:]:
        recipes.append("## Recipe" + part.rstrip("-").strip())
    return recipes if recipes else [response_text]


# --- Mock ---

def get_mock_response() -> str:
    return """## Recipe 1: Speedy Pantry Pasta

**Why it fits:** Uses common staples and comes together in under 20 minutes.
**Estimated time:** 18 minutes
**Pantry ingredients used:** pasta, olive oil, garlic, canned tomatoes, salt, pepper
**Extra ingredients needed:** fresh basil (optional)
**Steps:**
1. Boil salted water and cook pasta until al dente.
2. Saute minced garlic in olive oil for 1 minute.
3. Add canned tomatoes, simmer 5 minutes, season to taste.
4. Toss pasta in sauce and serve.

**Fun pairings:**
- Drink: sparkling water with lemon
- Side: crusty bread
- Vibe: cozy weeknight classic

---

## Recipe 2: Savory Egg Scramble Bowl

**Why it fits:** High protein, quick, and endlessly customizable.
**Estimated time:** 12 minutes
**Pantry ingredients used:** eggs, butter, salt, pepper, any leftover veggies
**Extra ingredients needed:** hot sauce (optional)
**Steps:**
1. Crack 3 eggs and whisk with salt and pepper.
2. Melt butter in a pan over medium-low heat.
3. Add eggs and stir slowly until just set.
4. Top with veggies and serve over rice if available.

**Fun pairings:**
- Drink: black coffee or green tea
- Side: toast or rice
- Vibe: effortless morning energy

---

## Recipe 3: Peanut Butter Oat Bites

**Why it fits:** No cooking required, satisfying snack or light dessert.
**Estimated time:** 10 minutes + 20 min chill
**Pantry ingredients used:** oats, peanut butter, honey, chocolate chips
**Extra ingredients needed:** none
**Steps:**
1. Mix 1 cup oats, 1/2 cup peanut butter, and 3 tbsp honey in a bowl.
2. Stir in chocolate chips.
3. Roll into balls and refrigerate 20 minutes.

**Fun pairings:**
- Drink: cold milk or oat milk
- Side: sliced banana
- Vibe: after-school snack nostalgia"""


# --- UI ---

def render_recipe_card(recipe_text: str, index: int, mood: str, meal_types: list[str], model: str) -> None:
    with st.expander(f"Recipe {index}", expanded=True):
        refine_key = f"refined_{index}"
        display_text = st.session_state.get(refine_key, recipe_text)
        st.markdown(display_text.strip())

        if st.button(f"Save Recipe {index}", key=f"save_{index}"):
            path = save_recipe_to_txt(display_text, mood, meal_types)
            st.success(f"Saved to {path}")

        with st.form(key=f"refine_form_{index}"):
            st.markdown("**Refine this recipe**")
            question = st.text_area(
                "Ask a follow-up or adjust an ingredient",
                placeholder="I only have 1 egg. Can I substitute olive oil for butter? How much garlic should I use?",
                height=80,
                key=f"refine_input_{index}",
            )
            submitted = st.form_submit_button("Refine")

        if submitted and question.strip():
            with st.spinner("Refining..."):
                refined = call_ollama(build_refine_prompt(display_text, question), model)
            if refined and not refined.startswith("__ERROR__:"):
                st.session_state[refine_key] = refined
                st.rerun()
            elif refined:
                st.warning(refined)


def main():
    st.set_page_config(page_title="Pantry Pairing", page_icon="🍳", layout="wide")
    st.title("🍳 Pantry Pairing")
    st.caption("Turn what you have into something delicious — powered by a local AI chef.")

    pantries = load_pantries()

    with st.sidebar:
        st.header("Settings")
        model = st.text_input("Ollama model", value=DEFAULT_MODEL,
                              help="Must be pulled via: ollama pull gemma4")
        st.markdown("---")

        st.subheader("Pantry Groups")
        group_names = list(pantries.keys())
        selected_group = st.selectbox(
            "Load a pantry",
            options=["(none)"] + group_names,
            key="selected_group",
        )
        prev_group = st.session_state.get("prev_selected_group")
        if selected_group != "(none)" and selected_group != prev_group and selected_group in pantries:
            st.session_state["ingredients_input"] = pantries[selected_group]
            st.session_state["prev_selected_group"] = selected_group

        st.markdown("**Save current ingredients as:**")
        new_group_name = st.text_input("Group name", placeholder="Kyle's Kitchen, Mom's Pantry...")
        if st.button("Save Pantry Group"):
            if new_group_name.strip():
                pantries[new_group_name.strip()] = st.session_state.get("ingredients_input", "")
                save_pantries(pantries)
                st.success(f"Saved '{new_group_name.strip()}'")
                st.rerun()
            else:
                st.warning("Enter a group name first.")

        if group_names:
            delete_target = st.selectbox("Delete a group", options=[""] + group_names, key="delete_group")
            if st.button("Delete Group") and delete_target:
                del pantries[delete_target]
                save_pantries(pantries)
                st.success(f"Deleted '{delete_target}'")
                st.rerun()

        st.markdown("---")
        st.markdown("**Start Ollama:**")
        st.code("ollama pull gemma4\nollama run gemma4", language="bash")

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.subheader("What's in your pantry?")
        ingredients = st.text_area(
            "Ingredients on hand",
            placeholder="eggs, pasta, canned tomatoes, garlic, olive oil, oats...",
            height=120,
            key="ingredients_input",
        )
        max_time = st.slider("Max total time (minutes)", min_value=10, max_value=180, value=45, step=5)
        meal_types = st.multiselect("Meal type(s)", MEAL_TYPES, default=["dinner"])
        effort = st.selectbox("Effort level", EFFORT_LEVELS)

    with col2:
        st.subheader("What are you feeling?")
        mood_options = FLAVOR_MOODS + ["surprise me!"]
        mood_choice = st.selectbox("Flavor mood", mood_options)
        if mood_choice == "surprise me!":
            mood = random.choice(FLAVOR_MOODS)
            st.info(f"Rolling the dice... mood: **{mood}**")
        else:
            mood = mood_choice

        cuisine = st.selectbox("Cuisine direction", CUISINE_OPTIONS)
        dietary = st.text_input("Dietary restrictions", placeholder="vegetarian, nut-free, gluten-free...")
        equipment = st.text_input("Equipment available", placeholder="air fryer, instant pot, no oven...")
        st.markdown("---")
        steering = st.text_area(
            "Steer the recipes *(optional)*",
            placeholder="I want brownies... birthday party vibes... something with leftover rotisserie chicken...",
            height=80,
        )

    st.markdown("---")
    generate = st.button("Generate Recipes", type="primary", use_container_width=True)

    if generate:
        if not meal_types:
            st.warning("Select at least one meal type.")
            st.stop()

        prompt = build_recipe_prompt(ingredients, max_time, meal_types, effort, dietary, mood, cuisine, equipment, steering)

        with st.spinner(f"Asking {model} to get creative..."):
            response = call_ollama(prompt, model)

        if response is None:
            st.error("Ollama does not appear to be running. Start it, pull a model, then try again.")
            st.code("ollama pull gemma4\nollama run gemma4", language="bash")
            st.info("Showing mock recipes so you can see the layout:")
            response = get_mock_response()
        elif response.startswith("__ERROR__:"):
            st.warning(f"Model error: {response[10:].strip()}. Showing mock recipes.")
            response = get_mock_response()

        # Clear previous refinements when new recipes are generated
        for k in ["refined_1", "refined_2", "refined_3"]:
            st.session_state.pop(k, None)

        st.session_state["last_response"] = response
        st.session_state["last_mood"] = mood
        st.session_state["last_meal_types"] = meal_types

    if "last_response" in st.session_state:
        response = st.session_state["last_response"]
        mood = st.session_state["last_mood"]
        meal_types_saved = st.session_state["last_meal_types"]

        st.success("Here are your recipes!")
        recipes = parse_recipes(response)

        if recipes:
            for i, recipe in enumerate(recipes[:3], start=1):
                render_recipe_card(recipe, i, mood, meal_types_saved, model)
        else:
            st.markdown(response)


if __name__ == "__main__":
    main()
