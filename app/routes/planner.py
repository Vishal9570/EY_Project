from fastapi import APIRouter, HTTPException
from datetime import date

from app.models import DayPlanRequest, FeedbackRequest
from app.services.auth_service import get_user_by_id
from app.agents.agent2_analyser import analyse_user_history
from app.agents.agent3_feedback import fallback_suggestions
from app.agents.agent1_day_planner import generate_day_plan_with_gpt
from app.agents.agent4_notification import schedule_day_plan
from app.services.history_service import save_plan, get_history, save_feedback
from app.services.notification_service import schedule_optional_sms

router = APIRouter(tags=["Planner"])


@router.post("/planner/generate")
def generate_plan(req: DayPlanRequest):
    user = get_user_by_id(req.user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = {
        "name": user["name"],
        "email": user["email"],
        "phone": user["phone"],
        "height": user["height"],
        "weight": user["weight"],
        "gender": user["gender"],
        "age": user["age"],
        "profession": user["profession"],
        "diseases": user["diseases"],
        "disability": user["disability"],
    }

    prefs = {
        "wake_time": req.wake_time,
        "sleep_time": req.sleep_time,
        "diet_type": req.diet_type,
        "fitness_type": req.fitness_type,
        "workout_duration": req.workout_duration,
        "extra_preferences": req.preferences or {},
    }

    # Agent 2: history analysis
    analysis = analyse_user_history(req.user_id)

    # Agent 3: fallback / safety suggestions
    fallback = fallback_suggestions(profile, prefs)

    # Agent 1: day plan generation
    events = generate_day_plan_with_gpt(
        profile,
        prefs,
        analysis,
        fallback
    )

    # Agent 4: desktop notification scheduler
    notification_result = schedule_day_plan(events)

    # Optional SMS placeholder
    sms_notification = schedule_optional_sms(req.phone, events)

    plan_id = save_plan(
        req.user_id,
        str(date.today()),
        req.wake_time,
        req.sleep_time,
        req.diet_type,
        req.fitness_type,
        req.workout_duration,
        events,
        {
            "agent2": analysis,
            "agent3": fallback,
            "desktop_notification": notification_result,
            "sms_notification": sms_notification,
        },
    )

    return {
        "plan_id": plan_id,
        "date": str(date.today()),
        "user_id": req.user_id,
        "events": events,
        "agent_analysis": {
            "agent1": "Azure OpenAI GPT-4o if configured, otherwise local fallback",
            "agent2": analysis,
            "agent3": fallback,
            "agent4": notification_result,
        },
        "notification": {
            "desktop": notification_result,
            "sms": sms_notification,
        },
    }


@router.get("/history/{user_id}")
def history(user_id: int, limit: int = 10):
    return {
        "user_id": user_id,
        "entries": get_history(user_id, limit)
    }


@router.post("/feedback")
def feedback(req: FeedbackRequest):
    save_feedback(
        req.user_id,
        req.plan_id,
        req.rating,
        req.comments or ""
    )

    return {
        "message": "Feedback saved successfully"
    }




# from fastapi import APIRouter, HTTPException
# from datetime import date
# from app.models import DayPlanRequest, FeedbackRequest
# from app.services.auth_service import get_user_by_id
# from app.agents.agent2_analyser import analyse_user_history
# from app.agents.agent3_feedback import fallback_suggestions
# from app.agents.agent1_day_planner import generate_day_plan_with_gpt
# from app.services.history_service import save_plan, get_history, save_feedback
# from app.services.notification_service import schedule_optional_sms
# from app.agents.agent4_notification import schedule_day_plan
# router = APIRouter(tags=["Planner"])


# @router.post("/planner/generate")
# def generate_plan(req: DayPlanRequest):
#     user = get_user_by_id(req.user_id)
#     if not user:
#         raise HTTPException(status_code=404, detail="User not found")

#     profile = {k: user[k] for k in ["name", "email", "phone", "height", "weight", "gender", "age", "profession", "diseases", "disability"]}
#     prefs = {
#         "wake_time": req.wake_time,
#         "sleep_time": req.sleep_time,
#         "diet_type": req.diet_type,
#         "fitness_type": req.fitness_type,
#         "workout_duration": req.workout_duration,
#         "extra_preferences": req.preferences or {}
#     }
#     analysis = analyse_user_history(req.user_id)
#     fallback = fallback_suggestions(profile, prefs)
#     events = generate_day_plan_with_gpt(profile, prefs, analysis, fallback)
#     notification = schedule_optional_sms(req.phone, events)
#     plan_id = save_plan(req.user_id, str(date.today()), req.wake_time, req.sleep_time, req.diet_type, req.fitness_type, req.workout_duration, events, {"agent2": analysis, "agent3": fallback, "notification": notification})

#     return {
#         "plan_id": plan_id,
#         "date": str(date.today()),
#         "user_id": req.user_id,
#         "events": events,
#         "agent_analysis": {
#             "agent1": "Azure OpenAI GPT-4o if configured, otherwise local fallback",
#             "agent2": analysis,
#             "agent3": fallback
#         },
#         "notification": notification
#     }


# @router.get("/history/{user_id}")
# def history(user_id: int, limit: int = 10):
#     return {"user_id": user_id, "entries": get_history(user_id, limit)}


# @router.post("/feedback")
# def feedback(req: FeedbackRequest):
#     save_feedback(req.user_id, req.plan_id, req.rating, req.comments or "")
#     return {"message": "Feedback saved successfully"}
