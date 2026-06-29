import json
from typing import Dict, Any, List
from openai import AzureOpenAI, OpenAIError
from app.config import AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT, AZURE_OPENAI_API_VERSION


def _local_fallback_plan(wake_time, sleep_time, diet_type, fitness_type, workout_duration):
    workout_label = "Gym workout" if fitness_type == "Gym" else "Yoga session" if fitness_type == "Yoga" else "Gym + yoga"
    breakfast = "Poha with curd" if diet_type == "Veg" else "Boiled eggs with poha"
    lunch = "Dal, rice, roti, sabzi, salad" if diet_type == "Veg" else "Chicken curry, rice, salad"
    dinner = "Light khichdi and curd" if diet_type == "Veg" else "Grilled chicken with roti and salad"
    return [
        {"time": wake_time, "activity": "Wake up and drink water", "category": "wake", "duration_minutes": 15, "notes": "Start with hydration."},
        {"time": "07:30", "activity": breakfast, "category": "meal", "duration_minutes": 30, "notes": "Healthy Indian breakfast."},
        {"time": "09:00", "activity": "Work / study focus block", "category": "work", "duration_minutes": 180, "notes": "Deep work session."},
        {"time": "13:00", "activity": lunch, "category": "meal", "duration_minutes": 45, "notes": "Balanced lunch."},
        {"time": "16:30", "activity": "Tea break and short walk", "category": "break", "duration_minutes": 20, "notes": "Avoid too much sugar."},
        {"time": "18:30", "activity": f"{workout_label} for {workout_duration}", "category": "workout", "duration_minutes": 60, "notes": "Keep intensity moderate."},
        {"time": "20:30", "activity": dinner, "category": "meal", "duration_minutes": 40, "notes": "Keep dinner light."},
        {"time": "21:30", "activity": "Book reading / meditation", "category": "reading", "duration_minutes": 30, "notes": "Reduce screen time."},
        {"time": sleep_time, "activity": "Sleep", "category": "sleep", "duration_minutes": 480, "notes": "Maintain consistent sleep."}
    ]


def generate_day_plan_with_gpt(user_profile: Dict[str, Any], preferences: Dict[str, Any], analysis: Dict[str, Any], fallback: Dict[str, Any]) -> List[Dict[str, Any]]:
    wake_time = preferences["wake_time"]
    sleep_time = preferences["sleep_time"]
    diet_type = preferences["diet_type"]
    fitness_type = preferences["fitness_type"]
    workout_duration = preferences["workout_duration"]

    if not AZURE_OPENAI_API_KEY or not AZURE_OPENAI_ENDPOINT:
        return _local_fallback_plan(wake_time, sleep_time, diet_type, fitness_type, workout_duration)

    client = AzureOpenAI(
        api_key=AZURE_OPENAI_API_KEY,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        api_version=AZURE_OPENAI_API_VERSION
    )

    prompt = f"""
You are Agent 1 — Day Planner.
Create a practical day plan for an Indian professional.

User profile:
{json.dumps(user_profile, indent=2)}

Preferences:
{json.dumps(preferences, indent=2)}

Agent 2 analysis:
{json.dumps(analysis, indent=2)}

Agent 3 safety/fallback suggestions:
{json.dumps(fallback, indent=2)}

Rules:
1. Make plan from wake-up to sleep.
2. Include Indian meals based on Veg/Non-Veg.
3. Include gym/yoga based on selected preference.
4. Include work blocks, meals, breaks, workout, reading, meditation and sleep.
5. If diseases include BP, Sugar, Heart, or disability, keep suggestions safe and general.
6. Do not provide medical diagnosis.
7. Return only valid JSON array. No markdown.
8. Use exactly these fields: time, activity, category, duration_minutes, notes.
"""

    try:
        response = client.chat.completions.create(
            model=AZURE_OPENAI_DEPLOYMENT,
            messages=[
                {"role": "system", "content": "Return only valid JSON. No markdown."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )
        content = response.choices[0].message.content.strip()
    except OpenAIError:
        return _local_fallback_plan(wake_time, sleep_time, diet_type, fitness_type, workout_duration)

    try:
        return json.loads(content)
    except Exception:
        return _local_fallback_plan(wake_time, sleep_time, diet_type, fitness_type, workout_duration)
